"""Peabody Place, 2001: the cinema and shopping block between Second and B.B. King, offices since 2017.

Plan, roof steps, ring, lantern and the ridges of the glass roof are fitted to the 2017 lidar, the stepped edge of the glass
and the roof plant to the June 2025 aerial. The drum and the lantern follow a photograph from Handy Park; the windows
towards Second Street and Peabody Place are a guess, because they were cut after the lidar flight and no photograph shows them.
"""
from kit import *
from offices import BRIDGE, INK, footbridge, sheer, shopfront, vault

PALE = (206, 201, 190)
STONE_ = (134, 130, 124)
ROOF = (222, 221, 218)
C, R = np.array([34.0, -45.0]), 18.3  # middle and radius of the drum
LANTERN = np.array([46.6, -17.2])
LOW, TERRACE = -3.4, 2.8  # foot of the walls; the raised plaza at the corner
NOTCH = [(43.97, -29.65), (39.4, -27.2), (39.9, -20.2)]  # glass walls of the entrance between drum and lantern
pale = {"color": PALE, "mat": CONCRETE}
stone = {"color": STONE_, "mat": STONE}
PANE = dict(mull=(1.5, 1.4), bar=0.045, frame=(150, 154, 156), glass=(34, 46, 58), mirror=0.35, blinds=0.15, level=0.018, use=OFFICE)
CORNICE = [(0, 0), (0.3, 0.2), (0.45, 0.45), (0.45, 0.7), (0, 0.8)]


def front(f, top, bay=9.2, levels=(), seed=0.3, shops=False, rails=(6.2, 11.9), piers=True, crown=True, belt=6.2):
    """A street wall: dark stone foot, pale panels between broad piers. levels: floor lines with a pair of windows per bay.
    The streets fall four metres round this block, so every shop window starts at the measured pavement in front of it."""
    n = max(1, round(f.n / bay))
    w = f.n / n
    foot = f.site.ground([f.p((k + 0.5) * w, 1.5) for k in range(n)])
    if shops:
        sill = [np.ceil((g + 0.35) * 8) / 8 for g in foot]
        f.cut([box(k * w + 1.1, sill[k], (k + 1) * w - 1.1, belt - 0.7) for k in range(n)], LOW, belt, depth=0.5, **stone)
        for k in range(n):
            shopfront(f, k * w + 1.0, (k + 1) * w - 1.0, sill[k] - 0.05, belt - 0.65, 2.4, out=-0.48, seed=seed + 0.02 * k, level=0.012, use=OFFICE + ONE_ROOM)
    else:
        f.plane(LOW, belt, **stone)
    f.moulding([(0, 0), (0.22, 0.08), (0.22, 0.4), (0, 0.5)], belt, **pale)
    holes = [box((k + 0.5) * w + e - 1.45, y, (k + 0.5) * w + e + 1.45, y + 2.4) for k in range(n) for e in (-1.75, 1.75) for y in levels]
    if holes:
        f.cut(holes, belt, top, depth=0.32, behind=dict(win=PANE | dict(bay=2.90625, storey=2.40625, w=2.84, h=2.36, recess=0.04, seed=seed), color=(150, 154, 156)), **pale)
    else:
        f.plane(belt, top, **pale)
    if piers:
        f.ribs([k * w for k in range(n + 1)], LOW, top - 0.8, 1.1, 0.28, **pale)
    f.rails([y for y in rails if belt + 0.6 < y < top - 1.5], 0.22, 0.1, b=f.d, **pale)
    if crown:
        f.moulding(CORNICE, top - 0.8, **pale)


def ledge(b, ring, y, wall=0.9):
    """Flat roof behind its parapet."""
    lid(b, grow(ring, -0.25), y, color=ROOF)
    upright(b, grow(ring, -0.3), y, y + wall, inward=True, color=(190, 186, 178), mat=CONCRETE)


