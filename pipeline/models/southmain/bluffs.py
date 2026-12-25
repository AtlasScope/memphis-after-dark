"""South Bluffs: the detached houses on and behind the bluff, the terraces above Tom Lee Park, the green with its fountain.

Where the houses stand, how high they are, the shape of their roofs and the colour of the shingles are measured
(measure_houses.py). Their fronts are drawn after the few photographs of the neighbourhood there are: painted boards, stucco
and brick with white trim, porches on the street, galleries towards the river. Which house wears which coat is made up.
"""
import json
import zlib

from southmain.kit import *  # noqa: F403
from southmain.site import HERE, Plot, landmark

HOUSES = json.loads((HERE / "houses.json").read_text())
RIVER = np.array([-0.87, 0.49])  # from the bluff to the water

TRIM, CHALK = paint(218, 215, 204), paint(204, 196, 178)
BASE = brick(112, 78, 64)


def boards(r, g, b):
    """Painted lap siding; also the courses of a shingle roof."""
    return dict(color=(r, g, b), mat=WOOD)


def stucco(r, g, b):
    return dict(color=(r, g, b), mat=MATTE)


# Wall, trim and shutters of a house.
COATS = [
    (boards(206, 194, 160), TRIM, (36, 50, 42)), (stucco(190, 170, 128), TRIM, None), (boards(212, 209, 198), TRIM, (28, 30, 33)), (brick(134, 82, 64), TRIM, (32, 34, 34)),
    (brick(200, 195, 184), TRIM, (50, 60, 68)), (stucco(180, 163, 136), CHALK, None), (boards(158, 164, 162), TRIM, None), (brick(156, 116, 90), CHALK, (42, 38, 34)),
    (boards(186, 186, 166), TRIM, (56, 70, 56)), (stucco(208, 202, 188), TRIM, (40, 44, 48)),
]
# Houses on the edge that photographs from the park show: coat, roof where it is no shingle, and what else is known.
KNOWN = {
    "f769": dict(coat=(stucco(188, 178, 154), CHALK, None), roof=metal(52, 104, 98)),
    "abfe": dict(coat=(stucco(214, 208, 194), TRIM, None), roof=dict(color=(140, 78, 66), mat=CORRUGATED)),
    "ba75": dict(coat=(stucco(198, 188, 168), TRIM, None), levels=3),
    "22b1": dict(coat=(stucco(206, 199, 182), TRIM, None), levels=3, arches=True),
    "21f6": dict(coat=(stucco(210, 210, 204), TRIM, None), roof=metal(158, 168, 178)),
    "9b82": dict(coat=(boards(176, 148, 100), paint(110, 76, 56), None), levels=3),
    "4a1d": dict(coat=(boards(206, 194, 160), TRIM, (36, 50, 42))),
    "d38a": dict(coat=(stucco(214, 211, 202), TRIM, None), levels=3, arches=True),
    "295e": dict(coat=(brick(176, 146, 112), CHALK, None), turrets=2),
    "d84e": dict(coat=(boards(214, 211, 202), TRIM, None), roof=boards(46, 50, 58), levels=3),
    "a6d7": dict(coat=(stucco(206, 202, 190), TRIM, None), levels=3),
    "7f37": dict(coat=(stucco(200, 190, 166), TRIM, None)),
}

SASH = dict(bay=2.9, storey=3.2, w=1.05, h=1.85, lift=0.02, recess=0.1, mull=(0.525, 0.925), bar=0.05, frame=(214, 211, 200), use=HOUSE, blinds=0.5)
DOORS = dict(bay=2.6, storey=3.2, w=1.7, h=2.4, lift=-0.28, recess=0.08, mull=(0.85, 0.6), bar=0.055, frame=(214, 211, 200), use=HOUSE, blinds=0.35)
PLAIN = dict(bay=2.9, storey=3.0, w=1.3, h=1.4, lift=0.1, recess=0.08, mull=(0.65, 0.7), bar=0.05, frame=(214, 211, 200), use=HOUSE, blinds=0.5)


def pitched(p, q, look, trim, thick=0.24):
    """The roof of one part of a house over its eaves line, with a white board along the eaves and gable walls left open."""
    u0, v0, u1, v1 = q["at"]
    y0, y1 = q["eaves"], q["ridge"]
    if q["kind"] == "gable":
        gable(p.b, u0, v0, u1, v1, y0, y1, q["along"], thick=thick, **look)
        ends = [((u0, v1), (u0, v0)), ((u1, v0), (u1, v1))] if q["along"] == "u" else [((u0, v0), (u1, v0)), ((u1, v1), (u0, v1))]
        sides = [((u0, v0), (u1, v0)), ((u1, v1), (u0, v1))] if q["along"] == "u" else [((u0, v1), (u0, v0)), ((u1, v0), (u1, v1))]
        for a, c in ends:  # barge boards
            m = ((a[0] + c[0]) / 2, (a[1] + c[1]) / 2)
            quads(p.b, [[up(a, y0 - thick), up(m, y1 - thick), up(m, y1), up(a, y0)], [up(m, y1 - thick), up(c, y0 - thick), up(c, y0), up(m, y1)]], **trim)
    elif q["kind"] == "hip":
        hip(p.b, rect(u0, v0, u1, v1), y0, y1 - y0, 0.0, **look)
        r = rect(u0, v0, u1, v1)
        sides = list(zip(r, np.roll(r, -1, 0)))
    else:
        p.b.flat([up(c, y0 + 0.12) for c in rect(u0, v0, u1, v1)], [(0, 1, 2, 3)], color=tuple(min(255, int(c * 1.25)) for c in look["color"]))
        r = rect(u0, v0, u1, v1)
        sides = list(zip(r, np.roll(r, -1, 0)))
    top = y0 + (0.12 if q["kind"] == "flat" else 0)
    quads(p.b, [[up(a, y0 - thick), up(c, y0 - thick), up(c, top), up(a, top)] for a, c in sides], **trim)
    p.b.flat([up(c, y0 - thick) for c in rect(u0, v0, u1, v1)], [(3, 2, 1, 0)], **(trim | {"ao": 0.45}))


