"""Waterford Plaza and the Tower at Peabody Place, and what the office fronts of this district share: glass walls, shop fronts
and open car park decks.

Plans, roof steps and heights: 2017 lidar. Bays and storeys: counted on the architects' photographs and, for walls that no
photograph shows, on the June 2025 aerial, in which the leaning east walls can be read.
"""
from kit import *

WHITE = (212, 208, 194)
CREAM = (214, 205, 184)
BLUE = (22, 44, 62)
INK = (34, 38, 44)
BRICK_RED = (128, 72, 56)


def sheer(f, y0, y1, bay, storey, s0=0.0, s1=None, out=0.0, glass=BLUE, frame=INK, mirror=0.55, level=0.018, seed=0.37, mull=(0, 0), b=None, use=OFFICE, blinds=0.15, cell=(0, 0), **kw):
    """Glass wall from floor to ceiling."""
    s1 = f.n if s1 is None else s1
    cols, rows = max(1, round((s1 - s0) / bay)), max(1, round((y1 - y0) / storey))
    q = lambda x: max(1, round(x * 32)) / 32
    w, h = q((s1 - s0) / cols), q((y1 - y0) / rows)
    win = dict(bay=w, storey=h, w=w - 0.02, h=h - 0.24, mull=mull, bar=0.04, frame=frame, glass=glass, mirror=mirror, blinds=blinds, recess=0.02, use=use, level=level, seed=seed)
    return f.plane(y0, y1, s0, s1, out, win=win, cols=cols, rows=rows, cell=cell, b=b, color=frame, **kw)


def shopfront(f, s0, s1, y0, y1, bay=3.2, out=-0.25, color=INK, level=0.02, seed=0.5, b=None, use=SHOP):
    """Glazed ground floor with a stall riser and a transom. use: shops drawn by lot, or a room of one kind (+ ONE_ROOM)."""
    n = max(1, round((s1 - s0) / bay))
    w, h = round((s1 - s0) / n * 32) / 32, round((y1 - y0) * 32) / 32
    win = dict(bay=w, storey=h, w=w - 0.12, h=h - 0.35, lift=0.1, mull=(w / 2, max(0.5, h - 1.25)), bar=0.04, frame=color, glass=(26, 30, 34), recess=0.05, use=use, shop=True, level=level, seed=seed)
    return f.plane(y0, y1, s0, s1, out, win=win, cols=n, rows=1, b=b, color=color)


def decks(f, y0, y1, rows, cols, win=None, pier=0.6, rail=1.05, depth=0.5, s0=0.0, s1=None, seed=0.4, **kw):
    """Open car park: parapets and columns in front of dark decks with strip lights."""
    f.grid(y0, y1, cols, rows, pier, rail + 0.55, depth, s0=s0, s1=s1, sill=rail / (rail + 0.55), win=dict(mull=(0, 0), deck=True, use=PARKING, frame=(120, 118, 112), seed=seed) | (win or {}), **kw)
    return f


BRIDGE = {"color": (212, 212, 206), "mat": PAINT}


def footbridge(S, sides, low, sill, head, eave, seed=0.87, level=0.006, ends="\\/"):
    """The long sides of a glazed bridge between two buildings: a deep white sill, posts in pairs, and tubes that lean to and
    fro in front of the glass, as a photograph shows them over Peabody Place. Heights come from the lidar. ends: whether a
    tube comes down from the first corner and goes up to the last one."""
    b = S.b
    for k, f in enumerate(sides):
        shopfront(f, 0, f.n, sill, head, 1.9, out=-0.35, color=(168, 174, 174), level=level, seed=seed + 0.02 * k, use=OFFICE + ONE_ROOM)
        f.block(0, f.n, low, sill, 0.0, -0.5, "lr", b=b, **BRIDGE)
        f.block(0, f.n, head, eave, 0.0, -0.5, "lr", b=b, **BRIDGE)
        n = max(1, round(f.n / 7.6))
        w, gap = f.n / n / 2, 0.38
        runs = [((c - w + gap, sill), (c, head)) for c in 2 * w * np.arange(1, n)] + [((c, head), (c + w - gap, sill)) for c in 2 * w * np.arange(1, n)]
        runs += [((0.0, head), (w - gap, sill))] * ("\\" in ends) + [((f.n - w + gap, sill), (f.n, head))] * ("/" in ends)
        for (s0, y0), (s1, y1) in runs:
            b.beam(f.at(s0, y0, -0.14), f.at(s1, y1, -0.14), 0.2, 0.2, **BRIDGE)
        f.ribs([w * (2 * j + 1) + e for j in range(n) for e in (-gap, gap)], sill, head, 0.18, -0.02, -0.3, "tb", **BRIDGE)


