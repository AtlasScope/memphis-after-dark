"""City Hall, 125 North Main Street, 1966.

A cage of white Georgia marble in front of black glass: 11 bays of 24 feet by 6, a pier at every bay, a white edge beam at
every floor and, where the two cross, the blunt ends of the beams standing out on both sides of the pier. Storey heights,
fins and beam ends were measured on two photographs whose cameras were solved against the lidar.
"""
from kit import *
from terraces import dish

WHITE = MARBLE
PANEL = (229, 229, 223)
INK = (20, 21, 24)
SILL = 8.85  # top of the first white floor beam
STOREY = 4.07
HEAD = 11.97  # underside of the next one
LONG, SHORT = 7.315, 7.15  # bays
U, V = 21.9, 40.9  # outer faces of the piers
FACE = 0.42  # floor beams stand this far behind the piers
PANE = 0.98  # and the glass this far
LOW, HIGH = 26.3, 30.45  # parapets of the outer strips and of the body
SHOULDER = 18.29  # the body reaches the Front Street face between these two piers


def patterns(m):
    """Window patterns: Front Street, Main Street (lowest and upper floors), the narrow ends."""
    common = dict(storey=STOREY, lift=-0.06, recess=0.12, glass=(17, 21, 27), use=CIVIC, mirror=0.25)
    steel = (150, 146, 134)
    return dict(
        front=m.glazing(bay=LONG, w=6.42, h=2.5, mull=(1.2, 0), bar=0.035, frame=steel, blinds=0.15, seed=0.21, **common),
        main1=m.glazing(bay=LONG / 3, w=2.17, h=2.5, mull=(1.085, 0), bar=0.035, frame=(60, 60, 60), blinds=0.75, seed=0.37, **common),
        main=m.glazing(bay=LONG / 3, w=2.17, h=2.5, bar=0.03, frame=(60, 60, 60), blinds=0.7, seed=0.41, **common),
        slim=m.glazing(bay=1.32, w=1.06, h=2.5, bar=0.03, frame=(60, 60, 60), blinds=0.5, seed=0.55, **common),
        ends=m.glazing(bay=3.62, w=3.36, h=2.5, bar=0.03, frame=(60, 60, 60), blinds=0.5, seed=0.57, **common),
        court=m.glazing(bay=3.3, w=2.7, h=2.4, mull=(1.35, 0), bar=0.05, frame=WHITE, blinds=0.4, seed=0.63, **common),
    )


def beam_ends(b, a, c, at, floors):
    """The projecting ends of the cross beams, one each side of every pier. at: distances of the piers along the wall."""
    for s, sides in at:
        for d in sides:
            for y in floors:
                t, o, _ = axes(a, c)
                p = np.asarray(a, float) + t * (s + 0.63 * d) + o * -0.05
                b.box((p[0], y - 0.2, -p[1]), (0.46, 0.84, 0.92), yaw=float(np.arctan2(-t[1], t[0])), color=WHITE, mat=MATTE, skip=("-z",))