def cuts(a, c, others):
    """The pieces of a wall from a to c that stand clear of other bodies: (from, to) in metres along it."""
    line = shapely.LineString([a, c])
    rest = line.difference(shapely.union_all([box(*o).buffer(0.02) for o in others])) if others else line
    out = []
    for g in getattr(rest, "geoms", [rest]):
        if g.length > 0.4:
            q = np.asarray(g.coords)
            d = np.hypot(*(q - np.asarray(a)).T)
            out.append((float(d.min()), float(d.max())))
    return out


def roofed(q, u, v):
    """Height of the roof of one part above a point of the plan, 0 beside it."""
    a, b, c, d = q["at"]
    x, y = min(u - a, c - u), min(v - b, d - v)
    if x <= 0 or y <= 0:
        return 0.0
    if q["kind"] == "gable":
        t = y / ((d - b) / 2) if q["along"] == "u" else x / ((c - a) / 2)
    else:
        t = min(min(x, y) / (min(c - a, d - b) / 2), 1.0)
    return q["eaves"] + 0.12 + (q["ridge"] - q["eaves"]) * t


def leaning(f, a, c, others):
    """A wall from a to c in stretches (from, to, height up to which the roofs of lower parts hide it, 0 where it stands free)."""
    out = []
    for s in np.arange(a + 0.125, c, 0.25):
        h = max((roofed(o, *f.plan(s, 0.3)) for o in others), default=0.0)
        if out and (out[-1][2] > 0) == (h > 0):
            out[-1][1:] = [s + 0.125, max(out[-1][2], h)]
        else:
            out.append([s - 0.125, s + 0.125, h])
    out[0][0], out[-1][1] = a, c
    return out


def dormer(p, f, s, inset, z, slope, look, coat, w=1.5, tall=1.45):
    """A gabled window standing on the slope behind the eaves of side f."""
    y0, y1, y2 = z + slope * inset, z + slope * inset + tall, z + slope * inset + tall + 0.62
    back = lambda y: -(y - z) / slope
    P = lambda a, y, o: f.at(a, y, o)
    f.win(s - w / 2, s + w / 2, y0, y1, 1, 1, dict(bay=1.5, storey=1.45, w=0.95, h=1.15, recess=0.05, mull=(0.475, 0.575), bar=0.05, frame=(214, 211, 200), use=HOUSE, blinds=0.5), out=-inset, **coat[1])
    p.b.flat([P(s - w / 2, y1, -inset), P(s + w / 2, y1, -inset), P(s, y2, -inset)], [(0, 1, 2)], **coat[1])
    p.b.flat([P(s - w / 2, y0, -inset), P(s - w / 2, y1, -inset), P(s - w / 2, y1, back(y1))], [(0, 1, 2)], **coat[0])
    p.b.flat([P(s + w / 2, y0, -inset), P(s + w / 2, y1, back(y1)), P(s + w / 2, y1, -inset)], [(0, 1, 2)], **coat[0])
    e = 0.14
    quads(p.b, [[P(s - w / 2 - e, y1 - 0.1, -inset + e), P(s, y2, -inset + e), P(s, y2, back(y2)), P(s - w / 2 - e, y1 - 0.1, back(y1 - 0.1))],
                [P(s, y2, -inset + e), P(s + w / 2 + e, y1 - 0.1, -inset + e), P(s + w / 2 + e, y1 - 0.1, back(y1 - 0.1)), P(s, y2, back(y2))]], **look)


def balusters(f, s0, s1, h, look, out=0.0, tall=0.95, main=True):
    """A white balustrade: a pattern from afar, rail and plinth in relief from near."""
    if s1 - s0 < 0.5:
        return
    if main:
        crest(f, h + 0.08, "baluster", out, tall - 0.12, 0.17, 0.075, s0, s1, look, 0.06)
    f.blocks([(s0, s1, h, h + 0.09), (s0, s1, h + tall - 0.07, h + tall)], out + 0.04, out - 0.06, faces="flrtb", fine=True, **look)


def gallery(p, f, s0, s1, deep, top, levels, look, arches=False):
    """Open floors on tall posts in front of a wall; f is the outer line, the wall stands `deep` behind it."""
    n = max(2, int(round((s1 - s0) / 3.0)))
    at = np.linspace(s0 + 0.16, s1 - 0.16, n + 1)
    f.blocks([(s - 0.15, s + 0.15, -1.0, top) for s in at], 0.0, -0.3, faces="flr", **look)
    st = top / levels
    f.blocks([(s0, s1, st * j - 0.34, st * j) for j in range(1, levels)], 0.03, -deep, faces="ftb", **look)
    f.blocks([(s0, s1, top - 0.42, top)], 0.02, -0.28, faces="fb", **look)
    f.blocks([(s0, s1, -1.0, 0.42)], 0.05, -deep, faces="flrt", **BASE)
    for j in range(1, levels):
        balusters(f, s0 + 0.3, s1 - 0.3, st * j, look, -0.1)
    if arches:
        w = (s1 - s0 - 0.32) / n
        for j in range(levels):
            y = st * (j + 1) - (0.42 if j == levels - 1 else 0.34)
            for k in range(n):
                f.sheet(box(at[k] + 0.12, y - w * 0.42, at[k + 1] - 0.12, y).difference(shapely.affinity.scale(shapely.Point((at[k] + at[k + 1]) / 2, y - w * 0.42).buffer(0.5, 6), w - 0.3, w * 0.8)), -0.1, -0.24, **look)