def vault(b, f, g, eave, rise, steps=8, **kw):
    """A round metal roof from side to side. f and g: the long sides, each seen from outside."""
    a0, a1, c1, c0 = (np.array(p) for p in (f.p(0, 0.1), f.p(f.n, 0.1), g.p(0, 0.1), g.p(g.n, 0.1)))
    half = np.linalg.norm(c0 - a0) / 2
    r = (half**2 + rise**2) / (2 * rise)
    x = np.linspace(-1, 1, steps + 1)
    y, across = eave + rise - r + np.sqrt(r**2 - (half * x) ** 2), (c0 - a0) / (2 * half)
    lean = half * x / r
    pos = np.concatenate([[up(p + (q - p) * (t + 1) / 2, h) for t, h in zip(x, y)] for p, q in ((a0, c0), (a1, c1))])
    nrm = np.tile(np.stack([across[0] * lean, np.sqrt(1 - lean**2), -across[1] * lean], 1), (2, 1))
    k = np.arange(steps)
    m = steps + 1
    b.add(pos, nrm, np.concatenate([np.stack([k, k + m, k + m + 1], 1), np.stack([k, k + m + 1, k + 1], 1)]), uv=np.stack([np.repeat([0.0, f.n], m), np.tile((x + 1) * half, 2)], 1), **kw)