def walls(S):
    b = S.b
    # Second Street: a lower wall with piers, the roof behind a ledge; the corner pavilion is lower
    f = S.face((-54.4, 27), (-54.4, -50))
    front(f, 17.9, levels=(8.2, 12.8), seed=0.2, shops=True)
    n = round(f.n / 9.2)
    f.ribs([k * f.n / n for k in range(1, n)], 17.0, 22.4, 1.5, 0.0, -1.35, **pale)
    lid(b, rect(-54.2, -50, -53.1, 27), 17.6, color=ROOF)
    S.face((-53.1, 27), (-53.1, -50)).plane(17.6, 25.5, **pale)
    front(S.face((-54.4, -50), (-54.4, -66.4)), 19.4, bay=8.2, levels=(8.2, 13.2), seed=0.25, shops=True)
    front(S.face((-54.4, -66.4), (-37, -66.4)), 19.4, bay=8.7, levels=(8.2, 13.2), seed=0.27, shops=True)
    S.face((-37, -66.4), (-37, -64.9)).plane(LOW, 19.4, **pale)
    S.face((-50.4, -50), (-50.4, -62)).plane(18.6, 25.4, **pale)
    S.face((-50.4, -62), (-37, -62)).plane(18.6, 25.4, **pale)
    S.face((-37, -62), (-37, -64.9)).plane(18.6, 25.4, **pale)
    ledge(b, [(-54.4, -66.4), (-37, -66.4), (-37, -62), (-50.4, -62), (-50.4, -50), (-54.4, -50)], 18.8, 0.6)
    # Peabody Place: the long wall with a sloping glass roof along the third floor, the bay where the footbridge from the
    # hotel ends, then the lower part beside the drum
    f = S.face((-37, -64.9), (19, -64.9))
    front(f, 25.4, levels=(8.2, 13.2), seed=0.33, shops=True)
    g = f.sub(2, 46.8)
    b.flat([g.at(0, 17.1, 1.6), g.at(g.n, 17.1, 1.6), g.at(g.n, 18.1, 0), g.at(0, 18.1, 0)], [(0, 1, 2, 3)], color=(58, 84, 104), mat=GLASS)
    b.flat([g.at(0, 17.0, 0), g.at(g.n, 17.0, 0), g.at(g.n, 17.0, 1.6), g.at(0, 17.0, 1.6)], [(0, 1, 2, 3)], color=PALE, ao=0.6)
    for k in range(16):
        S.d.beam(g.at(g.n * k / 15, 17.12, 1.6), g.at(g.n * k / 15, 18.14, 0), 0.1, 0.1, color=(214, 212, 206), mat=PAINT)
    front(S.face((9.8, -66.5), (19, -66.5)), 21.0, bay=9.2, levels=(16.2,), seed=0.35, shops=True)
    S.face((9.8, -64.9), (9.8, -66.5)).plane(LOW, 21.0, **pale)
    S.face((19, -66.5), (19, -64.9)).plane(18, 21.0, **pale)
    lid(b, rect(9.8, -66.5, 19, -64.9), 20.6, color=ROOF)
    front(S.face((19, -66.2), (38, -66.2)), 19.4, bay=9.5, levels=(8.2, 13.2), seed=0.36, shops=True)
    ledge(b, [(19, -66.2), (38, -66.2), (38, -61.5), (19, -61.5)], 18.8, 0.6)
    # Towards the Peabody
    front(S.face((-1.5, 67.4), (-24, 67.4)), 25.5, bay=11, rails=(12.5, 18.5), seed=0.4)
    front(S.face((44.1, 67.4), (-1.5, 67.4)), 17.6, bay=11.4, rails=(12.5,), seed=0.42)
    # B.B. King Boulevard: almost blank, with a row of small windows high on the wall that stands back
    f = S.face((44.1, 24.4), (44.1, 67.4))
    f.plane(LOW, 4.6, **stone)
    f.moulding([(0, 0), (0.22, 0.08), (0.22, 0.4), (0, 0.5)], 4.6, **pale)
    f.cut([box(s - 1.2, 11.2, s + 1.2, 13.0) for s in (1.8, 20.2, 23.0)], 4.6, 17.6, depth=0.3, behind=dict(win=PANE | dict(bay=2.40625, storey=1.8125, w=2.36, h=1.76, mull=(1.2, 0), seed=0.52), color=(150, 154, 156)), **pale)
    f.rails([8.4, 14.6], 0.22, 0.1, b=S.d, **pale)
    f.moulding(CORNICE, 16.8, **pale)
    ledge(b, [(42.2, 24.4), (44.1, 24.4), (44.1, 50.4), (42.2, 50.4)], 16.9, 0.5)
    ledge(b, [(-1.5, 50.4), (44.1, 50.4), (44.1, 67.4), (-1.5, 67.4)], 16.7, 0.7)
    small = dict(win=PANE | dict(bay=1.0, storey=1.09375, w=0.94, h=1.0, mull=(0, 0), seed=0.56), color=(150, 154, 156))
    f = S.face((42.2, 24.4), (42.2, 50.4))
    f.cut([box(s - 0.5, y, s + 0.5, y + 1.1) for s in np.arange(1.6, f.n - 1, 1.75) for y in (19.4, 21.8)], 16.9, 25.2, depth=0.2, behind=small, **pale)
    S.face((42.2, 50.4), (-1.5, 50.4)).plane(16.7, 25.2, **pale)
    S.face((-1.5, 50.4), (-1.5, 67.4)).plane(16.7, 25.2, **pale)
    # The front that slants out to the lantern falls in three steps behind its own parapet
    x = lambda v: 51.1 - 0.217 * v
    edge = S.face((x(-12), -12), (x(24.4), 24.4))
    s = lambda v: (v + 12) * edge.n / 36.4
    steps = [(-12, -1.2, 22.0), (-1.2, 8.4, 18.9), (8.4, 24.4, 13.4)]
    for v0, v1, y in steps:
        f = edge.sub(s(v0), s(v1))
        f.plane(LOW, 5.0, **stone)
        slots = [box(m - 1.1, h, m + 1.1, h + 1.2) for m in ((3.2, 7.4) if y > 20 else (3.0, 6.8) if y > 14 else ()) for h in np.arange(6.6, y - 3.6, 2.4)]
        if y < 14:
            slots = [box(m - 1.3, h, m + 1.3, h + 1.5) for m in (2.6, 6.6, 10.6, 14.0) for h in (6.4, 9.6)]
        f.cut(slots, 5.0, y + 0.8, depth=0.3, behind=dict(win=PANE | dict(bay=2.1875, storey=1.1875, w=2.14, h=1.14, mull=(1.1, 0), seed=0.6), color=(150, 154, 156)), **pale)
        f.moulding([(0, 0), (0.25, 0.1), (0.25, 0.4), (0, 0.5)], 5.0, **pale)
        f.moulding(CORNICE, y + 0.05, **pale)
        q = [(46.2, v0), (x(v0), v0), (x(v1), v1), (46.2, v1)]
        lid(b, q, y, color=ROOF)
        S.face(edge.p(s(v0), -0.3), edge.p(s(v1), -0.3))
        if y > 14:
            S.face((x(v1), v1), (46.2, v1)).plane(12, y + 0.8, **pale)
    S.face((x(24.4), 24.4), (42.2, 24.4)).plane(LOW, 14.2, **pale)
    f = S.face((46.2, -12), (46.2, 24.4))
    f.cut([box(m - 1.2, h, m + 1.2, h + 1.6) for m in np.arange(21.0, 36, 3.4) for h in (15.2, 18.6)], 13.0, 25.2, depth=0.25, behind=dict(win=PANE | dict(bay=2.40625, storey=1.59375, w=2.36, h=1.54, mull=(1.2, 0), seed=0.63), color=(150, 154, 156)), **pale)
    S.face((46.2, 24.4), (42.2, 24.4)).plane(13.0, 25.2, **pale)