def bay_window(p, f, s, h, coat, look, wide=2.8, deep=0.85):
    """Three-sided bay with tall sash under a little roof."""
    a, e = wide / 2, 0.75
    pts = [f.plan(s - a, 0), f.plan(s - a + e, deep), f.plan(s + a - e, deep), f.plan(s + a, 0)]
    for g, m in zip([p.face(q, r) for q, r in zip(pts, pts[1:])], (1, 1, 1)):
        g.wall(0, g.L, -1.0, 0.7, **BASE)
        rows = 2 if h > 5 else 1
        g.win(0, g.L, 0.7, h, rows, m, dict(bay=round(g.L / 0.1) * 0.1, storey=2.9, w=min(g.L - 0.3, 1.15), h=2.0, recess=0.06, mull=(0, 1.0), bar=0.05, frame=(214, 211, 200), use=HOUSE, blinds=0.45), **coat[1])
    top = [up(f.plan(s - a - 0.12, 0), h), up(f.plan(s - a + e - 0.1, deep + 0.15), h), up(f.plan(s + a - e + 0.1, deep + 0.15), h), up(f.plan(s + a + 0.12, 0), h), up(f.plan(s, 0), h + 0.8)]
    p.b.flat(top, [(0, 1, 4), (1, 2, 4), (2, 3, 4)], **look)


def entrance(f, s, coat, rnd, y=0.42):
    """House door with side lights, a hood on two posts, steps, lamps."""
    colour = [(96, 30, 28), (30, 38, 34), (34, 44, 62), (70, 44, 28), (28, 28, 30)][rnd % 5]
    f.blocks([(s - 1.0, s + 1.0, y, y + 2.75)], 0.07, faces="flrt", fine=True, **coat[1])
    f.pane(s - 0.86, s - 0.56, y + 0.1, y + 2.15, 0.08, (1, 4), True, use=HOUSE, blinds=0.1, frame=(214, 211, 200))
    f.pane(s + 0.56, s + 0.86, y + 0.1, y + 2.15, 0.08, (1, 4), True, use=HOUSE, blinds=0.1, frame=(214, 211, 200))
    f.pane(s - 0.86, s + 0.86, y + 2.25, y + 2.62, 0.08, (4, 1), True, use=HOUSE, blinds=0.1, frame=(214, 211, 200))
    f.blocks([(s - 0.46, s + 0.46, y, y + 2.13)], 0.1, faces="f", fine=True, **paint(*colour))
    f.blocks([(a, a + 0.32, b, b + c) for a in (s - 0.38, s + 0.06) for b, c in ((y + 0.2, 0.7), (y + 1.05, 0.9))], 0.12, 0.1, faces="flrtb", fine=True, **paint(*colour))
    f.blocks([(s - 1.3, s + 1.3, y - 0.14 * (k + 1), y - 0.14 * k) for k in range(3)], [0.9 + 0.32 * k for k in range(3)], faces="flrt", fine=True, **BASE)
    sconce(f, [s - 1.25, s + 1.25], y + 2.0, paint(24, 24, 26), 0.35, 0.36)