# Waterford Plaza -------------------------------------------------------------------------------------------------------
def waterford():
    """A comb of white piers, set back step by step along the street. In every gap a window beside a balcony."""
    S = Site("waterford_plaza")
    b, d = S.b, S.d
    skin = {"color": CREAM, "mat": CONCRETE}
    floors, first, st, top, rim, low_top = 15, 3.6, 2.825, 46.9, 47.45, 43.65
    # Edges of the white wall strip by strip, 3 m of wall and 5.4 m of balcony each, as the lidar has them
    cut = [33.4, 24.9, 15.6, 7.4, -0.8, -8.6, -17.4, -25.5, -33.6]
    west = [(v0, v1, u) for v0, v1, u in zip(cut, cut[1:], (-14.8, -13.1, -11.4, -9.5, -8.0, -6.0, -4.2, -2.7))]
    east = [(v1, v0, u) for v0, v1, u in zip(cut, cut[1:], (5.2, 6.4, 7.9, 10.6, 11.8, 13.3, 16.3, 16.9))][::-1]
    glass = dict(bay=2.0, storey=round(st * 32) / 32, w=1.94, h=2.45, mull=(0, 0), frame=(200, 196, 184), glass=(24, 40, 58), mirror=0.35, blinds=0.6, use=FLATS, recess=0.04)
    dark = dict(bay=2.6, storey=round(st * 32) / 32, w=2.4, h=2.3, mull=(1.2, 0), frame=(70, 72, 76), glass=(22, 26, 32), mirror=0.1, blinds=0.5, use=FLATS, recess=0.05)
    outline = []
    for side, rows in ((0, west), (1, east)):
        for i, (v0, v1, u) in enumerate(rows):
            f = S.face((u, v0), (u, v1))
            outline += [(u, v0), (u, v1)]
            hi = low_top if side == 0 and i > 5 else rim
            n = floors - (hi < rim)
            f.plane(-2, hi, 0, 2.6, **skin)  # the pier
            f.plane(first, first + st * n, 2.6, 4.5, out=-0.5, win=glass | {"seed": 0.11 + 0.05 * i + 0.4 * side}, cols=1, rows=n, color=(200, 196, 184))
            f.plane(first, first + st * n, 4.5, f.n, out=-1.7, win=dark | {"seed": 0.13 + 0.05 * i + 0.4 * side}, cols=1, rows=n, color=(150, 146, 134))
            S.face(f.p(2.6), f.p(2.6, -1.7)).plane(-2, hi, **skin)
            S.face(f.p(f.n, -1.7), f.p(f.n)).plane(-2, hi, color=CREAM, mat=CONCRETE, ao=0.75)
            f.plane(first + st * n, hi, 2.6, f.n, out=0.0, **skin)
            f.block(2.6, f.n, first + st * n - 0.25, first + st * n, 0.0, -1.7, "lrt", **skin)
            for k in range(n):
                y = first + st * k
                f.block(2.6, f.n + 0.0, y - 0.32, y, 0.45, -1.7, "l", **skin)  # slab, a hand's breadth proud of the wall
                f.block(4.5, 4.62, y, y + st - 0.3, -0.5, -1.7, "tb", b=d, **skin)
                for s0, s1, o in ((4.55, f.n - 0.1, 0.38),):
                    p = [f.at(s0, y, o), f.at(s1, y, o)]
                    d.beam(np.add(p[0], (0, 1.05, 0)), np.add(p[1], (0, 1.05, 0)), 0.06, 0.05, color=BLACK, mat=PAINT)
                    f.plane(y + 0.08, y + 1.02, s0, s1, o, b=d, color=(34, 34, 36), mat=LATTICE)
                    S.face(f.p(s0, -0.4), f.p(s0, o)).plane(y + 0.08, y + 1.05, b=d, color=(34, 34, 36), mat=LATTICE)
            # Ground floor
            shopfront(f, 2.7, f.n - 0.1, -0.2, 3.2, 2.6, out=-0.9, level=0.012, use=FLATS + ONE_ROOM) if side == 0 else f.plane(-2, first, 2.6, f.n, out=-0.3, **skin)
            f.plane(-2, -0.2, 2.6, f.n, out=-0.3, **skin)
    # Ends: blank cream walls with one column of slots
    for a, c in (((5.2, 33.4), (-14.8, 33.4)), ((-2.7, -33.6), (16.9, -33.6))):
        f = S.face(a, c)
        f.cut([box(f.n / 2 + e - 0.5, first + st * k + 0.7, f.n / 2 + e + 0.5, first + st * k + 2.1) for k in range(floors) for e in (-1.1, 1.1)], -2, rim, 0 if a[1] > 0 else 5.3, f.n, depth=0.2, behind=dict(win=glass | dict(bay=1.0, storey=1.40625, w=0.96, h=1.36, seed=0.9), color=(200, 196, 184)), **skin)
        if a[1] < 0:
            f.plane(-2, low_top, 0, 5.3, **skin)
    # Steps between the strips are walls too
    for rows in (west, east):
        for i, ((v0, v1, u), (w0, w1, x)) in enumerate(zip(rows, rows[1:])):
            S.face((u, v1), (x, w0)).plane(-2, low_top if rows is west and i > 5 else rim, color=CREAM, mat=CONCRETE)
    hull = Polygon([*[(u, v) for v0, v1, u in west for v in (v0, v1)], *[(u, v) for v0, v1, u in east for v in (v0, v1)]]).buffer(0)
    low = box(-9, -26.8, 0.6, -17.4).union(box(-9, -40, 2.6, -26.8)).intersection(hull).buffer(0)
    high = hull.difference(low).buffer(0)
    for part, y, edge in ((high, top, rim), (low, 43.15, low_top)):
        lid(b, part, y, color=(186, 184, 178))
        ring = ccw(list(part.exterior.coords)[:-1])
        upright(b, grow(ring, -0.25), y, edge, inward=True, color=(196, 188, 170))
        sweep(b, ring, [(-0.25, 0), (0, 0)], edge, **skin)
    for a, c in (((0.6, -17.4), (0.6, -26.8)), ((2.6, -26.8), (2.6, -33.6)), ((0.6, -26.8), (2.6, -26.8)), ((-6.0, -17.4), (0.6, -17.4))):
        S.face(a, c).plane(43.15, rim, **skin)
    for r_, y in (((11, -9.2, 18, 0.3), 51.8), ((7, 15.8, 12.3, 22.7), 50.0)):
        solid(b, rect(*r_), -2, y, top_kw={"color": (176, 172, 162)}, **skin)
    equipment(d, rect(-8, -14, 4, 28), top, seed=21, density=1.2, big=False)
    # Entrance hall roof on four legs
    p = (-17.6, -10.4, -7.6, -2.4)
    solid(b, rect(*p), 3.5, 4.85, bottom=True, **skin)
    lid(b, grow(rect(*p), -0.7), 3.48, down=True, color=(226, 214, 184), light=0.05, ao=1.0)
    for u in (-17.1, -8.4):
        for v in (-9.9, -2.9):
            b.box((u, 0.75, -v), (0.9, 5.6, 0.9), skip=("+y", "-y"), **skin)
    f = S.face((-17.6, -2.4), (-17.6, -10.4))
    f.text(4.0, 3.92, "Waterford Plaza", 0.62, 0.06, font="lobster", depth=0.05, color=(110, 104, 98), mat=PAINT)
    f = S.face((-8.0, -2.4), (-8.0, -10.4))
    f.block(2.2, 5.8, -1, 3.3, 0.15, -0.2, **skin)
    shopfront(f, 2.6, 5.4, 0.0, 2.5, 1.4, out=0.17, level=0.03, use=FLATS + ONE_ROOM)
    f.text(4.0, 2.72, "200", 0.34, 0.18, font="lora", weight=700, depth=0.03, color=(90, 84, 76))
    S.place(hull.convex_hull, 48)
    return S


