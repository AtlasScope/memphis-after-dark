"""The two towers beside Main Street, on one podium.

160 North Main, the county's administration building: a slab of precast concrete whose every window sits in its own deep
square. Rows and columns were counted on the leaning aerial photographs of 2018 to 2025 and on a street photograph.
170 North Main, built for the state and police headquarters since 2017: a square tower cut by blank belts into groups of
three and four floors, with two great piers standing clear of every side.
Both are drawn in one frame, whose zero lies between them.
"""
from kit import *

CAST = (204, 203, 198)
PALE = (198, 194, 184)
DARK = (34, 36, 38)
DECK = 0.5  # the podium lies this far above Main Street
COUNTY = rect(9.0, -36.5, 30.0, 31.0)
POLICE = rect(-38.0, -9.0, -5.5, 23.0)


def county(m, f):
    storey, rows, head = 3.66, 10, 42.2  # head: upper end of the ten window rows
    foot = head - storey * rows
    # Offices that keep the hours of a shop: nearly every floor was lit on a night photograph of March 2022.
    common = dict(storey=storey, h=2.22, lift=0.05, recess=0.1, bar=0.045, frame=(52, 54, 54), glass=(34, 46, 48), mirror=0.2, blinds=0.55, use=SHOP, level=0.018, cool=0.0)
    part = {k: m.glazing(bay=p, w=w, mull=(w / 2, 0), seed=s, **common) for k, p, w, s in (("long", 67.5 / 24, 2.02, 0.31), ("short", 3.0, 2.24, 0.33))}
    stone = dict(color=CAST, mat=CONCRETE)
    for i in range(4):
        a, c = side(COUNTY, i)
        long = i % 2
        n, deep = (24, 0.72) if long else (7, 0.42)
        t, o, length = axes(a, c)
        pitch = length / n
        P = lambda s, d=0.0: np.asarray(a, float) + t * s - o * d
        # Half a window at either corner, whole ones between: the pattern is moved by half a bay.
        wall(m, P(pitch / 2, deep), P(length - pitch / 2, deep), foot, head, part=part["long" if long else "short"], cols=n - 1, rows=rows, **stone)
        turn = 0.42 if long else 0.72  # the glass of the next side
        for s0, s1 in ((turn, pitch / 2), (length - pitch / 2, length - turn)):
            wall(m, P(s0, deep), P(s1, deep), foot, head, part=part["long" if long else "short"], cols=1, rows=rows, **stone)
        # Sills and heads stand forward between the fins and make the squares.
        for r in range(rows + 1):
            y = foot + storey * r
            lo, hi = (y - 0.62 if r else y - 0.3), (y + 0.56 if r < rows else y + 0.3)
            rails(m, P(0.0), P(length), [lo], hi - lo, -0.3 if long else -0.24, back=deep, ends=False, **stone)
        wall(m, P(turn, deep), P(length - turn, deep), head, 45.0, color=(30, 31, 33), mat=METAL)
        for y in np.arange(head + 0.9, 44.95, 0.34):
            rails(f, P(0), P(length), [y], 0.06, -deep + 0.12, back=deep, ends=False, color=(66, 68, 70), mat=METAL)
        wall(m, a, c, 45.0, 48.65, **stone)
        soffit(m, [tuple(P(0)), tuple(P(length)), tuple(P(length, deep)), tuple(P(0, deep))], 45.0, color=CAST)
        at = [pitch * (k + 0.5) for k in range(n)]
        ribs(m, a, c, at, DECK - 1.5, 45.0, 0.4, 0.0, back=deep, top=False, free=(DECK - 1.5, foot - 0.3), **stone)
        # Two thin ridges carry every fin on up the blank attic.
        ribs(m, a, c, [s + d for s in at for d in (-0.13, 0.13)], 45.0, 46.7, 0.13, 0.1, **stone)
        ribs(m, a, c, [0.22, length - 0.22], DECK - 1.5, 45.0, 0.44, -0.02, back=deep, top=False, free=(DECK - 1.5, 45.0), **stone)
        ribs(f, a, c, at, DECK, 45.0, 0.05, 0.012, color=(150, 148, 142), mat=CONCRETE, top=False)
    core = rect(11.6, -33.9, 27.4, 28.4)
    soffit(m, grow(COUNTY, -0.4), foot - 0.3, [core], color=(188, 186, 180))
    lobby = m.glazing(bay=2.8, storey=5.1, w=2.66, h=4.6, lift=-0.1, recess=0.08, mull=(1.4, 2.3), bar=0.045, frame=(70, 70, 70), glass=(26, 34, 36), blinds=0.1, use=OFFICE + ONE_ROOM, shop=True, level=0.007, cool=0.0, seed=0.35)
    walls(m, core, FOOT, DECK, color=CAST, mat=CONCRETE)
    walls(m, core, DECK, foot - 0.3, part=lobby, color=CAST, mat=CONCRETE, ao=0.7)
    pit = rect(9.76, -27.0, 19.1, -13.2)
    roof(m, COUNTY, 48.2, 0.45, 0.35, color=(226, 224, 217), wall_color=CAST, mat=CONCRETE, holes=[pit])
    r = ccw(pit)
    for p, q in zip(r, np.roll(r, -1, 0)):
        wall(m, q, p, 43.1, 48.2, color=(188, 184, 174), mat=CONCRETE, ao=0.7)
    lid(m, pit, 43.1, color=(150, 146, 136), ao=0.5)
    blk(m, 12.9, 19.0, -22.7, -16.5, 43.1, 47.8, color=(150, 160, 166), mat=METAL)
    for u in (14.5, 17.4):
        m.lathe([(1.3, 47.8), (1.3, 48.4), (1.08, 48.4), (1.08, 47.95), (0, 47.95)], center=(u, 0, 19.6), sides=16, color=(104, 112, 116), mat=METAL)
    for k in range(4):
        blk(f, 13.2 + 2.95 * k, 14.4 + 2.95 * k, 24.0, 26.7, 48.2, 49.45, color=(120, 104, 88), mat=PAINT)
    blk(f, 13.1, 15.9, 19.6, 22.3, 48.2, 49.3, color=(206, 206, 202), mat=PAINT)
    blk(f, 22.3, 26.4, 18.1, 19.5, 48.2, 49.5, color=(140, 152, 160), mat=METAL)
    blk(f, 26.6, 29.0, -27.0, -24.0, 48.2, 49.5, color=(140, 152, 160), mat=METAL)