def elevation(m, f, a, c, bays, kind, part, tall=()):
    """One side from corner to corner. tall: the bays that carry a fifth storey."""
    t, o, n = axes(a, c)
    pitch = (n - 0.95) / bays
    P = lambda s, d=0.0: np.asarray(a, float) + t * s - o * d
    piers = [0.475 + pitch * k for k in range(bays + 1)]
    for k in range(bays):
        s0, s1 = piers[k], piers[k + 1]
        rows = 5 if k in tall else 4
        top = HIGH if k in tall else LOW
        y0 = HEAD - STOREY
        p, q = P(s0, PANE), P(s1, PANE)
        dark = dict(color=INK, mat=PAINT)
        if kind == "main":
            wall(m, p, q, y0, y0 + STOREY, part=part["main1"], cols=3, rows=1, **dark)
            wall(m, p, q, y0 + STOREY, y0 + STOREY * rows, part=part["main"], cols=3, rows=rows - 1, **dark)
        elif kind == "front":
            wall(m, p, q, y0, y0 + STOREY * rows, part=part["front"], cols=1, rows=rows, **dark)
        else:
            e = 0.45 + 1.32
            wall(m, p, P(s0 + e, PANE), y0, y0 + STOREY * rows, part=part["slim"], cols=1, rows=rows, margin=0.02, **dark)
            wall(m, P(s0 + e, PANE), P(s1 - e, PANE), y0, y0 + STOREY * rows, part=part["ends"], cols=1, rows=rows, **dark)
            wall(m, P(s1 - e, PANE), q, y0, y0 + STOREY * rows, part=part["slim"], cols=1, rows=rows, margin=0.02, **dark)
        # Floor beams and the attic, whole panels of marble between the piers.
        spans = [(7.2, SILL)] + [(HEAD + STOREY * r, SILL + STOREY * (r + 1)) for r in range(rows - 1)] + [(HEAD + STOREY * (rows - 1), top)]
        for y, z in spans:
            rails(m, P(s0 + 0.4), P(s1 - 0.4), [y], z - y, -FACE, back=PANE, ends=False, color=PANEL, mat=MATTE)
        if kind != "front":
            fins = (pitch / 3, 2 * pitch / 3) if kind == "main" else (1.77, pitch - 1.77)
            ribs(m, a, c, [s0 + x for x in fins], 6.66, top + 0.32, 0.26, -0.12, back=PANE, foot=True, free=(top - 0.1, top + 0.32), color=WHITE, mat=MATTE)
            # Thin marble mullions halve the windows; the lowest floor on Main Street has metal ones instead.
            halves = (pitch / 6, pitch / 2, 5 * pitch / 6) if kind == "main" else (pitch / 2,)
            ribs(m, a, c, [s0 + x for x in halves], SILL + STOREY if kind == "main" else SILL, HEAD + STOREY * (rows - 1), 0.2, -0.66, back=PANE, top=False, color=WHITE, mat=MATTE)
        if k in tall:
            wall(m, P(s0, PANE), P(s1, PANE), HIGH - 0.6, HIGH, color=INK, mat=PAINT)
        # Joints between the marble panels, seen only from the street.
        for y, z in spans:
            for j in range(1, 5):
                s = s0 + pitch * j / 5
                ribs(f, a, c, [s], y + 0.02, z - 0.02, 0.018, -FACE + 0.004, back=FACE + 0.01, top=False, color=(150, 150, 146), mat=MATTE)
    for k, s in enumerate(piers[1:-1], 1):
        high = 31.0 if k in tall or k - 1 in tall else 26.65
        ribs(m, a, c, [s], 7.2, high, 0.88, 0.0, back=PANE, free=(24.9, high), color=WHITE, mat=MATTE)
    ends = [(s, (1,) if k == 0 else (-1,) if k == bays else (-1, 1)) for k, s in enumerate(piers)]
    for r in range(5):
        y = HEAD + STOREY * r
        beam_ends(m, a, c, [e for k, e in enumerate(ends) if r < 4 or k in tall or k - 1 in tall], [y])
    return piers


def column(m, f, x, y, ox, oy, foot=0.0):
    """Ground-floor column: two marble uprights with a black slot between them, a block over the slot. (ox, oy) points out."""
    t = np.array([-oy, ox], float)
    o = np.array([ox, oy], float)
    turn = float(np.arctan2(-t[1], t[0]))
    c = np.array([x, y], float)
    for s in (-0.46, 0.46):
        p = c + t * s - o * 0.55
        m.box((p[0], (7.2 + foot) / 2 - 0.75, -p[1]), (0.36, 7.2 - foot + 1.5, 1.1), yaw=turn, color=WHITE, mat=MATTE, skip=("+y", "-y"))
    p = c - o * 0.62
    m.box((p[0], (6.2 + foot) / 2 - 0.75, -p[1]), (0.6, 6.2 - foot + 1.5, 0.9), yaw=turn, color=INK, mat=PAINT, skip=("+y", "-y"))
    p = c - o * 0.42
    m.box((p[0], 6.72, -p[1]), (0.62, 1.05, 1.0), yaw=turn, color=WHITE, mat=MATTE, skip=("+y",))