def dwelling(p, r, edge):
    """One house."""
    rnd = zlib.crc32(r["id"].encode())
    known = KNOWN.get(r["id"][:4], {})
    coat = known.get("coat") or COATS[rnd % len(COATS)]
    grey = np.array(r["roof"], float)
    grey = np.clip(grey.mean() + 0.8 * (grey - grey.mean()), 44, 150)
    if r["id"][:4] == "fd34":
        return modern(p, r)
    look = known.get("roof") or boards(*(int(c) for c in grey))
    parts = [dict(q) for q in r["parts"]]
    main = max((q for q in parts if q["eaves"] > 4.8), key=lambda q: (q["at"][2] - q["at"][0]) * (q["at"][3] - q["at"][1]), default=parts[0])
    sides = dict(s=0, e=1, n=2, w=3)
    street = sides[r["street"]]
    normal = [np.array(p.frame(*q)) - np.array(p.frame(0, 0)) for q in ((0, -1), (1, 0), (0, 1), (-1, 0))]
    river = max(range(4), key=lambda i: float(normal[i] @ RIVER)) if edge else None
    bodies = []
    for q in parts:
        u0, v0, u1, v1 = q["at"]
        lap = 0.42 if min(u1 - u0, v1 - v0) > 3.4 else 0.15
        e = [lap] * 4
        q["open"] = None
        area = (u1 - u0) * (v1 - v0)
        if q is main and river is not None and (u1 - u0 if river in (1, 3) else v1 - v0) > 7:
            e[river] = 2.3
            q["open"] = river
        thin = min(u1 - u0, v1 - v0)
        q["porch"] = q["eaves"] < 4.8 and thin < 3.4 and q is not main and area < 34
        q["body"] = (u0 + e[3], v0 + e[0], u1 - e[1], v1 - e[2])
        across = (v1 - v0 if q["along"] == "u" else u1 - u0) / 2
        q["slope"] = (q["ridge"] - q["eaves"]) / across if q["kind"] != "flat" else 0.0
        q["wall"] = q["eaves"] + lap * q["slope"] - 0.12
        bodies.append(q)
    rooms = lambda q: [o for o in bodies if o is not q and not o["porch"]]
    clear = lambda q: [o["body"] for o in rooms(q) if o["wall"] > q["wall"] + 0.3 or (abs(o["wall"] - q["wall"]) <= 0.3 and bodies.index(o) < bodies.index(q))]
    for q in bodies:
        level = max(1, int(round((q["wall"] - 0.7) / 3.2)))
        st = (q["wall"] - 0.55) / level
        for i, f in enumerate(p.faces(q["body"])):
            gabled = q["kind"] == "gable" and (i in (1, 3)) == (q["along"] == "u")
            for a, c in cuts(f.a, f.c, clear(q)):
                if q["porch"]:
                    continue
                f.wall(a, c, -1.6, 0.55, **BASE)
                if q["eaves"] < 4.8 and i == (street + 2) % 4 and c - a > 4.6:  # garage doors
                    f.wall(a, c, 0.55, q["wall"], **coat[0])
                    k = 2 if c - a > 6 else 1
                    f.blocks([(a + (c - a) * (j + 0.5) / k - 1.25, a + (c - a) * (j + 0.5) / k + 1.25, 0.05, 2.25) for j in range(k)], 0.03, faces="f", **TRIM)
                    continue
                for s0, s1, high in leaning(f, a, c, rooms(q)):
                    n = int(round((s1 - s0) / (2.6 if i == river else 2.9))) if s1 - s0 > 1.5 else 0
                    first = next((j for j in range(level) if 0.55 + st * j + (st - 1.85) / 2 > high + 0.15), level) if n else level
                    y = 0.55 + st * first
                    if first:
                        f.wall(s0, s1, 0.55, y, **coat[0])
                    if first == level:
                        continue
                    f.win(s0, s1, y, q["wall"], level - first, n, DOORS if i == river and not high else SASH if level > 1 else PLAIN, **coat[0])
                    if coat[2] and i == street and level > 1:
                        w = (s1 - s0) / n
                        mids = [(s0 + w * (k + 0.5) + x, 0.55 + st * (j + 0.5)) for k in range(n) for j in range(first, level) for x in (-0.76, 0.76)]
                        f.blocks([(s - 0.21, s + 0.21, h - 0.92, h + 0.94) for s, h in mids], 0.05, faces="flr", fine=True, **paint(*coat[2]))
            if gabled:
                L = f.L
                peak = q["wall"] + q["slope"] * L / 2
                p.b.flat([f.at(0, q["wall"], 0), f.at(L, q["wall"], 0), f.at(L / 2, min(peak, q["ridge"] - 0.1), 0)], [(0, 1, 2)], **coat[0])
                if L > 5:
                    f.pane(L / 2 - 0.45, L / 2 + 0.45, q["wall"] + 0.3, q["wall"] + 1.3, 0.03, (2, 2), True, use=HOUSE, blinds=0.6, frame=(214, 211, 200))
        pitched(p, q, look if q["kind"] != "flat" or q["eaves"] > 4.8 else boards(*(int(c) for c in grey)), coat[1])
        if q["porch"]:
            porch(p, q, coat, [o["body"] for o in bodies if o is not q and not o["porch"]])
    f = p.faces(main["at"])[street]
    wall = p.faces(main["body"])[street]
    if river is not None and main["open"] is not None:
        g = p.faces(main["at"])[river].sub(0.42, p.faces(main["at"])[river].L - 0.42, -0.35)
        gallery(p, g, 0, g.L, 1.95, main["eaves"] - 0.2, known.get("levels", max(2, int(round(main["wall"] / 3.4)))), coat[1], known.get("arches", False))
        if main["kind"] == "gable" and (river in (1, 3)) == (main["along"] == "u"):
            top = min(main["wall"] + main["slope"] * g.L / 2, main["ridge"] - 0.1)
            p.b.flat([g.at(0, main["eaves"] - 0.2, 0), g.at(g.L, main["eaves"] - 0.2, 0), g.at(g.L / 2, top, 0)], [(0, 1, 2)], **coat[0])
    free = [(s0, s1) for a, c in cuts(wall.a, wall.c, clear(main)) for s0, s1, high in leaning(wall, a, c, rooms(main)) if not high and s1 - s0 > 2.2]
    if free and main["eaves"] > 4.8:
        a, c = max(free, key=lambda x: x[1] - x[0])
        n = max(1, int(round((c - a) / 2.9)))
        w = (c - a) / n
        k = (rnd >> 5) % n
        entrance(wall, a + w * (k + 0.5), coat, rnd >> 9)
        if n > 2 and (rnd >> 12) % 3 == 0 and river != street:
            bay_window(p, wall, a + w * ((n - 1 if k < n / 2 else 0) + 0.5), [3.5, 6.6][(rnd >> 14) % 2] if main["wall"] > 7 else 3.4, coat, look)
    along = main["kind"] != "flat" and (street in (0, 2)) == (main["along"] == "u")
    if along and main["ridge"] - main["eaves"] > 2.2 and (rnd >> 16) % 2 and main["eaves"] > 4.8:
        n = 1 + (rnd >> 18) % 3 if f.L > 11 else 1
        lo, hi = (2.6, f.L - 2.6) if main["kind"] == "gable" else (4.4, f.L - 4.4)
        for s in np.linspace(lo, hi, n) if n > 1 and hi - lo > 2.4 * n else [f.L / 2]:
            dormer(p, f, s, 0.9, main["eaves"], main["slope"], look, coat)
    chimney(p, main, coat, rnd, street)
    if known.get("turrets") and river is not None:
        g = p.faces(main["body"])[river]
        for s in np.linspace(1.6, g.L - 1.6, known["turrets"]):
            c = g.plan(s, 0.7)
            prism(p.b, c, 1.75, -1.6, main["eaves"] + 0.7, 12, **coat[0])
            cone(p.b, c, [(2.05, main["eaves"] + 0.7), (0.0, main["eaves"] + 4.0)], 12, **look)
            for q in range(12):
                a = (q + 0.5) * np.pi / 6
                if q % 2 == 0:
                    for y in (1.0, 4.2):
                        p.d.box(up((c[0] + np.cos(a) * 1.7, c[1] + np.sin(a) * 1.7), y + 0.95), (0.7, 1.9, 0.08), yaw=np.pi / 2 - a, color=(24, 27, 30), mat=GLASS)
    garden(p, wall, coat, rnd)
    ring = np.asarray(shapely.union_all([box(*q["at"]) for q in parts]).convex_hull.exterior.coords)[:-1]
    p.clear(ring)
    return ring, max(q["ridge"] for q in parts)