def roofs(S):
    b, d = S.b, S.d
    WELL = Polygon(arc(C, 15.3, 0, 354, 59)).intersection(box(45.4, -70, 60, -20))  # light well behind the glass crown
    main = Polygon([(-53.1, -50), (-50.4, -50), (-50.4, -62), (-37, -62), (-37, -64.9), (19, -64.9), (19, -61.5), (34, -61.5), *NOTCH, (46.2, -20), (46.2, 24.4), (42.2, 24.4),
                    (42.2, 50.4), (-1.5, 50.4), (-1.5, 67.4), (-24, 67.4), (-24, 38), (-45, 38), (-45, 27), (-53.1, 27)]).union(Polygon(arc(C, R - 1.4, 0, 352, 44))).difference(WELL)
    # The glass over the old mall: ridges of 7.35 m at 45 degrees, the far edge stepped bay by bay
    hall = Polygon([(-25, -23.5), (-25, 24.6), (-22.9, 26.2), (-20.6, 24.0), (-17.6, 26.4), (-15.8, 24.0), (-12.8, 20.4), (-14.2, 18.8), (-11.4, 16.6), (-12.8, 14.6), (-8.2, 10.0), (-9.4, 7.8),
                    (-4.6, 2.8), (-5.7, 1.4), (0.2, -4.2), (0.9, -3.2), (5.4, -7.6), (7.6, -6.4), (12.2, -11.4), (14.4, -10.0), (16.2, -11.8), (18.2, -10.2), (21.2, -13.0), (23.6, -10.7),
                    (25.6, -12.8), (28.0, -10.4), (31.8, -14.0), (34.4, -17.0), (31.0, -19.4), (33.0, -21.6), (31.6, -23.5)])
    lid(b, main.difference(hall), 24.42, color=ROOF)
    for ring in (np.asarray(main.exterior.coords)[:-1],):
        upright(b, grow(ring, -0.3), 24.42, 25.3, inward=True, color=(196, 192, 184), mat=CONCRETE)
    upright(b, ccw(WELL), 13.1, 24.42, inward=True, color=(170, 168, 160), mat=CONCRETE)
    lid(b, WELL, 13.1, color=(120, 118, 114))
    upright(b, ccw(hall), 24.4, 25.7, color=(206, 208, 208), mat=PAINT)
    lid(b, hall, 24.0, color=(46, 50, 54))
    t, n = np.array([1, 1]) / 2 ** 0.5, np.array([-1, 1]) / 2 ** 0.5
    pitch, ridge, low, high = 7.35, 0.98, 25.68, 26.82
    along = np.asarray(hall.exterior.coords) @ n
    height = lambda p: high - (high - low) * abs(((p @ n - ridge) / pitch + 0.5) % 1 - 0.5) * 2
    first = ridge + pitch / 2 * np.floor((along.min() - ridge) / (pitch / 2))
    for i, k in enumerate(np.arange(first, along.max(), pitch / 2)):
        strip = Polygon([n * k - t * 90, n * k + t * 90, n * (k + pitch / 2) + t * 90, n * (k + pitch / 2) - t * 90]).intersection(hall)
        for g in getattr(strip, "geoms", [strip]):
            if g.is_empty or g.geom_type != "Polygon" or g.area < 0.4:
                continue
            r = ccw(g.simplify(0.05))
            mid = np.mean(r, 0) @ n
            up_ = height(n * (k + 1e-3)) < height(n * (k + pitch / 2 - 1e-3))
            y = lambda p: low + (high - low) * ((p @ n - k) if up_ else (k + pitch / 2 - p @ n)) / (pitch / 2)
            b.flat([up(p, y(p)) for p in r], [tuple(range(len(r)))], color=(66, 76, 82), mat=GLASS, light=0.0012, prog=WITH_POWER)
            # White ribs: rafters every 1.25 m, and one along each ridge and valley
            inside = g.buffer(-0.02)
            for a in np.arange(np.floor((r @ t).min() / 1.25) * 1.25, (r @ t).max(), 1.25):
                q = shapely.LineString([t * a + n * (k - 1), t * a + n * (k + pitch / 2 + 1)]).intersection(inside)
                for e in getattr(q, "geoms", [q]):
                    if e.length > 0.4:
                        p0, p1 = np.asarray(e.coords)[0], np.asarray(e.coords)[-1]
                        d.beam(up(p0, y(p0) + 0.05), up(p1, y(p1) + 0.05), 0.09, 0.08, color=(196, 206, 212), mat=PAINT)
            q = shapely.LineString([n * (k + 0.03) - t * 90, n * (k + 0.03) + t * 90]).intersection(g)
            for e in getattr(q, "geoms", [q]):
                if e.length > 0.4:
                    p0, p1 = np.asarray(e.coords)[0], np.asarray(e.coords)[-1]
                    b.beam(up(p0, y(p0) + 0.06), up(p1, y(p1) + 0.06), 0.22, 0.14, color=(206, 214, 218), mat=PAINT)
    # The high box of the old cinemas, a yard for plant beside it, and two houses on the roof
    f = S.faces((-55.6, 38, -24, 67.4))
    for g in f[2:]:
        front(g, 31.6, bay=10.4, rails=(12.5, 18.5, 24.4), seed=0.45, crown=True)
    f[0].plane(24.4, 31.6, **pale)
    ledge(b, rect(-55.6, 38, -24, 67.4), 30.9, 0.7)
    for g in S.faces((-55.6, 27, -45, 38)):
        g.plane(LOW if g.o[0] < -0.5 or g.o[1] < -0.5 else 24.4, 31.5, **pale)
    top = Polygon(rect(-55.6, 27, -45, 38)).difference(box(-53.6, 28.4, -47, 32.6))
    lid(b, top, 31.4, color=ROOF)
    upright(b, rect(-53.6, 28.4, -47, 32.6), 25.4, 31.4, inward=True, color=(176, 172, 164), mat=CONCRETE)
    lid(b, rect(-53.6, 28.4, -47, 32.6), 25.4, color=(120, 118, 114))
    solid(b, rect(-24, 40.6, -19.6, 61), 24.4, 31.9, **pale, top_kw={"color": ROOF, "mat": MATTE})
    solid(b, rect(-0.5, 22.8, 11.2, 32.7), 24.4, 28.7, **pale, top_kw={"color": ROOF, "mat": MATTE})
    solid(b, rect(-22.3, 28.3, -3.6, 36.0), 24.4, 30.0, color=(150, 160, 166), mat=PAINT)  # cooling towers
    for u in np.linspace(-20.0, -6.0, 4):
        for v in (30.4, 34.0):
            d.lathe([(1.55, 0), (1.55, 0.55), (1.35, 0.55), (1.3, 0.12), (0.0, 0.1)], center=(u, 30.0, -v), sides=14, color=(120, 132, 140), mat=PAINT)
    keep = [rect(-26, -25, 35, 27)]
    equipment(d, rect(-48, -58, 12, -28), 24.42, seed=41, density=0.7, keep=keep)
    equipment(d, rect(-50, -20, -28, 24), 24.42, seed=42, density=0.45, keep=keep)
    equipment(d, rect(14, 0, 40, 48), 24.42, seed=43, density=0.7, keep=keep)
    equipment(d, rect(2, 53, 40, 65), 16.7, seed=45, density=0.8, big=False)
    equipment(d, rect(-52, 42, -28, 64), 30.9, seed=44, density=0.6)