def build(m, f):
    part = patterns(m)
    ring = rect(-U, -V, U, V)
    south, east, north, west = (side(ring, i) for i in range(4))
    elevation(m, f, *south, 6, "ends", part)
    pe = elevation(m, f, *east, 11, "main", part)
    elevation(m, f, *north, 6, "ends", part)
    pw = elevation(m, f, *west, 11, "front", part, tall=(3, 4, 5, 6, 7))
    for x in (-1, 1):
        for y in (-1, 1):
            u, v = x * (U - 0.475), y * (V - 0.475)
            blk(m, u - 0.475, u + 0.475, v - 0.475, v + 0.475, 7.2, 26.65, color=WHITE, mat=MATTE)
            u1, v1 = x * (U - PANE), y * (V - PANE)  # where the glass of the two sides meets
            blk(m, u1 - 0.06, u1 + 0.06, v1 - 0.06, v1 + 0.06, 7.2, LOW - 0.1, color=INK, mat=PAINT)
            # The corner is a cluster: a slot on either face.
            for dx, dy in ((x, 0), (0, y)):
                blk(f, u + dx * 0.47 - (0.06 if dy else 0.012), u + dx * 0.47 + (0.06 if dy else 0.012), v + dy * 0.47 - (0.06 if dx else 0.012), v + dy * 0.47 + (0.06 if dx else 0.012), 8.9, 26.0, color=(60, 60, 60), mat=MATTE)
    # Ground floor: columns all round, a marble box set back behind them under a black band.
    core = rect(-15.9, -35.0, 15.9, 35.0)
    soffit(m, rect(-U + 0.45, -V + 0.45, U - 0.45, V - 0.45), 7.2, [core], color=(214, 212, 204), mat=MATTE)
    for k in range(12):
        v = -V + pe[k]
        column(m, f, U, v, 1, 0)
        column(m, f, -U, v, -1, 0, foot=-0.4)
        if 0 < k < 11:
            for s in (-1, 1):
                blk(m, min(s * 15.9, s * 20.9), max(s * 15.9, s * 20.9), v - 0.24, v + 0.24, 6.0, 7.2, skip="t", color=(218, 217, 210), mat=MATTE, ao=0.75)
    for k in range(1, 6):
        u = -U + 0.475 + (2 * U - 0.95) / 6 * k
        column(m, f, u, V, 0, 1)
        column(m, f, u, -V, 0, -1)
    door = 3.2
    stone = dict(color=(224, 222, 212), mat=STONE, ao=0.8)
    for i in range(4):
        a, c = side(core, i)
        for y0, y1, kw in ((FOOT, 4.35, stone), (4.35, 7.2, dict(color=INK, mat=PAINT, ao=0.6))):
            if i == 1:
                wall(m, a, (15.9, -door), y0, y1, **kw)
                wall(m, (15.9, door), c, y0, y1, **kw)
            else:
                wall(m, a, c, y0, y1, **kw)
    lobby = m.glazing(bay=3.2, storey=7.2, w=3.05, h=6.6, lift=-0.2, recess=0.1, mull=(1.55, 2.9), bar=0.04, frame=(40, 40, 42), glass=(16, 18, 21), blinds=0.0, level=0.008, use=OFFICE + ONE_ROOM, shop=True, seed=0.77)
    wall(m, (13.4, -door), (13.4, door), 0.0, 7.2, part=lobby, cols=2, rows=1, color=INK, mat=PAINT)
    for s in (-1, 1):
        blk(m, 13.4, 15.9, s * door - 0.01, s * door + 0.01, 0, 7.2, color=(224, 222, 212), mat=STONE, ao=0.6)
    blk(m, 15.2, 15.9, -0.4, 0.4, 0, 7.2, color=WHITE, mat=MATTE)
    seal(m, f)
    roofs(m, f, part)
    terrace(m, f)
    return dict(places={"cityhall": (rect(-U, -V, U, V), 31.0)})