def porch(p, q, coat, bodies):
    """Open porch under a low roof: floor, posts, beam, rail."""
    u0, v0, u1, v1 = q["at"]
    q0 = (u0 + 0.2, v0 + 0.2, u1 - 0.2, v1 - 0.2)
    top = q["eaves"] - 0.2
    for f in p.faces(q0):
        for a, c in cuts(f.a, f.c, [(b[0] - 0.7, b[1] - 0.7, b[2] + 0.7, b[3] + 0.7) for b in bodies]):
            n = max(1, int(round((c - a) / 2.7)))
            f.blocks([(a, c, -1.2, 0.42)], 0.0, -0.3, faces="ft", **BASE)
            f.blocks([(s - 0.13, s + 0.13, 0.42, top - 0.3) for s in np.linspace(a + 0.13, c - 0.13, n + 1)], 0.0, -0.26, faces="flr", **coat[1])
            f.blocks([(a, c, top - 0.32, top)], 0.02, -0.26, faces="fb", **coat[1])
            if n > 1:
                k = n // 2
                w = (c - a) / n
                for j in range(n):
                    if j != k:
                        balusters(f, a + w * j + 0.26, a + w * (j + 1) - 0.26, 0.42, coat[1], -0.13, 0.85)
    p.b.flat([up(c, 0.42) for c in rect(*q0)], [(0, 1, 2, 3)], color=(120, 112, 100), mat=WOOD, ao=0.7)


def chimney(p, q, coat, rnd, street):
    """A stack against a side wall or through the ridge."""
    look = brick(120, 74, 58) if (rnd >> 20) % 3 or coat[0]["mat"] == WOOD else coat[0]
    side = (street + (1 if (rnd >> 22) % 2 else 3)) % 4
    f = p.faces(q["body"])[side]
    s = f.L * (0.35 + 0.3 * ((rnd >> 24) % 2))
    top = q["ridge"] + 0.8
    f.blocks([(s - 0.75, s + 0.75, -1.2, q["eaves"] * 0.62)], 0.42, faces="flrt", **look)
    f.blocks([(s - 0.5, s + 0.5, q["eaves"] * 0.62, top)], 0.42, -0.25, faces="flrt", **look)
    f.blocks([(s - 0.6, s + 0.6, top - 0.3, top - 0.12)], 0.52, -0.35, faces="flrt", fine=True, **look)


def garden(p, f, coat, rnd):
    """Clipped hedges, a low iron fence and a path between door and pavement."""
    green = [(38, 52, 26), (46, 60, 30), (34, 46, 28)][rnd % 3]
    n = 3 + rnd % 3
    for k in range(n):
        s = f.L * (k + 0.5) / n
        if (rnd >> k) % 4 == 0:
            continue
        g = f.low(s, 0.9)
        f.blocks([(s - f.L / n * 0.36, s + f.L / n * 0.36, g - 0.3, g + 0.5 + 0.12 * ((rnd >> (3 * k)) % 4))], 1.15, 0.45, faces="flrt", fine=True, color=green, mat=PLANTING)


def modern(p, r):
    """The white house of three flat-roofed boxes, newer than the survey."""
    u0, v0, u1, v1 = r["parts"][0]["at"]
    white = stucco(212, 211, 206)
    boxes_ = [((u0 + 2.5, v0 + 0.3, u1 - 6, v1 - 0.3), 9.6, 3), ((u1 - 6, v0 + 0.3, u1 - 0.4, v1 - 0.3), 6.4, 2), ((u0 + 0.3, v0 + 0.9, u0 + 2.5, v1 - 0.9), 3.4, 1)]
    for q, h, n in boxes_:
        for i, f in enumerate(p.faces(q)):
            f.wall(0, f.L, -1.6, 0.4, **white)
            wide = i in (1, 3)
            f.win(0, f.L, 0.4, h, n, max(1, int(round(f.L / (3.4 if wide else 4.2)))), dict(bay=3.4, storey=3.1, w=2.9, h=2.4, recess=0.12, mull=(1.45, 0), bar=0.05, frame=(44, 46, 50), use=HOUSE, blinds=0.25) if wide else dict(bay=4.2, storey=3.1, w=1.1, h=2.2, recess=0.1, bar=0.05, frame=(44, 46, 50), use=HOUSE, blinds=0.4), **white)
        roof(p.b, rect(*q), h, h + 0.5, 0.25, (196, 196, 192), white, white)
    f = p.faces(boxes_[0][0])[3]
    f.blocks([(0.2, f.L - 0.2, 3.2, 3.4), (0.2, f.L - 0.2, 6.3, 6.5)], 1.7, faces="flrtb", **white)
    for h in (3.4, 6.5):
        f.pane(0.25, f.L - 0.25, h + 0.05, h + 1.0, 1.66, (0, 0), True, use=HOUSE, blinds=0.0, frame=(60, 62, 66))
    ring = rect(u0, v0, u1, v1)
    p.clear(ring)
    return ring, 10.1


@landmark("south_bluffs", "bluffs")
def south_bluffs(p):
    """All detached houses. Each is drawn in its own axes and then set down on the bluff."""
    rings = {r["id"]: shapely.Point(r["e"], r["n"]).buffer(7) for r in HOUSES}
    tree = shapely.STRtree(list(rings.values()))
    for r in HOUSES:
        o = np.array([r["e"], r["n"]])
        ray = shapely.LineString([o + RIVER * 9, o + RIVER * 70])
        edge = len(tree.query(ray, "intersects")) == 0
        q = Plot(r["id"], p.group, p.terrain, r["e"], r["n"], r["turn"], r["ground"])
        ring, top = dwelling(q, r, edge)
        at = (q.frame.c[0] - p.frame.c[0], q.ground - p.ground, p.frame.c[1] - q.frame.c[1])
        p.b.merge(q.b, at, q.frame.heading)
        p.d.merge(q.d, at, q.frame.heading)
        p.plans += q.plans
        q.place(ring, top, "south_bluffs_house", "measured")
        for x in q.places:
            p.places.append(x | {"id": f"sm-house-{r['id']}"})