def drum(S):
    """Dark stone foot, a loggia, a ribbon of windows, pairs of windows, a crown of blue glass and a ring that floats on
    pilasters, with the sky showing between the two."""
    b, d = S.b, S.d
    lo, hi, n = -111.0, 57.0, 12  # degrees, and how many flat panels; every bay between two pilasters has two
    turn = lambda r, k=n: arc(C, r, lo, hi, k)
    smooth = lambda r: turn(r, 36)
    out, wall = turn(R + 2.2), turn(R)
    # Loggia: stone below, an open storey between columns, a pale parapet above
    for i, (p, q) in enumerate(zip(out, out[1:])):
        f = S.face(p, q)
        if i in (0, 7, 11):
            f.plane(LOW, 2.7, **stone)
        else:
            f.cut([box(1.1, -1.4, f.n - 1.1, 1.9)], LOW, 2.7, depth=0.4, behind=dict(win=dict(bay=2.96875, storey=3.3125, w=2.9, h=3.2, mull=(1.45, 2.4), frame=INK, glass=(26, 30, 34), use=OFFICE + ONE_ROOM, shop=True, level=0.01, seed=0.3), color=INK), **stone)
        for s in np.arange(0.4, f.n, 0.42):
            f.block(s - 0.07, s + 0.07, 2.95, 3.65, -0.04, -0.18, "tb", b=d, **pale)
        if i % 2:
            f.block(-0.3, 0.3, 2.7, 7.2, 0.02, -0.6, "tb", **pale)
        else:
            f.block(-0.85, 0.85, LOW, 9.25, 0.3, -0.8, "b", **pale)
    f = S.face(out[-1], out[-1] + (out[-1] - out[-2]))
    f.block(-0.85, 0.85, LOW, 9.25, 0.3, -0.8, "b", **pale)
    ring = smooth(R + 2.2)
    for y0, y1, o, back in ((2.7, 2.95, 0.12, -0.3), (3.65, 3.82, 0.04, -0.26), (7.1, 9.0, 0.1, -0.35), (8.95, 9.2, 0.2, -0.4)):
        for p, q in zip(ring, ring[1:]):
            S.face(p, q).block(0, np.linalg.norm(q - p), y0, y1, o, back, "lr", **pale)
    deck = Polygon([*ring, *smooth(R)[::-1]])
    lid(b, deck, 2.75, color=(150, 146, 138))
    lid(b, deck, 8.0, color=PALE)
    lid(b, deck, 7.1, down=True, color=PALE)
    S.face(wall[0], out[0]).plane(LOW, 9.2, **pale)
    # The wall behind and above
    ribbon = PANE | dict(bay=4.0, storey=2.625, w=3.98, h=2.55, mull=(0.8, 0), seed=0.73, blinds=0.45)
    pane = dict(win=PANE | dict(bay=2.9375, storey=2.59375, w=2.9, h=2.54, mull=(0.96, 1.3), seed=0.77), color=(150, 154, 156))
    for i, (p, r) in enumerate(zip(wall, wall[1:])):
        f = S.face(p, r)
        f.plane(2.7, 7.1, win=PANE | dict(bay=4.75, storey=4.375, w=4.5, h=4.0, mull=(1.12, 1.5), seed=0.71, level=0.03), cols=1, rows=1, cell=(i, 0), color=(120, 124, 126))
        f.plane(8.0, 9.3, **pale)
        f.plane(9.3, 11.9, out=-0.22, win=ribbon, cols=1, rows=1, cell=(i, 2), color=(150, 154, 156))
        side = 1.35 if i % 2 == 0 else 0.5  # the window stands closer to its twin than to the pilaster
        f.cut([box(side, 14.5, side + 2.9, 17.1)], 12.5, 20.0, depth=0.34, behind=pane, **pale)
        if i % 2:
            f.block(-0.3, 0.3, 18.2, 18.95, 0.02, 0.0, "tb", b=d, color=(60, 66, 72))
    line = smooth(R)
    for p, q in zip(line, line[1:]):
        f = S.face(p, q)
        for y0, y1, o, back, m in ((11.9, 12.55, 0.12, -0.25, b), (13.5, 14.2, 0.16, 0.0, b), (17.9, 18.05, 0.06, 0.0, d)):
            f.block(0, f.n, y0, y1, o, back, "lr", b=m, **pale)
        f.moulding([(0, 0), (0.3, 0.15), (0.5, 0.4), (0.5, 0.65), (0, 0.72)], 19.95, ends=False, **pale)
    crown = dict(bay=1.4375, storey=5.65625, w=1.41, h=5.6, mull=(0, 0), bar=0.03, frame=(120, 150, 170), glass=(50, 66, 78), mirror=0.75, blinds=0.0, recess=0.02, level=0.006, seed=0.8, use=OFFICE)
    glass = smooth(R - 1.2)
    for i, (p, q) in enumerate(zip(glass, glass[1:])):
        g = S.face(p, q)
        g.plane(20.6, 26.25, win=crown, cols=1, rows=1, cell=(i, 9), color=(120, 150, 170))
        g.block(0, g.n, 26.2, 26.35, 0.05, -0.15, "lr", b=d, color=(190, 196, 198), mat=PAINT)
    lid(b, Polygon([*smooth(R + 0.4), *glass[::-1]]), 20.62, color=PALE)
    for i in range(0, n + 1, 2):  # pilasters
        k = np.radians(lo + (hi - lo) * i / n)
        o = np.array([np.cos(k), np.sin(k)])
        t = np.array([-o[1], o[0]])
        f, g = S.face(C + o * R - t, C + o * R + t), S.face(C + o * (R - 1.2) - t, C + o * (R - 1.2) + t)
        f.block(0.1, 1.9, 8.0, 20.0, 0.42, -0.1, "tb", **pale)
        g.block(0.25, 1.75, 20.6, 27.3, 0.8, -0.25, "tb", **pale)
    S.face(wall[-1], glass[-1]).plane(8, 26.25, **pale)
    S.face(glass[0], wall[0]).plane(8, 26.25, **pale)
    upright(b, smooth(R - 1.35), 24.42, 26.25, inward=True, closed=False, color=(150, 160, 166), mat=PAINT)
    # The ring goes all the way round; behind the glass it stands on posts on the roof
    outer, inner = arc(C, 17.75, 0, 354.375, 63), arc(C, 15.5, 0, 354.375, 63)
    g = Polygon(outer).difference(Polygon(inner))
    upright(b, outer, 27.2, 27.9, **pale)
    upright(b, inner, 27.2, 27.9, inward=True, **pale)
    lid(b, g, 27.9, color=ROOF)
    lid(b, g, 27.2, down=True, color=PALE)
    for p in arc(C, 16.6, 76, 240, 11):
        b.box(up(p, 25.8), (0.55, 2.8, 0.55), skip=("-y", "+y"), yaw=np.arctan2(p[1] - C[1], p[0] - C[0]), **pale)