def roofs(m, f, part):
    body = [(-16.0, -33.5), (15.8, -33.5), (15.8, 33.5), (-16.0, 33.5), (-16.0, SHOULDER), (-U + 0.9, SHOULDER), (-U + 0.9, -SHOULDER), (-16.0, -SHOULDER)]
    courts = [rect(-8.4, 11.7, 8.5, 28.5), rect(-8.4, -28.3, 8.5, -11.7)]
    outer = Polygon(rect(-U + PANE, -V + PANE, U - PANE, V - PANE)).difference(Polygon(body))
    lid(m, outer, 24.9, color=MEMBRANE, mat=MATTE)
    # Behind the parapets: the inner faces and their tops.
    for (a, c), tall in ((side(rect(-U, -V, U, V), i), i == 3) for i in range(4)):
        t, o, n = axes(a, c)
        P = lambda s, d: np.asarray(a, float) + t * s - o * d
        parts = [(0.5, n - 0.5, LOW)] if not tall else [(0.5, V - SHOULDER, LOW), (V - SHOULDER, V + SHOULDER, HIGH), (V + SHOULDER, n - 0.5, LOW)]
        for s0, s1, y in parts:
            wall(m, P(s1, PANE), P(s0, PANE), y - 1.5 if y == LOW else y - 0.6, y, color=PANEL, mat=MATTE)
            m.flat([up(P(s0, PANE), y), up(P(s0, FACE), y), up(P(s1, FACE), y), up(P(s1, PANE), y)], [(0, 1, 2, 3)], color=PANEL, mat=MATTE)
    lid(m, grow(body, -0.35), 29.9, [grow(c, 0.3) for c in courts], color=(178, 183, 189), mat=MATTE)
    r = ccw(body)
    for i, (p, q) in enumerate(zip(r, np.roll(r, -1, 0))):
        front = p[0] < -20 and q[0] < -20
        if not front:
            wall(m, p, q, 24.9, HEAD + STOREY * 4, part=part["court"], rows=1, color=INK, mat=PAINT)
            wall(m, p, q, HEAD + STOREY * 4, HIGH, color=PANEL, mat=MATTE)
        inner = grow(r, -0.35)
        a, c = inner[i], inner[(i + 1) % len(r)]
        wall(m, c, a, 29.9, HIGH, color=PANEL, mat=MATTE, ao=0.8)
    cap(m, body, HIGH, 0.35, color=PANEL, mat=MATTE)
    for c in courts:
        q = ccw(c)
        for a, e in zip(q, np.roll(q, -1, 0)):
            wall(m, e, a, 6.8, 8.9, color=PANEL, mat=MATTE, ao=0.3)
            wall(m, e, a, 8.9, 8.9 + STOREY * 5, part=part["court"], rows=5, color=PANEL, mat=MATTE, ao=lambda p: np.clip((p[:, 1] - 8.9) / 21, 0.25, 1))
            wall(m, e, a, 8.9 + STOREY * 5, 30.35, color=PANEL, mat=MATTE)
        # The floor lies lower along the two short sides.
        v0, v1 = c[0][1], c[2][1]
        wall(m, (-8.4, v0 + 2.0), (8.5, v0 + 2.0), 6.8, 8.95, color=PANEL, mat=MATTE, ao=0.3)
        wall(m, (8.5, v1 - 2.2), (-8.4, v1 - 2.2), 6.8, 8.95, color=PANEL, mat=MATTE, ao=0.3)
        lid(m, rect(-8.4, v0 + 2.0, 8.5, v1 - 2.2), 8.95, color=(120, 120, 116), ao=0.35)
        for low in (rect(-8.4, v0, 8.5, v0 + 2.0), rect(-8.4, v1 - 2.2, 8.5, v1)):
            lid(m, low, 6.8, color=(96, 96, 94), ao=0.25)
        for i in range(4):
            j = (i + 1) % 4
            g = grow(q, 0.3)
            m.flat([up(g[i], 30.35), up(g[j], 30.35), up(q[j], 30.35), up(q[i], 30.35)], [(0, 1, 2, 3)], color=PANEL)
            wall(m, g[i], g[j], 29.9, 30.35, color=PANEL)
    # Lift heads and air handlers as the aerial of 2025 shows them, and the hoop frame over the council chamber.
    blk(m, -7.5, 1.5, -4.2, 4.2, 29.9, 30.5, color=(196, 200, 204))
    blk(m, -20.4, -17.2, -4.0, -1.0, 29.9, 32.0, color=(150, 152, 150), mat=PAINT)
    blk(m, -20.2, -17.6, 3.0, 5.4, 29.9, 31.3, color=(168, 170, 168), mat=PAINT)
    for v in grid(-16.0, 5.0, 6):
        blk(f, 6.0, 11.0, v - 0.08, v + 0.08, 30.9, 31.05, color=(228, 228, 226), mat=PAINT, skip="")
        for u in (6.0, 11.0):
            blk(f, u - 0.06, u + 0.06, v - 0.06, v + 0.06, 29.9, 30.9, color=(228, 228, 226), mat=PAINT)
    for u in (6.0, 11.0):
        blk(f, u - 0.08, u + 0.08, -16.0, 5.0, 30.9, 31.05, color=(228, 228, 226), mat=PAINT, skip="")
    equipment(f, rect(-15, -10.5, -8, 11), 29.9, seed=4, density=1.6, big=False)
    railing(f, [(-U + 0.8, -SHOULDER - 0.4, 26.3), (-U + 0.8, -25.2, 26.3)], h=0.7, kind="rails", color=(30, 30, 32))
    railing(f, [(-U + 0.8, SHOULDER + 0.4, 26.3), (-U + 0.8, 25.2, 26.3)], h=0.7, kind="rails", color=(30, 30, 32))