# The terraces --------------------------------------------------------------------------------------------------------
TAN, SHINGLE, WHITEROOF = stucco(178, 160, 140), boards(98, 88, 80), (184, 184, 180)
STAIRS = (9.85, -2.1, -14.35, -26.3, -39.4, -51.3, -63.6, -75.5, -84.7, -97.1, -109.1, -121.3, -133.3)  # walls between the pairs of houses


def section(p, v, ring, look, thick=0.3):
    """An upright slice across a terrace: end wall or fire wall. ring: (u, height)."""
    g = shapely.Polygon(ring)
    for s in (1, -1):
        w = v + (thick / 2) * s
        flatten(p.b, g, lambda q, w=w: np.stack([q[:, 0], q[:, 1], np.full(len(q), -w)], 1), np.array([0, 0, -float(s)]), s > 0, **look)
    r = np.asarray(shapely.geometry.polygon.orient(g).exterior.coords)[:-1]
    top = [(a, c) for a, c in zip(r, np.roll(r, -1, 0)) if a[0] > c[0]]  # walking anticlockwise the upper edges run backwards
    quads(p.b, [[(a[0], a[1], -(v - thick / 2)), (a[0], a[1], -(v + thick / 2)), (c[0], c[1], -(v + thick / 2)), (c[0], c[1], -(v - thick / 2))] for a, c in top], **look)


def slope(p, u0, h0, u1, h1, v0, v1, look):
    """A roof plane that rises from u0 to u1 (towards the east) or falls, between v0 and v1."""
    q = [(u0, h0, -v0), (u1, h1, -v0), (u1, h1, -v1), (u0, h0, -v1)]
    p.b.flat(q, [(0, 1, 2, 3)], **look)


@landmark("bluff_terrace", "bluffs")
def bluff_terrace(p):
    """Twenty-seven attached houses above Tom Lee Park: shingle slopes to the river and the street, a white flat between them."""
    glass = DOORS | dict(frame=(196, 184, 164))
    for v1, v0, d in ((22.1, -27.2, 0.0), (-27.2, -85.6, -0.35), (-85.6, -134.2, -0.7)):
        L = v1 - v0
        n = int(round(L / 6.05))
        w = L / n
        west, deck, east = p.face((-7.5 + d, v1), (-7.5 + d, v0)), p.face((-12.0 + d, v1), (-12.0 + d, v0)), p.face((11.4 + d, v0), (11.4 + d, v1))
        west.win(0, L, 3.4, 7.8, 1, n * 2, glass | dict(storey=4.4, h=2.5, lift=-0.75), **TAN)
        deck.wall(0, L, -2.0, 0.3, **TAN)
        deck.win(0, L, 0.3, 3.4, 1, n * 2, glass | dict(storey=3.1, h=2.3, lift=-0.2), **TAN)
        p.b.flat([up(c, 3.4) for c in rect(-12.0 + d, v0, -7.5 + d, v1)], [(0, 1, 2, 3)], color=(128, 112, 94), mat=WOOD)
        east.wall(0, L, -1.6, 0.2, **TAN)
        east.win(0, L, 2.9, 8.9, 2, n * 2, SASH | dict(storey=3.0, frame=(196, 184, 164)), **TAN)
        east.win(0, L, 0.2, 2.9, 1, n * 2, SASH | dict(storey=2.7, w=2.3, h=2.2, lift=-0.2, mull=(0, 0.55), blinds=1.0, level=0.0, glass=(120, 112, 100), frame=(150, 140, 124)), **TAN)
        slope(p, -7.9 + d, 7.65, -2.0 + d, 10.95, v0, v1, SHINGLE)
        slope(p, 6.8 + d, 10.95, 11.8 + d, 8.75, v0, v1, SHINGLE)
        west.blocks([(0, L, 7.4, 7.66)], 0.4, faces="fb", **CHALK)
        east.blocks([(0, L, 8.5, 8.76)], 0.4, faces="fb", **CHALK)
        quads(p.b, [[(-2.0 + d, 9.6, -v0), (-2.0 + d, 9.6, -v1), (-2.0 + d, 10.95, -v1), (-2.0 + d, 10.95, -v0)], [(6.8 + d, 9.6, -v1), (6.8 + d, 9.6, -v0), (6.8 + d, 10.95, -v0), (6.8 + d, 10.95, -v1)]], **TAN)
        p.b.flat([up(c, 9.6) for c in rect(-2.0 + d, v0, 6.8 + d, v1)], [(0, 1, 2, 3)], color=WHITEROOF)
        balusters(deck, 0.2, L - 0.2, 3.4, paint(120, 110, 96), 0.0, 1.0)
        for k in range(1, n):
            v = v0 + w * k
            section(p, v, [(-11.9 + d, 3.4), (-7.5 + d, 3.4), (-7.5 + d, 5.4), (-11.9 + d, 4.9)], TAN, 0.16)
        for k in range(n * 2):
            v = v0 + w / 2 * (k + 0.5)
            for u in (1.0, 3.2, 5.0)[: 1 + (k * 7) % 3]:
                p.d.box((u + d, 9.9, -v), (0.8, 0.6, 0.8), 0.0, color=(120, 122, 122), mat=PAINT)
            if k % 2:
                p.d.box((3.9 + d, 9.75, -(v + 0.9)), (1.1, 0.3, 1.1), 0.0, color=(210, 212, 212), mat=GLASS)
    for v in STAIRS:
        d = 0.0 if v > -27.2 else -0.35 if v > -85.6 else -0.7
        section(p, v, [(-8.0 + d, 7.4), (-2.0 + d, 10.8), (-2.0 + d, 11.45), (-5.2 + d, 9.65), (-8.0 + d, 8.1)], TAN, 0.5)
        for u, top in ((-5.0, 12.4), (0.9, 11.9)):
            for f in p.faces((u - 0.6 + d, v - 0.5, u + 0.6 + d, v + 0.5)):
                f.wall(0, f.L, 8.0, top, **TAN)
            p.b.flat([up(c, top) for c in rect(u - 0.6 + d, v - 0.5, u + 0.6 + d, v + 0.5)], [(0, 1, 2, 3)], color=(196, 190, 180))
        for f in p.faces((-14.6 + d, v - 1.1, -12.0 + d, v + 1.1)):
            f.wall(0, f.L, -2.0, 1.9, **TAN)
        p.b.flat([up(c, 1.9) for c in rect(-14.6 + d, v - 1.1, -12.0 + d, v + 1.1)], [(0, 1, 2, 3)], color=(150, 136, 120))
    for v, turn, d in ((22.1, 1, 0.0), (-134.2, -1, -0.7)):
        section(p, v + 0.12 * turn, [(-7.7 + d, -2.0), (11.6 + d, -2.0), (11.6 + d, 9.4), (7.0 + d, 11.4), (-2.0 + d, 11.4), (-7.7 + d, 8.3)], TAN, 0.34)
    f = p.face((11.5, 22.4), (-7.7, 22.4))
    f.blocks([(4.6, 5.7, 0.0, 2.2)], 0.06, faces="f", fine=True, **paint(52, 40, 32))
    f.blocks([(4.4, 5.9, -0.2, 2.5)], 0.05, 0.0, faces="flrt", fine=True, **CHALK)
    f.pane(14.2, 15.0, 2.6, 3.4, 0.05, (2, 2), True, use=HOUSE, blinds=0.6, frame=(196, 184, 164))
    f.blocks([(s, s + 0.05, 2.2, 11.9) for s in (9.0, 9.6)] + [(9.0, 9.65, 2.4 + 0.32 * k, 2.44 + 0.32 * k) for k in range(29)], 0.3, 0.26, faces="flrt", fine=True, **paint(120, 116, 108))
    p.place([(-14.6, -134.4), (10.8, -134.4), (11.6, 22.3), (-12.0, 22.3)], 11.4, basis="measured")