def corner(S):
    """The way in between drum and lantern: a raised plaza over the crossing, dark glass behind it, and the broad stair that
    runs down round the drum between solid parapets."""
    b, d = S.b, S.d
    paving = (146, 138, 128)
    disc = Polygon(arc(C, R + 2.15, 0, 354, 59))
    tower = Polygon(arc(LANTERN, 6.9, 22.5, 337.5, 7))
    for a, q in zip(NOTCH, NOTCH[1:]):
        f = S.face(a, q)
        sheer(f, TERRACE, 7.4, 1.5, 4.6, glass=(26, 32, 38), mirror=0.2, seed=0.88, level=0.04, frame=(96, 100, 104), use=SHOP)
        f.plane(7.4, 8.0, **pale)
        sheer(f, 8.0, 19.8, 1.5, 3.0, glass=(24, 30, 36), mirror=0.3, seed=0.9, level=0.02, frame=(96, 100, 104))
        f.plane(19.8, 25.3, **pale)
    line = [arc(C, R + 2.2, 57, 58, 1)[0], (46.8, -24.4)]
    f = S.face(*line)
    f.block(0, f.n, 7.1, 9.2, 0.1, -0.35, **pale)
    notch = Polygon([*NOTCH, (46.6, -20.0), line[1], line[0]]).buffer(0).difference(disc).difference(tower)
    lid(b, notch, 8.0, color=PALE)
    lid(b, notch, 7.1, down=True, color=PALE, light=0.02, prog=WITH_LAMPS)
    edge = [(54.1, -21.8), (57.6, -35.4)]
    plaza = Polygon([*NOTCH, (46.6, -20.0), edge[0], edge[1], arc(C, R + 2.2, 23, 24, 1)[0], (50, -36), arc(C, R + 2.2, 57, 58, 1)[0]]).buffer(0).difference(disc).difference(tower)
    lid(b, plaza, TERRACE, color=paving, mat=STONE)
    f = S.face(edge[1], edge[0])
    f.block(0, f.n, LOW, TERRACE + 0.95, 0.0, -0.4, "b", **stone)
    f.rails([TERRACE + 0.9], 0.16, 0.08, back=-0.48, skip="", **pale)
    S.face(edge[0], (52.0, -21.4)).plane(LOW, TERRACE + 0.95, **stone)
    # Stair: 28 steps between 22 and -6 degrees on circles round the drum
    a1, a0, k = 22.0, -7.0, 28
    rise = (TERRACE + 1.72) / k
    for i in range(k):
        q0, q1 = a1 - (a1 - a0) * i / k, a1 - (a1 - a0) * (i + 1) / k
        y = TERRACE - rise * (i + 1)
        p = [arc(C, r, q0, q1, 1) for r in (R + 2.2, 25.5)]
        lid(b, [p[0][0], p[0][1], p[1][1], p[1][0]], y, color=paving, mat=STONE)
        r = S.face(p[0][0], p[1][0])
        r.plane(y, y + rise, color=(120, 114, 106), mat=STONE)
    for r in (22.4, 25.5):
        w = arc(C, r, a0, a1, 10)
        top = lambda q: TERRACE + 0.95 - (TERRACE + 1.72) * (a1 - q) / (a1 - a0)
        at = np.linspace(a0, a1, 11)
        for (p, q), (g, h) in zip(zip(w, w[1:]), zip(at, at[1:])):
            for o, flip in ((0.2, False), (-0.2, True)):
                e = [C + (x - C) * (1 + o / r) for x in (p, q)]
                v = [up(e[0], LOW), up(e[1], LOW), up(e[1], top(h)), up(e[0], top(g))]
                b.flat(v[::-1] if flip else v, [(0, 1, 2, 3)], **pale)
            b.beam(up(p, top(g) + 0.04), up(q, top(h) + 0.04), 0.5, 0.12, **pale)
        e = S.face(C + (w[0] - C) * (1 - 0.2 / r), C + (w[0] - C) * (1 + 0.2 / r))
        e.plane(LOW, top(a0), **pale)