def seal(m, f):
    """The city seal over the Main Street door: a square granite plaque with a steamboat, cotton, an oak leaf and a gear."""
    at = lambda u, y: (U + 0.95, y, -u)
    right, upw = (0, 0, -1), (0, 1, 0)
    y0, y1 = 3.75, 7.9
    granite, dark, pale, copper = (118, 124, 128), (88, 84, 84), (206, 206, 200), (98, 170, 146)
    plate = box(-2.05, y0, 2.05, y1)
    sheet(m, plate, (U + 0.55, 0, 0), right, upw, 0.42, 0.0, color=granite, mat=STONE)
    r = lambda s: Polygon([(s * np.sign(np.cos(a)) * abs(np.cos(a)) ** 0.62, 5.85 + s * np.sign(np.sin(a)) * abs(np.sin(a)) ** 0.62) for a in np.linspace(0, 2 * np.pi, 28, endpoint=False)])
    base = (U + 0.55, 0, 0)
    sheet(m, r(1.62).difference(r(1.22)), base, right, upw, 0.56, 0.42, color=dark, mat=METAL)
    sheet(m, r(1.22), base, right, upw, 0.44, color=pale, mat=MATTE)
    boat = shapely.union_all([box(-1.05, 5.62, 1.05, 5.74), box(-0.85, 5.8, 1.0, 5.9), box(-0.85, 6.0, 0.95, 6.05), box(-0.4, 6.05, 0.5, 6.12), *[box(x - 0.02, 5.74, x + 0.02, 6.05) for x in np.linspace(-0.8, 0.9, 11)], box(-0.42, 6.1, -0.35, 6.72), box(-0.25, 6.1, -0.18, 6.72)])
    sheet(f, boat, base, right, upw, 0.55, 0.44, color=copper, mat=METAL)
    leaf = shapely.union_all([shapely.Point(-0.72 + 0.16 * np.cos(a), 6.42 + 0.2 * np.sin(a)).buffer(0.1, 2) for a in np.linspace(0, 6.28, 6)[:-1]] + [box(-0.74, 5.98, -0.7, 6.4)])
    gear = shapely.Point(0.45, 6.5).buffer(0.2, 4).difference(shapely.Point(0.45, 6.5).buffer(0.07, 3))
    star = Polygon([(-0.42 + (0.24 if k % 2 else 0.1) * np.cos(k * np.pi / 8), 5.15 + (0.24 if k % 2 else 0.1) * np.sin(k * np.pi / 8)) for k in range(16)])
    boll = shapely.Point(0.4, 5.25).buffer(0.2, 4)
    for g in (leaf, gear, star, boll):
        sheet(f, g, base, right, upw, 0.53, 0.44, color=copper, mat=METAL)
    letters = dict(font="alfa-slab-one", cap=0.2, depth=0.03, curve=2, color=(158, 154, 150), mat=METAL)
    x = U + 0.55 + 0.56
    for text, u, y, rgt, upx in (("MEMPHIS", 0, 7.15, right, upw), ("TENNESSEE", 0, 4.36, right, upw), ("SHELBY", -1.32, 5.85, (0, 1, 0), (0, 0, 1)), ("COUNTY", 1.32, 5.85, (0, -1, 0), (0, 0, -1))):
        f.text(text, (x, y, -u), right=rgt, up=upx, **letters)
    for u in (-1.15, 1.15):
        ribs(m, (U, -4), (U, 4), [4 + u], 7.6, 8.9, 0.2, 0.6, back=0.3, color=(70, 72, 76), mat=METAL)