def police(m, f):
    storey, belt = 3.39, 0.86
    top = 48.2  # middle of the highest window row
    groups, y = [], top
    for n in (3, 4, 4):
        groups.append((n, y))
        y -= storey * n + belt
    base = groups[-1][1] - storey * 3 - 1.14 - 1.9
    stone = dict(color=PALE, mat=CONCRETE)
    common = dict(storey=storey, h=2.28, lift=0.0, recess=0.12, bar=0.045, frame=(44, 46, 50), glass=(30, 36, 46), mirror=0.15, blinds=0.6, use=CIVIC, level=0.010)
    bay = 2.93
    two = m.glazing(bay=bay, w=2.46, mull=(1.23, 0), seed=0.43, **common)
    one = m.glazing(bay=bay / 2, w=1.2, seed=0.45, **common)
    last = m.glazing(bay=0.82, w=0.6, seed=0.49, **common)
    behind = 0.5 + 0.42  # glass lies this far behind the belts
    for i in range(4):
        a, c = side(POLICE, i)
        t, o, n = axes(a, c)
        P = lambda s, d=0.0: np.asarray(a, float) + t * s - o * d
        near = (n - 6 * bay - 2 * 1.05) / 2  # corner to the great pier
        for s0, s1, count in ((0.0, near, 1), (near + 1.05, n - near - 1.05, 5), (n - near, n, 1)):
            pad = (s1 - s0 - (count + 1) * bay) / 2
            q = s0 + pad
            first, final = s0 == 0.0, s1 == n  # at a corner the glass of two sides meets behind a square post
            for rows, mid in groups:
                hi, lo = mid + storey / 2, mid - storey * (rows - 0.5)
                wall(m, P(behind if first else q, behind), P(q + bay / 2, behind), lo, hi, part=last if first else one, cols=1, rows=rows, **stone)
                wall(m, P(q + bay / 2, behind), P(q + bay / 2 + bay * count, behind), lo, hi, part=two, cols=count, rows=rows, **stone)
                wall(m, P(q + bay / 2 + bay * count, behind), P(n - behind if final else q + bay * (count + 1), behind), lo, hi, part=last if final else one, cols=1, rows=rows, **stone)
                # Spandrels between the floors of a group; the row right under a belt runs through without fins.
                for r in range(1, rows):
                    y = mid - storey * (r - 0.5)
                    rails(m, P(0.62 if first else s0), P(n - 0.62 if final else s1), [y - 0.55], 1.1, -0.62, back=behind, ends=False, **stone)
                cut = 0 if rows == 3 else 1
                fins = [q + bay * (k + 0.5) for k in range(count + 1)]
                ribs(m, a, c, fins, mid - storey * (rows - 1) - 1.14, mid + 1.14 - storey * cut + (0.0 if cut else 1.2), 0.42, -0.5, back=behind, top=bool(cut), **stone)
            edges = ([] if first else [s0 + pad / 2]) + ([] if final else [s1 - pad / 2])
            ribs(m, a, c, edges, base, 51.0, pad + 0.02, -0.5, back=behind, top=False, **stone)
        # Belts, the shadow band below the cap and the cap.
        belts = [(groups[k][1] - storey * (groups[k][0] - 1) - 1.14, groups[k + 1][1] + 1.14) for k in range(2)] + [(groups[2][1] - storey * 3 - 1.14, base)]
        for hi, lo in belts:
            rails(m, a, c, [lo], hi - lo, 0.0, back=behind, **stone)
        rails(m, P(0.62), P(n - 0.62), [top + 1.14], 1.1, -0.62, back=behind, ends=False, **stone)
        wall(m, P(behind, behind), P(n - behind, behind), top + 2.2, 53.0, color=(26, 28, 34), mat=METAL)
        wall(m, a, c, 53.0, 57.95, **stone)
        for y in np.arange(top + 2.5, 52.9, 0.42):
            rails(f, P(0.6), P(n - 0.6), [y], 0.07, -0.78, back=behind, ends=False, color=(58, 62, 70), mat=METAL)
        ribs(m, a, c, [near + 0.525, n - near - 0.525], DECK - 1.6, 56.6, 1.05, 1.62, back=behind, free=(DECK - 1.6, base), **stone)
        ribs(f, a, c, [near + 0.525, n - near - 0.525], base, 56.6, 0.06, 1.635, back=0, color=(150, 146, 138), mat=CONCRETE, top=False)
    soffit(m, POLICE, 53.0, [grow(POLICE, -behind)], color=PALE)
    # The tall open base: a glazed hall set well back, corner columns.
    core = grow(POLICE, -3.4)
    soffit(m, POLICE, base, [core], color=(176, 172, 164))
    hall = m.glazing(bay=2.93, storey=base - DECK, w=2.8, h=base - DECK - 0.7, lift=-0.2, recess=0.1, mull=(1.4, 2.7), bar=0.05, frame=(60, 60, 60), glass=(24, 30, 38), blinds=0.05, use=OFFICE + ONE_ROOM, shop=True, level=0.005, cool=1.0, seed=0.47)
    walls(m, core, FOOT, DECK, **stone)
    walls(m, core, DECK, base, part=hall, ao=0.6, **stone)
    for u in (-38.0, -5.5):
        for v in (-9.0, 23.0):
            du, dv = (0.5 if u < -20 else -1.6), (0.5 if v < 0 else -1.6)
            blk(m, u + du, u + du + 1.1, v + dv, v + dv + 1.1, FOOT, base, skip="tb", **stone)
            du, dv = (0.5 if u < -20 else -0.94), (0.5 if v < 0 else -0.94)
            blk(m, u + du, u + du + 0.44, v + dv, v + dv + 0.44, base, 51.0, **stone)
    # A pit at the north edge holds the cooling tower with its one great fan.
    pit = rect(-28.0, 15.7, -15.3, 22.0)
    roof(m, POLICE, 56.25, 1.7, 0.4, color=(224, 222, 216), wall_color=PALE, mat=CONCRETE, holes=[pit])
    r = ccw(pit)
    for x, y in zip(r, np.roll(r, -1, 0)):
        wall(m, y, x, 51.7, 56.25, color=(176, 172, 160), mat=CONCRETE, ao=0.6)
    lid(m, pit, 51.7, color=(120, 118, 110), ao=0.4)
    blk(m, -24.3, -18.9, 15.7, 21.6, 51.7, 55.6, color=(182, 180, 172), mat=METAL)
    m.lathe([(1.75, 55.6), (1.75, 56.5), (1.5, 56.5), (1.45, 55.9), (0.3, 55.9), (0.3, 56.1), (0, 56.1)], center=(-21.6, 0, -18.6), sides=20, color=(150, 146, 134), mat=METAL)
    blk(m, -28.0, -16.0, 1.6, 12.8, 56.25, 58.25, color=(214, 212, 204), mat=CONCRETE)
    for u, v, w, d, h in ((-30.9, -3.0, 3.0, 2.0, 2.2), (-13.2, -3.0, 3.4, 2.0, 2.2), (-24.6, -1.0, 2.4, 2.0, 1.3), (-21.8, -5.2, 2.2, 1.8, 1.4), (-9.8, 1.6, 1.6, 3.0, 1.4)):
        blk(m, u - w / 2, u + w / 2, v - d / 2, v + d / 2, 56.25, 56.25 + h, color=(176, 178, 176), mat=METAL)
    mast(f, (-24.0, 7.0), 58.2, 66.5, 0.08)
    mast(f, (-21.0, 9.0), 58.2, 63.0, 0.05)