def lantern(S):
    """An eight-sided entrance bay that carries two open storeys of columns, the tallest thing on the block."""
    b, d = S.b, S.d
    ring = lambda r: arc(LANTERN, r, 22.5, 337.5, 7)
    big = dict(win=PANE | dict(bay=3.59375, storey=2.90625, w=3.56, h=2.86, mull=(0.9, 1.45), seed=0.83, mirror=0.5), color=(150, 154, 156))
    for f in S.faces(ring(7.0)):
        f.plane(LOW, 6.1, **stone)
        f.moulding([(0, 0), (0.2, 0.08), (0.2, 0.4), (0, 0.5)], 6.0, **pale)
        m = f.n / 2
        f.cut([box(m - 1.8, 15.2, m + 1.8, 18.1)], 14.4, 21.9, depth=0.4, behind=big, **pale)
        f.cut([box(m + e - 0.6, y, m + e + 0.6, y + h) for e in (-1.05, 1.05) for y, h in ((6.9, 2.4), (10.3, 3.1))], 6.1, 14.4, depth=0.4, behind=dict(win=PANE | dict(bay=1.1875, storey=3.1875, w=1.15, h=3.1, mull=(0, 1.6), seed=0.85, mirror=0.4), color=(150, 154, 156)), **pale)
        f.block(-0.62, 0.62, LOW, 20.9, 0.3, -0.3, "tb", **pale)
        f.rails([14.3], 0.25, 0.12, b=d, **pale)
        f.moulding([(0, 0), (0.3, 0.15), (0.65, 0.5), (0.65, 0.85), (0, 0.95)], 20.95, **pale)
    lid(b, ring(6.8), 21.0, color=PALE)
    upright(b, ring(6.6), 21.0, 21.9, inward=True, **pale)
    lid(b, Polygon(ring(7.0)).difference(Polygon(ring(6.6))), 21.9, color=PALE)
    for y0, y1, r, w, lip in ((21.0, 35.0, 5.3, 1.6, 0.9), (36.1, 41.0, 4.3, 1.15, 0.85)):
        for k, p in enumerate(ring(r)):
            yaw = -np.radians(22.5 + 45 * k)
            b.box(up(p, (y0 + y1) / 2), (w * 0.8, y1 - y0, w), yaw=yaw, skip=("-y", "+y"), **pale)
            b.box(up(p, y0 + 0.5), (w * 0.8 + 0.2, 1.0, w + 0.2), yaw=yaw, skip=("-y",), **pale)
        for rr, h0, h1 in ((r + lip * 0.6, y1, y1 + 0.55), (r + lip, y1 + 0.55, y1 + 1.1)):
            g = Polygon(ring(rr)).difference(Polygon(ring(r - 1.0)))
            upright(b, ring(rr), h0, h1, **pale)
            upright(b, ring(r - 1.0), h0, h1, inward=True, **pale)
            lid(b, g, h1, color=PALE)
            lid(b, g, h0, down=True, color=PALE)
    cage = lambda y: arc(LANTERN, 1.7, 45, 315, 3) if y else None
    for p in cage(1):  # the steel stair that shows inside
        d.beam(up(p, 21.0), up(p, 35.4), 0.18, 0.18, up=(1, 0, 0), color=(126, 104, 86), mat=PAINT)
    for i, y in enumerate(np.arange(22.6, 35.2, 2.1)):
        q = cage(1)
        for p, r in zip(q, np.roll(q, -1, 0)):
            d.beam(up(p, y), up(r, y), 0.13, 0.13, color=(126, 104, 86), mat=PAINT)
        d.beam(up(q[i % 4], y), up(q[(i + 1) % 4], y + 2.1), 0.12, 0.12, color=(126, 104, 86), mat=PAINT)
    # Lamps at the feet of the columns wash them from inside; that the lantern is lit at all is likely, not confirmed
    for p in ring(3.4):
        d.box(up(p, 21.1), (0.35, 0.12, 0.35), color=(255, 226, 186), mat=LAMP, light=1.2, prog=WITH_LAMPS)