# The Tower at Peabody Place --------------------------------------------------------------------------------------------
PLINTH = {"color": (96, 88, 82), "mat": STONE}  # darker stone at the foot, seen on one corner in the night photograph


def arcade(S, ring, open_side, skin):
    """The covered walk before the Tower, twelve metres high: pairs of tall openings at the pavement, pairs of small square
    windows over them, a parapet that steps up at every pier. open_side: the direction of the street."""
    b, d = S.b, S.d
    pane = dict(bay=1.625, storey=1.625, w=1.6, h=1.6, mull=(0.8, 0.8), frame=(60, 64, 68), glass=(24, 34, 44), mirror=0.3, recess=0.03, level=0.02, seed=0.44)
    for f in S.faces(ring):
        if f.o @ open_side < -0.5:
            continue
        long = f.n > 6
        n = max(1, round(f.n / 5.9))
        w = f.n / n
        at = [(k + 0.5) * w + e * w * 0.215 for k in range(n) for e in ((-1, 1) if long else (0,))]
        f.cut([box(s - 0.95, FOOT, s + 0.95, 6.9) for s in at], FOOT - 1, 7.7, depth=0.65, **skin | {"mat": STONE})
        f.cut([box(s - 0.92, FOOT, s + 0.92, 6.9) for s in at], FOOT - 1, 0.95, out=0.06, depth=0.72, **PLINTH)
        f.cut([box(s - 0.8, 8.6, s + 0.8, 10.2) for s in at], 7.7, 12.15, depth=0.3, behind=dict(win=pane, color=(60, 64, 68)), **skin)
        for s in at:
            f.block(s - 0.95, s + 0.95, 8.36, 8.6, 0.1, b=d, skip="b", **skin)
        f.rails([7.3, 11.3], 0.32, 0.16, **skin)
        for k in range(n + 1):
            m = min(max(k * w, 0.5), f.n - 0.5)
            f.block(m - 0.5, m + 0.5, FOOT - 1, 12.9, 0.24, -0.35, "b", **skin)
            f.block(m - 0.58, m + 0.58, FOOT - 1, 1.0, 0.32, -0.43, "b", **PLINTH)
            f.block(m - 0.56, m + 0.56, 6.9, 7.12, 0.31, -0.4, "", d, **skin)
        for s in at if long else ():
            d.box(f.at(s, 7.24, -1.2), (0.34, 0.1, 0.34), yaw=f.yaw, color=(255, 214, 160), mat=LAMP, light=1.2, skip=("+y",))
            f.block(m - 0.6, m + 0.6, 12.9, 13.1, 0.34, -0.45, b=d, **skin)
    roof(b, ring, 11.75, 0.35, color=(196, 192, 182), wall=skin["color"], mat=CONCRETE)
    lid(b, grow(ccw(ring), -0.6), 7.3, down=True, color=(206, 190, 160), light=0.006, prog=WITH_LAMPS)