@landmark("bluff_terrace_south", "bluffs")
def bluff_terrace_south(p):
    """The southernmost terrace: cross gables towards the river, a long shingle slope with small dormers to the court."""
    v0, v1 = -28.0, 22.0
    L = v1 - v0
    west, deck, east = p.face((-7.5, v1), (-7.5, v0)), p.face((-12.0, v1), (-12.0, v0)), p.face((14.0, v0), (14.0, v1))
    brown = brick(132, 88, 70)
    glass = DOORS | dict(frame=(204, 200, 188))
    west.win(0, L, 3.9, 7.8, 1, 17, glass | dict(storey=3.9, h=2.4, lift=-0.6), **brown)
    deck.wall(0, L, -2.0, 0.4, **brown)
    deck.win(0, L, 0.4, 3.9, 1, 17, glass | dict(storey=3.5, h=2.5, lift=-0.25), **brown)
    p.b.flat([up(c, 3.9) for c in rect(-12.0, v0, -7.5, v1)], [(0, 1, 2, 3)], color=(124, 110, 94), mat=WOOD)
    balusters(deck, 0.2, L - 0.2, 3.9, TRIM, 0.0, 1.0)
    grey = boards(104, 102, 100)
    slope(p, -7.9, 7.6, -1.0, 11.25, v0, v1, grey)
    slope(p, 6.0, 11.4, 14.4, 6.8, v0 + 5.0, v1, grey)
    east.wall(0, L, -1.6, 0.3, **brown)
    east.win(0, L, 0.3, 6.9, 2, 17, SASH | dict(storey=3.3), **brown)
    west.blocks([(0, L, 7.35, 7.62)], 0.42, faces="fb", **TRIM)
    east.blocks([(0, L, 6.55, 6.82)], 0.42, faces="fb", **TRIM)
    quads(p.b, [[(-1.0, 10.1, -v0), (-1.0, 10.1, -v1), (-1.0, 11.25, -v1), (-1.0, 11.25, -v0)], [(6.0, 10.1, -v1), (6.0, 10.1, -v0), (6.0, 11.4, -v0), (6.0, 11.4, -v1)]], **grey)
    p.b.flat([up(c, 10.1) for c in rect(-1.0, v0 + 6.0, 6.0, v1)], [(0, 1, 2, 3)], color=WHITEROOF)
    # South end hipped down, north end against the next terrace.
    p.b.flat([(-7.9, 7.0, -v0 + 0.3), (14.4, 6.8, -v0 + 0.3), (6.0, 11.4, -(v0 + 6.0)), (-1.0, 11.25, -(v0 + 6.0))], [(0, 1, 2, 3)], **grey)
    p.b.flat([(14.4, 6.8, -v0 + 0.3), (14.4, 6.8, -(v0 + 5.0)), (6.0, 11.4, -(v0 + 6.0))], [(0, 1, 2)], **grey)
    south = p.face((-7.5, v0), (14.0, v0))
    south.wall(0, south.L, -2.0, 0.3, **brown)
    south.win(0, south.L, 0.3, 6.9, 2, 7, SASH | dict(storey=3.3), **brown)
    section(p, v1 - 0.1, [(-7.6, -2.0), (14.1, -2.0), (14.1, 7.2), (6.2, 11.9), (-1.0, 11.9), (-7.6, 8.4)], brown, 0.3)
    for v in (19.0, 0.3, -17.7):
        lo, hi = max(v - 4.6, v0), min(v + 4.6, v1)
        # Gable on the river side.
        f = p.face((-10.4, hi), (-10.4, lo))
        w = f.L
        f.wall(0, w, -2.0, 0.4, **brown)
        f.win(0, w, 0.4, 7.4, 2, 3, glass | dict(storey=3.5, h=2.4, lift=-0.3), **brown)
        top = 7.4 + w * 0.37
        f.b.flat([f.at(0, 7.4), f.at(w, 7.4), f.at(w / 2, top)], [(0, 1, 2)], **brown)
        for a, c in (((-10.4, lo), (-7.5, lo)), ((-7.5, hi), (-10.4, hi))):
            p.face(a, c).wall(0, 2.9, 3.0, 7.4, **brown)
        m = (lo + hi) / 2
        ridge = top + 0.15
        end = -7.9 + (ridge - 7.6) / 0.529
        quads(p.b, [[(-10.8, 7.25, -(lo - 0.3)), (-7.9, 7.25, -(lo - 0.3)), (end, ridge, -m), (-10.8, ridge, -m)], [(-7.9, 7.25, -(hi + 0.3)), (-10.8, 7.25, -(hi + 0.3)), (-10.8, ridge, -m), (end, ridge, -m)]], **grey)
        for q in p.faces((-6.0, m - 0.5, -4.6, m + 0.5)):
            q.wall(0, q.L, 8.0, 13.1, **brown)
        p.b.flat([up(c, 13.1) for c in rect(-6.0, m - 0.5, -4.6, m + 0.5)], [(0, 1, 2, 3)], color=(90, 84, 78))
        dormer(p, east, (v - v0), 1.6, 6.8, 0.548, grey, (brown, TRIM), 2.6, 1.3)
    for k in range(10):
        p.d.box((3.0 + (k % 3), 10.4, -(v0 + 9 + 4.4 * k)), (0.9, 0.7, 0.9), 0.0, color=(120, 122, 122), mat=PAINT)
    p.place((-12.0, v0, 14.4, v1), 11.6, basis="measured")