def quilt(b, u, v0, v1, y0, y1, kind, one, two):
    """One of the painted panels along Front Street: patterns taken from quilts, facing west."""
    w, h = v1 - v0, y1 - y0
    base = (u, y0, -v1)
    right, upw = (0, 0, 1), (0, 1, 0)
    sheet(b, box(0, 0, w, h), base, right, upw, 0.05, -0.05, color=one, mat=PAINT)
    marks = []
    if kind == "zig":
        for x in np.arange(-h, w, 0.62):
            marks.append(Polygon([(x, 0), (x + 0.3, 0), (x + 0.3 + h, h), (x + h, h)]))
    elif kind == "tri":
        s = 0.48
        for i in range(int(w / s)):
            for j in range(int(h / s)):
                marks.append(Polygon([(i * s, j * s), ((i + 1) * s, j * s), ((i + (j + i) % 2) * s, (j + 1) * s)]))
    elif kind == "ring":
        for r in (1.15, 0.72, 0.3):
            marks.append(shapely.Point(w / 2, h / 2).buffer(r, 5).difference(shapely.Point(w / 2, h / 2).buffer(r - 0.2, 5)))
    elif kind == "maze":
        for cx, cy in ((w * 0.25, h * 0.27), (w * 0.75, h * 0.27), (w * 0.25, h * 0.75), (w * 0.75, h * 0.75)):
            for r in (0.62, 0.36, 0.12):
                marks.append(box(cx - r, cy - r, cx + r, cy + r).difference(box(cx - r + 0.11, cy - r + 0.11, cx + r - 0.11, cy + r - 0.11)))
    else:
        s = 0.5
        for i in range(int(w / s) + 1):
            for j in range(int(h / s) + 1):
                if (i + j) % 2:
                    marks.append(box(i * s, j * s, (i + 0.62) * s, (j + 0.62) * s))
    for g in marks:
        sheet(b, g.intersection(box(0.04, 0.04, w - 0.04, h - 0.04)), base, right, upw, 0.062, color=two, mat=PAINT)


def balustrade(m, f, a, c, foot):
    """The concrete wall that holds up the platform, with its blocky balustrade. a, c: left to right seen from the street."""
    stone, dark = dict(color=(176, 168, 152)), dict(color=(70, 70, 70))
    wall(m, a, c, foot, -0.05, **stone, mat=CONCRETE)
    rails(m, a, c, [-0.05], 0.28, 0.22, back=0.6, free=True, **stone, mat=MATTE)
    rails(m, a, c, [0.92], 0.2, 0.1, back=0.5, free=True, color=(132, 128, 120), mat=MATTE)
    length = axes(a, c)[2]
    n = int(length / 0.62)
    for heavy, b, w, look in ((True, m, 1.1, dark), (False, f, 0.3, stone)):
        ribs(b, a, c, [length * k / n for k in range(n + 1) if (k % 9 == 0) == heavy], 0.23, 0.92, w, -0.02, back=0.46, top=False, free=(0.23, 0.92), **look, mat=MATTE)


def terrace(m, f):
    """The platform above Front Street and Adams Avenue: walls with balustrades, steps, quilt panels and bowl planters.
    Its paving belongs to the plaza (plaza.py)."""
    stone = (176, 168, 152)
    u, south = -33.2, -54.2
    street = lambda v: -1.9 - 0.026 * (v + 40)
    for a, c, foot in (((u, 12.6), (u, south), -4.6), ((u, 46.0), (u, 20.6), -4.6), ((u, south), (40.1, south), -2.2)):
        balustrade(m, f, a, c, foot)
    # Steps down to the street opposite the north bays, with sandstone cheeks and pipe rails.
    for v in (12.6, 20.6):
        blk(m, u - 4.6, u + 4.4, v - 0.2, v + 0.2, -4.6, 0.24, color=stone, mat=CONCRETE)
    foot = street(16.6) - 0.35
    stairs(m, (u - 4.4, 16.6), (u + 0.4, 16.6), foot, 0.12, 7.6, color=(158, 152, 140), mat=CONCRETE)
    for v in (14.6, 18.6):
        railing(f, [(u - 4.2, v, foot + 0.1), (u + 0.4, v, 0.12)], h=0.9, post=2.2, kind="rails", color=(120, 122, 124), mat=METAL)
    panels = [("check", (62, 122, 100), (196, 208, 196)), ("zig", (74, 112, 160), (206, 214, 220)), ("zig", (104, 104, 104), (214, 214, 208)), ("tri", (222, 214, 200), (134, 52, 46)), ("ring", (52, 108, 160), (160, 132, 70)), ("check", (198, 178, 72), (62, 56, 44)),
              ("tri", (184, 112, 52), (112, 58, 34)), ("maze", (44, 110, 88), (200, 208, 200)), ("zig", (220, 212, 200), (166, 58, 50)), ("check", (38, 37, 37), (196, 172, 92)), ("tri", (150, 186, 162), (222, 216, 204))]
    v = 1.2
    for kind, one, two in panels:
        quilt(f, u + 1.3, v - 3.5, v, 0.03, 3.1, kind, one, two)
        blk(m, u + 1.24, u + 1.36, v - 3.5, v, 0.03, 3.1, color=one, mat=PAINT)
        v -= 3.95
    # Glass-fibre bowls on the pavement below.
    for v in (26.0, 9.0, -8.0, -25.0, -41.0):
        dish(m, (u - 3.4, v), street(v))