def bridges(S):
    """Two glazed bridges over B.B. King to the car park, their plans, sills, eaves and roofs measured in the lidar. The wide
    one runs on over the yard behind the kerb and then turns south; the narrow one has a vaulted roof."""
    b = S.b
    # The wide one. eaves: ring of its roof; the walls stand half a metre behind it
    low, sill, head, eave, flat, crown = 4.1, 6.3, 8.8, 9.35, 10.3, 11.4
    eaves = [(43.6, 28.3), (73.9, 28.3), (73.9, 25.0), (88.5, 25.0), (88.4, 42.8), (43.6, 42.6)]
    inner = [(43.6, 32.5), (78.1, 32.5), (78.1, 25.0), (84.3, 25.0), (84.2, 38.6), (43.6, 38.5)]
    walls_ = [(43.6, 28.8), (74.4, 28.8), (74.4, 25.0), (87.9, 25.0), (87.9, 42.2), (43.6, 42.1)]
    footbridge(S, [S.face(walls_[0], walls_[1])], low, sill, head, eave - 0.3, seed=0.83, level=0.005)
    footbridge(S, [S.face(walls_[3], walls_[4]), S.face(walls_[4], walls_[5])], low, sill, head, eave - 0.3, seed=0.87, level=0.005)
    S.face(walls_[1], walls_[2]).plane(low, eave - 0.3, **BRIDGE)
    lid(b, walls_, low, down=True, color=(150, 148, 142))
    lid(b, eaves, eave - 0.3, down=True, **BRIDGE)
    cream = {"color": (206, 198, 184), "mat": PAINT}
    for i in (0, 1, 3, 4):
        f = S.face(eaves[i], eaves[i + 1])
        f.plane(eave - 0.3, eave, **BRIDGE)
        b.flat([up(eaves[i], eave), up(eaves[i + 1], eave), up(inner[i + 1], flat), up(inner[i], flat)], [(0, 1, 2, 3)], **cream)
    lid(b, inner, flat, **cream)
    solid(b, [(47.2, 32.8), (79.0, 32.9), (79.0, 28.0), (83.9, 28.0), (83.8, 37.8), (47.2, 37.5)], flat, crown, top_kw=dict(color=(212, 207, 198)), **cream)
    for p in ((45.6, 41.3), (45.6, 29.6), (74.6, 41.5), (74.9, 29.6), (87.4, 41.6), (87.4, 29.6)):  # only the one at the far corner is certain
        b.box(up(p, (LOW + low) / 2), (0.9, low - LOW, 0.9), color=(190, 186, 176), mat=CONCRETE, skip=("-y", "+y"))
    # The narrow one, higher and between the lantern and the stair towers of the car park
    pair = [S.face((53.2, -21.0), (80.0, -20.9)), S.face((80.0, -12.9), (53.2, -13.0))]
    footbridge(S, pair, 7.7, 9.2, 11.2, 11.5, seed=0.91)
    lid(b, rect(53.2, -21.0, 80.0, -12.9), 7.7, down=True, color=(150, 148, 142))
    vault(b, *pair, 11.5, 1.2, color=(204, 202, 196), mat=PAINT)
    S.clear(eaves)
    S.clear(rect(53.2, -21.0, 80.0, -12.9))


def mall():
    S = Site("peabody_place_mall")
    walls(S)
    roofs(S)
    drum(S)
    corner(S)
    lantern(S)
    bridges(S)
    S.place([(-55.6, -66.4), (38, -66.4), (50, -58), (54.4, -45), (52, -34), (54, -20), (53.7, -12), (45.8, 24.4), (44.1, 67.4), (-55.6, 67.4)], 25)
    S.places[-1]["top"] = S.y0 + 31
    S.clear(arc(C, R + 3, 0, 345, 23))
    return S