@landmark("bluff_green", "bluffs")
def bluff_green(p):
    """Round green of the South Bluffs streets with a three-tier fountain in a pool."""
    stone_, green, iron = stone(160, 152, 138), (62, 92, 78), paint(26, 28, 28)
    ring = lambda r, n=28: [(r * np.cos(a), r * np.sin(a)) for a in np.linspace(0, 2 * np.pi, n, endpoint=False)]
    y = p.low(0, 0)
    p.b.prism(shapely.Polygon(ring(3.3)), y - 0.4, y + 0.42, color=stone_["color"], mat=STONE)
    p.b.flat([up(q, y + 0.44) for q in ring(2.95)], [tuple(range(28))], color=(52, 92, 92), mat=POOL)
    p.b.lathe([(0.55, y), (0.4, y + 0.5), (0.22, y + 0.9), (0.24, y + 1.15), (1.05, y + 1.4), (1.12, y + 1.5), (0.2, y + 1.52), (0.14, y + 2.0), (0.62, y + 2.2), (0.66, y + 2.28), (0.1, y + 2.3), (0.09, y + 2.7), (0.3, y + 2.82), (0.32, y + 2.88), (0.05, y + 2.9), (0.03, y + 3.3)], (0, 0, 0), 14, color=green, mat=PAINT)
    lamp = dict(mat=LAMP, color=(255, 214, 160), light=0.5, prog=WITH_LAMPS)
    for a in np.linspace(0, 2 * np.pi, 6, endpoint=False):
        p.d.box((2.2 * np.cos(a), y + 0.5, -2.2 * np.sin(a)), (0.16, 0.08, 0.16), 0.0, **lamp)
    path = shapely.Polygon(ring(7.6, 40)).difference(shapely.Polygon(ring(5.4, 40)))
    low = max(p.low(6.5 * np.cos(a), 6.5 * np.sin(a)) for a in np.linspace(0, 6.28, 12))
    flatten(p.d, path, lambda q: np.stack([q[:, 0], np.full(len(q), low + 0.03), -q[:, 1]], 1), np.array([0.0, 1.0, 0.0]), color=(150, 136, 118), mat=STONE)
    for r0, r1, h, c in ((4.1, 5.1, 0.6, (40, 56, 28)), (8.0, 8.8, 0.45, (44, 60, 30))):
        for a in np.arange(0, 2 * np.pi, np.pi / 2):
            q = shapely.Polygon([(r * np.cos(t), r * np.sin(t)) for r, ts in ((r1, np.linspace(a + 0.22, a + np.pi / 2 - 0.22, 9)), (r0, np.linspace(a + np.pi / 2 - 0.22, a + 0.22, 9))) for t in ts])
            p.d.prism(q, y - 0.3, y + h, color=c, mat=PLANTING)
    pts = ring(5.25, 32)
    for a, c in zip(pts, pts[1:] + pts[:1]):
        if abs(((np.arctan2(a[1], a[0]) + np.pi / 4) % (np.pi / 2)) - np.pi / 4) < 0.14:
            continue
        railing(p.d, [(*a, y), (*c, y)], 0.75, 1.2, "bars", iron["color"], PAINT, 0.2, 0.012)
    for a in np.arange(np.pi / 4, 2 * np.pi, np.pi / 2):
        u, v = 7.4 * np.cos(a), 7.4 * np.sin(a)
        bench(p, u, v, a, y)
    p.place(ring(8.8, 20), y + 3.3)


def bench(p, u, v, a, y):
    """Park bench of dark slats that looks towards the middle."""
    t, o = np.array([-np.sin(a), np.cos(a)]), np.array([np.cos(a), np.sin(a)])
    at = lambda s, d, h: (float(u + t[0] * s + o[0] * d), y + h, -float(v + t[1] * s + o[1] * d))
    for d, h in ((-0.35, 0.45), (-0.22, 0.45), (-0.09, 0.45), (0.05, 0.62), (0.07, 0.75), (0.09, 0.88)):
        p.d.beam(at(-0.9, d, h), at(0.9, d, h), 0.1, 0.035, color=(58, 40, 28), mat=WOOD)
    for s in (-0.85, 0.85):
        p.d.beam(at(s, -0.35, 0), at(s, -0.3, 0.45), 0.05, 0.05, up=(1, 0, 0), color=(26, 28, 28), mat=PAINT)
        p.d.beam(at(s, 0.02, 0), at(s, 0.1, 0.95), 0.05, 0.05, up=(1, 0, 0), color=(26, 28, 28), mat=PAINT)