def podium(m, f):
    """The raised court the towers stand on, with its rows of square planters and roof lights."""
    paved, edge = (170, 166, 160), (150, 146, 138)
    plan = Polygon([(-44.0, -41.5), (3.0, -41.5), (3.0, -42.3), (35.5, -42.3), (35.5, 36.5), (3.6, 36.5), (3.6, 32.0), (-0.4, 32.0), (-0.4, 36.5), (-44.0, 36.5)])
    towers = shapely.union_all([Polygon(rect(11.6, -33.9, 27.4, 28.4)), Polygon(ccw(grow(POLICE, -3.4)))])
    lid(m, plan.difference(towers), DECK, color=paved, mat=CONCRETE)
    r = ccw(plan)
    for a, c in zip(r, np.roll(r, -1, 0)):
        wall(m, a, c, -5.4, DECK, color=edge, mat=CONCRETE)
    for u0, u1, v, step in ((-36.2, -7.8, 30.0, 2.75), (-36.4, -13.0, -27.5, 2.75), (-36.4, -13.0, -35.7, 2.75)):
        for k in range(int((u1 - u0) / step) + 1):
            u = u0 + step * k
            planted = k % 2 == 0
            m.prism(box(u - 0.95, v - 0.95, u + 0.95, v + 0.95).difference(box(u - 0.7, v - 0.7, u + 0.7, v + 0.7)), DECK, DECK + 0.55, color=(188, 184, 176), mat=CONCRETE)
            lid(m, rect(u - 0.7, v - 0.7, u + 0.7, v + 0.7), DECK + (0.45 if planted else 0.5), color=(84, 78, 60) if planted else (70, 82, 92), mat=PLANTING if planted else GLASS)
            if planted:
                bush(f, (u, v), DECK + 0.4, 0.62, 0.5, seed=k + int(v) % 7)
    # Stair up from the street between the planted beds, north side.
    stairs(m, (1.6, 37.6), (1.6, 32.0), -0.6, DECK, 3.6, color=(176, 172, 164), mat=CONCRETE)
    # Glazed heads of the garage stairs, each with a door to the court.
    pane = m.glazing(1.0, 2.6, 0.92, 2.48, recess=0.03, mull=(0, 2.05), bar=0.035, frame=(150, 152, 152), glass=(40, 48, 54), blinds=0.0, use=HOSPITAL, level=0.010, cool=1.0)
    for v in (33.2, -39.3):
        steel, ring = dict(color=(150, 152, 152), mat=PAINT), rect(-42.8, v - 1.6, -40.2, v + 1.6)
        walls(m, ring, DECK, DECK + 2.6, part=pane, **steel)
        blk(m, -43.0, -40.0, v - 1.8, v + 1.8, DECK + 2.6, DECK + 2.78, skip="", **steel)
        a, c = side(ring, 1)
        P = lambda s: np.asarray(a, float) + axes(a, c)[0] * s
        ribs(f, a, c, [1.05, 2.15], DECK, DECK + 2.12, 0.07, 0.05, **steel)
        rails(f, P(1.02), P(2.18), [DECK + 2.06], 0.07, 0.05, **steel)
        ribs(f, a, c, [2.0], DECK + 0.95, DECK + 1.25, 0.03, 0.09, foot=True, color=(60, 62, 62), mat=METAL)
    railing(f, [(35.3, -42.0, DECK), (35.3, 36.2, DECK)], h=1.0, kind="rails", post=2.4, color=(110, 110, 108), mat=METAL)
    railing(f, [(3.8, 36.3, DECK), (35.3, 36.3, DECK)], h=1.0, kind="rails", post=2.4, color=(110, 110, 108), mat=METAL)
    railing(f, [(-43.8, 36.3, DECK), (-0.6, 36.3, DECK)], h=1.0, kind="rails", post=2.4, color=(110, 110, 108), mat=METAL)
    # Steps to Second Street on the east side.
    stairs(m, (40.6, -8.0), (35.5, -8.0), -2.9, DECK, 5.0, color=(176, 172, 164), mat=CONCRETE)
    cheek = Polygon([(35.5, -5.0), (40.9, -5.0), (40.9, -2.6), (35.5, DECK + 0.3)])
    for v in (-10.7, -5.3):
        for a, c, s in (((0.0, v - 0.2), (1.0, v - 0.2), 1), ((0.0, v + 0.2), (-1.0, v + 0.2), -1)):
            shape = cheek if s > 0 else shapely.affinity.scale(cheek, -1, 1, origin=(0, 0))
            sheet(m, shape, *on_wall(a, c, 0.0, 0.0), (0, 1, 0), 0.0, -0.4 if s > 0 else None, color=edge, mat=CONCRETE)


def build(m, f):
    county(m, f)
    police(m, f)
    podium(m, f)
    return dict(places={"county": (COUNTY, 48.5), "state": (POLICE, 58.25)})