def tower():
    """White piers in front of paired windows, glass turrets at the corners, a last storey behind round-headed pilasters.
    Fifteen storeys of 3.92 m, three of them in the base. The rhythm of the windows was measured on the north and east walls,
    which the leaning aerial picture of 2025 shows."""
    S = Site("tower_peabody_place")
    b, d = S.b, S.d
    skin = {"color": (222, 210, 190), "mat": CONCRETE}
    trim = {"color": (232, 224, 208), "mat": CONCRETE}
    st, first, top = 3.92, 11.6, 59.0
    pane = dict(mull=(0, 0), frame=(60, 64, 68), glass=(22, 34, 46), mirror=0.45, blinds=0.2, level=0.018)
    U, V = 18.6, 24.5
    low, high = first + st * 9, 54.3  # the strips of two storeys lie between these
    fronts = [((-10.3, -V), (10.3, -V)), ((U, -16.5), (U, 16.5)), ((10.3, V), (-10.3, V)), ((-U, 16.5), (-U, -16.5))]
    for i, (a, c) in enumerate(fronts):
        f = S.face(a, c)
        half, m = i % 2, f.n / 2
        pairs = (-9.15, -3.05, 3.05, 9.15) if half else (-3.05, 3.05)
        wide = 14.45 if half else 8.1
        at = [(m - wide, 2.75), (m + wide, 2.75)] + [(m + p + e * 1.38, 1.85) for p in pairs for e in (-1, 1)]
        piers = [m + p for p in ((-12.2, -6.1, 0, 6.1, 12.2) if half else (-6.1, 0, 6.1))]
        f.bays(first, low, at, 9, 2.12, 0.35, win=pane | {"seed": 0.21 + 0.1 * i}, **skin)
        f.bays(low, high, at, 1, 1.9, 0.4, sill=0.55, win=pane | dict(mull=(0, 2.7), bar=0.35, seed=0.27 + 0.1 * i), **skin)
        for s in [0.18, *piers, f.n - 0.18]:
            f.block(s - 0.24, s + 0.24, first, high, 0.25, 0.0, "tb", **skin)
        f.rails([low - 0.2], 0.4, 0.3, **trim)
        f.block(-0.1, f.n + 0.1, high - 0.1, high + 0.5, 0.45, -1.0, **trim)
        # Base: a giant order of piers three storeys high, open behind the arcades
        n = 6 if half else 4
        f.grid(-0.2, first - 0.4, n, 1, 1.9, 1.4, 0.9, sill=0.15, foot=FOOT - 1, win=dict(mull=(1.7, 3.3), bar=0.12, frame=(50, 54, 58), glass=(26, 30, 34), use=OFFICE + ONE_ROOM, shop=True, level=0.018, seed=0.5 + 0.1 * i), **trim)
        f.plane(FOOT - 1, -0.2, out=-0.5, **trim)
        for k in range(n + 1):
            s0, s1 = max(k * f.n / n - 0.97, -0.03), min(k * f.n / n + 0.97, f.n + 0.03)
            f.block(s0, s1, FOOT - 1, 0.95, 0.07, -0.95, "b", **PLINTH)
            f.block(s0, s1, 10.0, 10.3, 0.12, -0.5, "", **trim)
        f.block(0, f.n, first - 0.4, first, 0.32, -0.9, "b", **trim)
        for g in (S.face(f.p(0, -3.0), f.p(0)), S.face(f.p(f.n), f.p(f.n, -3.0))):
            g.plane(FOOT - 1, high + 0.3, **skin)
        # Last storey, set back behind pilasters with round heads
        g = f.sub(0.3, f.n - 0.3, -1.0)
        g.bays(high + 0.5, top - 0.2, [(s - 0.3, w) for s, w in at], 1, 1.3, 0.3, sill=0.3, win=pane | dict(seed=0.33 + 0.1 * i), **trim)
        g.block(0, g.n, top - 0.2, top + 0.1, 0.15, -0.35, **trim)
        for s in [0.5, *piers, f.n - 0.5]:
            f.block(s - 0.5, s + 0.5, high + 0.5, top - 0.5, 0.2, -1.1, "b", **trim)
            f.poly(arched(s, 1.0, top - 0.5, top + 0.15, 0.5), 0.2, -1.1, **trim)
        for q in (S.face(g.p(0, -2.0), g.p(0)), S.face(g.p(g.n), g.p(g.n, -2.0))):
            q.plane(high, top + 0.1, **trim)
    # Eight-sided turrets of dark glass on a stone foot, a metre behind the walls between them
    door = dict(bay=1.5, storey=6.5, w=1.46, h=6.4, mull=(0.73, 3.2), bar=0.08, frame=(50, 54, 58), glass=(26, 30, 34), use=OFFICE + ONE_ROOM, shop=True, level=0.02, seed=0.52, recess=0.04)
    pane2 = dict(bay=1.40625, storey=1.5, w=1.38, h=1.47, mull=(0, 0), frame=(60, 64, 68), glass=(24, 40, 54), level=0.02, seed=0.58, recess=0.04)
    for k, c in enumerate(((-12.95, -19.1), (12.95, -19.1), (12.95, 19.1), (-12.95, 19.1))):
        q = arc(c, 4.7 / np.cos(np.pi / 8), 22.5, 337.5, 7)
        for i, f in enumerate(S.faces(q)):
            if f.o @ np.sign(c) < -0.9:
                f.plane(top, 61.4, **trim)
                continue
            sheer(f, 12.2, 61.15, 1.3, st, glass=(16, 34, 52), mirror=0.6, seed=0.6 + 0.05 * k, cell=(i * 3, 0), mull=(0, 0), level=0.03)
            f.rails([12.2 - 0.6 + st * j for j in range(1, 13)], 1.15, 0.06, b=d, color=(34, 40, 48), mat=GLASS)
            f.block(0, f.n, 61.15, 61.45, 0.12, -0.3, **trim)
            two = [f.n / 2 - 0.98, f.n / 2 + 0.98]
            f.cut([box(s - 0.73, 0.1, s + 0.73, 6.6) for s in two], FOOT - 1, 7.7, depth=0.4, behind=dict(win=door, color=(50, 54, 58)), **trim)
            f.cut([box(s - 0.69, 8.7, s + 0.69, 10.15) for s in two], 7.7, 12.2, depth=0.3, behind=dict(win=pane2, color=(60, 64, 68)), **trim)
            f.cut([box(s - 0.7, 0.13, s + 0.7, 6.6) for s in two], FOOT - 1, 0.95, out=0.05, depth=0.45, **PLINTH)
            f.rails([7.3, 11.6], 0.36, 0.16, **trim)
        lid(b, arc(c, 2.6 / np.cos(np.pi / 8), 22.5, 337.5, 7), 59.1, color=(214, 210, 200))
        inner, outer = arc(c, 2.6 / np.cos(np.pi / 8), 22.5, 382.5, 8), arc(c, 4.45 / np.cos(np.pi / 8), 22.5, 382.5, 8)
        for (p0, p1), (r0, r1) in zip(zip(inner, inner[1:]), zip(outer, outer[1:])):  # the crown slopes in like a dish
            b.flat([up(r0, 61.45), up(p0, 59.1), up(p1, 59.1), up(r1, 61.45)], [(0, 1, 2, 3)], color=(214, 210, 200), mat=CONCRETE)
    # Dark blue awning round the corner at Second Street, as the lidar and the picture of 2025 have it
    wall = [(11.0, -23.95), (14.95, -23.95), (17.8, -21.1), (17.8, -21.1), (17.8, -17.6)]
    edge = [(11.0, -26.3), (15.6, -26.3), (19.7, -25.1), (20.7, -22.0), (20.7, -17.6)]
    cloth = {"color": (30, 40, 66), "mat": MATTE}
    for (p0, p1), (e0, e1) in zip(zip(wall, wall[1:]), zip(edge, edge[1:])):
        v = [up(e0, 3.0), up(e1, 3.0), up(p1, 4.25), up(p0, 4.25)] if p0 != p1 else [up(e0, 3.0), up(e1, 3.0), up(p1, 4.25)]
        b.flat(v, [tuple(range(len(v))), tuple(range(len(v)))[::-1]], **cloth)
        S.face(e0, e1).block(0, float(np.hypot(*np.subtract(e0, e1))), 2.65, 3.0, 0.02, -0.02, "t", b=b, **cloth)
    plan = [(-17.6, -14.5), (-8.3, -14.5), (-8.3, -23.5), (8.3, -23.5), (8.3, -14.5), (17.6, -14.5), (17.6, 14.5), (8.3, 14.5), (8.3, 23.5), (-8.3, 23.5), (-8.3, 14.5), (-17.6, 14.5)]
    lid(b, plan, top, color=(206, 202, 194))
    # Machine rooms, with the cooling towers standing in a yard at their south end
    yard = rect(-5.4, -16.2, 5.6, -8.2)
    house = Polygon([(-11.8, -13), (-6.5, -13), (-6.5, -17.2), (6.8, -17.2), (6.8, -6.5), (11.4, -6.5), (11.4, 6.8), (6.5, 6.8), (6.5, 17.3), (-6.5, 17.3), (-6.5, 12.8), (-11.8, 12.8)])
    upright(b, ccw(house), top, 64.1, **skin)
    lid(b, house.difference(Polygon(yard)), 64.1, color=(214, 211, 204))
    upright(b, yard, top + 0.1, 64.1, inward=True, color=(150, 146, 138))
    solid(b, rect(-3.9, -14.6, 3.8, -9.6), top, 63.6, color=(168, 176, 180), mat=METAL)
    for u in (-2.1, 1.9):
        b.lathe([(1.45, 0), (1.45, 0.45), (1.3, 0.45), (1.3, 0.1), (0, 0.1)], center=(u, 63.6, 12.1), sides=16, color=(110, 118, 122), mat=METAL)
    for v0, v1 in ((8.0, 12.8), (-13.0, -8.0)):
        solid(b, rect(-14.4, v0, -11.8, v1), top, 63.0, **skin)
    f = S.face((-11.8, 12.8), (-11.8, -13))
    for s in (9.2, 15.4):  # louvres to the river
        f.plane(60.4, 63.1, s - 2.3, s + 2.3, 0.05, color=(58, 62, 66), mat=CORRUGATED)
        f.rails([61.75], 0.3, 0.12, s - 2.3, s + 2.3, **skin)
    f = S.face((11.4, -6.5), (11.4, 6.8))
    f.plane(60.2, 63.0, 1.4, f.n - 1.4, 0.05, color=(58, 62, 66), mat=CORRUGATED)
    equipment(d, rect(-9, -5, 9, 5), 64.1, seed=31, density=0.7)
    equipment(d, rect(12.5, -6, 16.5, 6), 59.0, seed=32, density=1.4)
    arcade(S, rect(-21.4, -17.3, -U, 17.3), np.array([-1.0, 0.0]), trim)
    arcade(S, rect(-11.9, -27.7, 11.9, -V), np.array([0.0, -1.0]), trim)
    S.place([(-U, -14.5), (-17.65, -21), (-10.3, -V), (10.3, -V), (17.65, -21), (U, -14.5), (U, 14.5), (17.65, 21), (10.3, V), (-10.3, V), (-17.65, 21), (-U, 14.5)], 65)
    S.clear([(-22.4, -28), (12, -28), (12, 18), (-22.4, 18)])
    return S
