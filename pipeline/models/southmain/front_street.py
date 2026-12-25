"""Warehouses and lofts along Front Street, and three houses east of Main Street. Masses, roof steps and roof colours are
measured in the lidar and the aerial; of their fronts no free photograph was found, so bays and materials are drawn after
houses of the same size and age that stand round the corner."""
from mesh_format import CORRUGATED
from southmain.kit import *  # noqa: F403
from southmain.row import body, front
from southmain.site import landmark

LIME, CAST = stone(178, 166, 142), stone(150, 146, 136)
STEEL = (52, 56, 60)
SHOPS = dict(use=SHOP, level=0.07, blinds=0.12)


def pattern(w=1.35, h=2.1, arch=0.16, frame=STEEL, **kw):
    """Loft windows: segment-headed, two sash or steel lights."""
    return dict(w=w, h=h, arch=arch, recess=0.24, mull=(w / 2, h / 2), bar=0.055, frame=frame, use=FLATS, blinds=0.35) | kw


def loft(p, wall, W, D, h, floors, bay, g, base=4.3, trim=LIME, doors=None, pilaster=0.08, sides=("right", "left"), crown=True, lintel=0.0, words=None):
    """A warehouse: piers and shop windows at the pavement, regular bays above, a corbelled cornice, plain long sides."""
    f, right, back, left = p.faces((0, 0, W, D))
    n = max(2, int(round(W / bay)))
    w = W / n
    kinds = [("g", 1), ("g", 1)]
    middle = n // 2 if doors is None else doors
    ground(f, [(w * k + 0.5, w * (k + 1) - 0.5, 3.4, [("g", 0.6), ("D", 1), ("g", 0.6)] if k == middle else kinds, dict(depth=0.3, transom=0.75, lights=5, frame=STEEL, stall=wall, **SHOPS)) for k in range(n)], base, wall)
    f.win(0, W, base, h - 0.2, floors - 1, n, g, **wall)
    f.wall(0, W, h - 0.2, h + 0.35, 0.0, **wall)
    st = (h - 0.2 - base) / (floors - 1)
    if pilaster:
        f.blocks([(max(0, w * k - 0.36), min(W, w * k + 0.36), -1.5, h - 0.25) for k in range(n + 1)], pilaster, faces="flrt", **wall)
    f.blocks([(0, W, base - 0.16, base + 0.12)], pilaster + 0.06, faces="flrtb", **trim)
    sill_ = [(w * (k + 0.5) - g["w"] / 2 - 0.1, w * (k + 0.5) + g["w"] / 2 + 0.1, base + st * (j + 0.5) - g["h"] / 2 + g.get("lift", 0) - 0.14, base + st * (j + 0.5) - g["h"] / 2 + g.get("lift", 0)) for k in range(n) for j in range(floors - 1)]
    f.blocks(sill_, 0.08, faces="flrtb", **trim)
    if lintel:
        f.blocks([(a, b, c + g["h"] + 0.14, c + g["h"] + 0.14 + lintel) for a, b, c, _ in sill_], 0.04, faces="flrtb", **trim)
    if crown:
        cornice(f, h - 0.35, 0.55, 0.32, wall, dentils=0.55)
        f.blocks([(0, W, h + 0.3, h + 0.42)], 0.1, -0.3, faces="flrtb", **trim)
    if words:
        f.text(words, W / 2, base - 0.76, 0.42, 0.02, "league-gothic", spacing=0.2, color=(206, 200, 186), mat=PAINT, depth=0.02, curve=3)
    for side, q in (("right", right), ("back", back), ("left", left)):
        k = max(1, int(round((q.L - 3) / (bay * 1.25))))
        if side in sides or side == "back":
            q.win(1.5, q.L - 1.5, 0.4, h - 0.2, floors, k, g | dict(blinds=0.45), **wall)
            q.wall(0, 1.5, 0.4, h - 0.2, 0.0, **wall)
            q.wall(q.L - 1.5, q.L, 0.4, h - 0.2, 0.0, **wall)
            q.wall(0, q.L, -4.0, 0.4, 0.0, **wall)
            q.wall(0, q.L, h - 0.2, h + 0.35, 0.0, **wall)
        else:
            q.wall(0, q.L, -4.0, h + 0.35, 0.0, **wall)
    return f, right, back, left


@front("f408")
def f408(p):
    wall = brick(132, 74, 56)
    W, D, h = 30.0, 47.4, 17.4
    loft(p, wall, W, D, h, 4, 4.3, pattern(2.2, 2.3, 0.2), words="PAPERWORKS")
    well = rect(26.3, 21.0, 29.2, 27.0)
    roof(p.b, rect(0, 0, W, D), h, h + 0.42, 0.35, (142, 148, 156), wall, LIME, holes=[well])
    for a, c in zip(well, np.roll(well, 1, 0)):
        g = p.face(a, c)
        g.win(0, g.L, 0.4, h, 4, max(1, int(g.L / 2.6)), pattern(1.5, 2.2, 0.0), **wall)
    lid(p.b, well, 0.4, color=(120, 116, 108), ao=0.5)
    # On the roof: a raised terrace of planks in the shape of an L with a glass front, and a white bar with the stairs behind it.
    deck, white = dict(color=(116, 104, 92), mat=WOOD), paint(196, 192, 186)
    ell = [(5.4, 19.0), (12.2, 19.0), (12.2, 8.6), (20.2, 8.6), (20.2, 19.0), (18.6, 25.2), (5.4, 25.2)]
    for f in p.faces(ell):
        f.wall(0, f.L, h, h + 1.5, 0.0, **paint(120, 122, 122))
    lid(p.b, ell, h + 1.5, **deck)
    railing(p.d, [(*q, h + 1.5) for q in [*ell, ell[0]]], 1.05, 1.8, "bars", (52, 56, 60))
    house(p.b, rect(5.5, 19.2, 9.8, 25.0), h + 1.5, h + 2.0, white, (200, 196, 190), 0.1)
    for q in ([(16.4, 14.6), (19.4, 14.6), (21.8, 33.4), (21.8, 39.0), (18.6, 39.0)], rect(21.8, 33.4, 25.8, 39.0)):
        house(p.b, q, h, h + 4.0, white, (200, 196, 190), 0.12)
    f = p.face((25.8, 33.4), (25.8, 39.0))
    f.win(0.3, f.L - 0.3, h + 0.2, h + 3.2, 1, 2, dict(w=2.3, h=2.6, recess=0.02, mull=(1.15, 0), bar=0.07, frame=STEEL, use=FLATS, blinds=0.3), 0.02, **white)
    for a in ((4.0, 5.0), (26.0, 5.0), (4.0, 42.0), (26.0, 42.0)):
        unit(p, *a, 2.0, 1.6, h, h + 1.4)
    p.place((0, 0, W, D), h + 4.0, basis="measured")


@front("f420")
def f420(p):
    wall = brick(146, 100, 76)
    W, D, h = 20.4, 47.4, 22.4
    loft(p, wall, W, D, h, 5, 4.1, pattern(2.0, 2.4, 0.0, mull=(0.67, 0.8)), lintel=0.3)
    roof(p.b, rect(0, 0, W, D), h, h + 0.5, 0.35, (128, 122, 108), wall, LIME)
    house(p.b, rect(1.0, 25.3, 3.8, 33.6), h, h + 3.4, wall, (150, 146, 138), 0.2)
    tank(p, 16.4, 31.8, h, h + 6.0, 5.4, paint(66, 78, 92), legs=0.3)
    for a in ((8.0, 10.0), (12.0, 10.0), (8.0, 40.0)):
        unit(p, *a, 2.0, 1.6, h, h + 1.4)
    p.place((0, 0, W, D), h + 6.0, basis="measured")


@front("f436", "bluffs")
def f436(p):
    wall = brick(128, 72, 54)
    h = 13.4
    a, b = (-19.6, 1.0, 0.0, 45.4), (0.0, 0.0, 7.6, 45.4)
    # The old shop to the south, the new flats beside it with white upper floors.
    f, _, back, left = p.faces(a)
    n = 5
    w = f.L / n
    f.win(0, f.L, 0.3, 4.3, 1, n, dict(w=2.6, h=2.6, recess=0.3, mull=(1.3, 1.9), bar=0.06, frame=STEEL, **SHOPS), **wall)
    f.wall(0, f.L, -1.5, 0.3, 0.0, **wall)
    f.win(0, f.L, 4.3, h, 3, n, pattern(1.9, 1.9, 0.0), **wall)
    for k in (1, 3):
        for j in range(3):
            balcony(f, w * k + 0.5, w * (k + 1) - 0.5, 4.5 + 3.03 * j, 1.3, paint(120, 122, 122), paint(40, 42, 45), "bars")
    for q in (back, left):
        q.win(0, q.L, 0.4, h, 4, int(q.L / 4.2), pattern(1.7, 1.8, 0.0), **wall)
        q.wall(0, q.L, -4.0, 0.4, 0.0, **wall)
    f, right, back, _ = p.faces(b)
    pale = paint(196, 194, 186)
    ground(f, [(0.8, 6.8, 3.4, [("g", 1), ("D", 0.9), ("g", 1)], dict(depth=0.3, transom=0.75, frame=STEEL, stall=wall, **SHOPS))], 4.3, wall)
    f.win(0, f.L, 4.3, h, 3, 2, pattern(2.3, 2.0, 0.0), **pale)
    for q in (right, back):
        q.win(0, q.L, 0.4, h, 4, max(2, int(q.L / 4.2)), pattern(1.7, 1.8, 0.0), **wall)
        q.wall(0, q.L, -4.0, 0.4, 0.0, **wall)
    ring = [(-19.6, 1.0), (0.0, 1.0), (0.0, 0.0), (7.6, 0.0), (7.6, 45.4), (-19.6, 45.4)]
    roof(p.b, ring, h, h + 0.7, 0.3, (198, 192, 184), wall, LIME)
    house(p.b, rect(5.6, 1.4, 7.0, 6.2), h, 14.8, wall, (190, 186, 178), 0.1)
    for u in np.arange(-16, 6, 4.4):
        for v in (12, 30):
            unit(p, u, v, 1.5, 1.2, h, h + 1.1)
    p.place(ring, 14.6, basis="measured")


@front("f415", "bluffs")
def f415(p):
    """Nettleton: a tall old loft block to the south with new flats on its roof; beside it wide low halls round two planted
    courts that were cut into their roofs."""
    wall, pale, clad = brick(136, 78, 58), brick(150, 142, 128), paint(104, 108, 112)
    whole = rect(-69.0, 0.2, -40.5, 61.0)
    ledge, top = 12.55, 15.75
    # The fourth storey stands back from the street and from three of the corners.
    cuts = [(-69.0, 0.2, -64.9, 22.6), (-69.0, 55.4, -63.0, 61.0), (-45.2, 53.8, -40.5, 61.0), (-45.0, 0.2, -40.5, 10.8), (-69.0, 0.2, -40.5, 2.6)]
    upper = ccw(poly(whole).difference(shapely.union_all([box(*q) for q in cuts])).exterior.coords[:-1])
    edges = {k: p.face(a, c) for k, (a, c) in dict(south=(whole[0], whole[1]), east=(whole[1], whole[2]), north=(whole[2], whole[3]), west=(whole[3], whole[0])).items()}
    for f in edges.values():
        n = int(round(f.L / 4.75))
        w = f.L / n
        f.wall(0, f.L, -4.0, 0.4, 0.0, **wall)
        f.win(0, f.L, 0.4, 12.4, 3, n, pattern(2.4, 2.4, 0.14, mull=(0.8, 1.2)), **wall)
        f.wall(0, f.L, 12.4, 12.9, 0.0, **wall)
        f.blocks([(max(0, w * k - 0.4), min(f.L, w * k + 0.4), -4.0, 12.5) for k in range(n + 1)], 0.1, faces="flrt", **wall)
        f.blocks([(0, f.L, 12.55, 12.8)], 0.16, faces="ftb", **wall)
    for k, a, c in (("south", 0, 28.5), ("east", 0, 10.6), ("east", 53.6, 60.8), ("north", 0, 4.7), ("north", 22.5, 28.5), ("west", 0, 5.6), ("west", 38.4, 60.8)):
        f = edges[k]
        parapet(p.face(f.plan(a), f.plan(c)), level(c - a, 13.45), 12.9, wall, 0.3, LIME)
    for g in shapely.get_parts(poly(whole).difference(poly(upper))):
        lid(p.b, g, ledge, color=(150, 142, 128), mat=CONCRETE)
    for f in p.faces(upper):
        n = max(1, int(round(f.L / 4.75)))
        f.wall(0, f.L, ledge, 12.95, 0.0, **wall)
        f.win(0, f.L, 12.95, 15.55, 1, n, pattern(2.4, 2.1, 0.14, mull=(0.8, 1.05)), **wall)
        f.wall(0, f.L, 15.55, top + 0.45, 0.0, **wall)
        f.blocks([(0, f.L, 15.7, 15.95), (0, f.L, top + 0.4, top + 0.5)], 0.14, -0.05, faces="flrtb", **LIME)
    roof(p.b, upper, top, top + 0.45, 0.35, (148, 144, 134), wall, LIME)
    # Flats of the conversion on top of it, in grey metal.
    flats = [ccw(poly(rect(-64.6, 3.4, -57.4, 15.2)).union(box(-57.5, 7.0, -52.9, 15.2)).union(box(-53.0, 11.2, -43.4, 18.8)).exterior.coords[:-1]), rect(-64.6, 19.6, -55.0, 41.2), rect(-47.2, 33.0, -41.3, 37.3)]
    for q in flats:
        for f in p.faces(q):
            f.wall(0, f.L, ledge if f.plan(1, 0)[0] < -64.5 or f.plan(1, 0)[1] < 3.5 else top, top + 0.1, 0.0, **clad)
            n = max(1, int(f.L / 2.6))
            f.win(0, f.L, top + 0.1, 19.0, 1, n, dict(w=min(2.1, f.L / n - 0.4), h=2.4, recess=0.03, mull=(1.05, 0), bar=0.07, frame=STEEL, use=FLATS, blinds=0.35), **clad)
        roof(p.b, q, 19.05, 19.35, 0.25, (196, 192, 186), clad)
    house(p.b, rect(-44.6, 37.3, -41.2, 42.6), top, 17.1, clad, (196, 192, 186), 0.1)
    tank(p, -58.0, 50.0, top, top + 7.4, 3.6, paint(150, 152, 152), legs=0.45)
    halls(p, pale)
    p.place(whole, 19.4, basis="measured")


def halls(p, pale):
    """The low part of Nettleton with shops, offices and covered parking."""
    white = dict(color=(202, 196, 188), mat=MATTE)
    low = [(-40.5, 5.0), (0.0, 5.0), (0.0, 0.0), (23.2, 0.0), (23.2, 11.5), (12.0, 11.5), (11.6, 47.6), (-40.5, 47.6)]
    for f in p.faces(low):
        if f.t[0] > 0.9 and f.L > 8:
            h = 3.9 if f.o[1] < 1 else 5.3
            n = int(round(f.L / 4.4))
            w = f.L / n
            ground(f, [(w * k + 0.45, w * (k + 1) - 0.45, h - 1.0, [("g", 1), ("g", 1)] if k % 3 else [("g", 0.7), ("D", 1), ("g", 0.7)], dict(depth=0.25, transom=0.6, lights=5, frame=STEEL, stall=pale, **SHOPS)) for k in range(n)], h + 0.3, pale)
        elif f.t[0] < -0.9 and f.L > 40:
            # The roof comes down in a curve over the loading side towards the railway.
            n = int(round(f.L / 6.4))
            f = f.sub(0, f.L, 2.8)
            f.win(0, f.L, 0.2, 3.7, 1, n, dict(w=4.4, h=2.7, recess=0.3, mull=(1.1, 0.9), bar=0.06, frame=STEEL, use=OFFICE, blinds=0.3), **pale)
            f.wall(0, f.L, -4.0, 0.2, 0.0, **pale)
            arc = [(-2.8, 5.35), (-1.8, 5.1), (-0.9, 4.65), (-0.3, 4.1), (0.15, 3.6)]
            quads(f.b, [[f.at(0, y0, o0), f.at(0, y1, o1), f.at(f.L, y1, o1), f.at(f.L, y0, o0)][::-1] for (o0, y0), (o1, y1) in zip(arc, arc[1:])], **white)
            for s, k in ((0, 1), (f.L, -1)):
                side = [f.at(s, y, o) for o, y in arc] + [f.at(s, -4.0, 0.0), f.at(s, -4.0, -2.8)]
                for j in range(1, len(side) - 1):
                    quads(f.b, [[side[0], side[j], side[j + 1], side[j + 1]][::k]], **pale)
        else:
            f.wall(0, f.L, -4.0, 5.5 if f.plan(f.L / 2)[1] > 11.4 or f.plan(1)[0] < 0 else 4.2, 0.0, **pale)
    courts = [rect(-40.4, 18.3, -3.2, 23.8), rect(-40.4, 30.5, -3.2, 35.8)]
    lid(p.b, poly([(-40.5, 5.0), (12.0, 5.0), (12.0, 11.5), (11.6, 47.6), (-40.5, 47.6)], courts), 5.4, **white)
    lid(p.b, rect(0, 0, 23.2, 11.5), 3.9, **white)
    glazed = dict(w=2.7, h=4.4, recess=0.12, mull=(0.9, 1.45), bar=0.06, frame=STEEL, use=OFFICE, blinds=0.25)
    for i, q in enumerate(courts):
        for a, c in zip(q, np.roll(q, 1, 0)):
            f = p.face(a, c)
            f.wall(0, f.L, -2.0, -0.6, 0.0, **pale)
            f.win(0, f.L, -0.6, 4.9, 1, max(1, int(f.L / 3.1)), glazed, **pale)
            f.wall(0, f.L, 4.9, 6.75, 0.0, **pale)
        walls(p.b, grow(q, 0.22), 5.4, 6.75, **white)
        lid(p.b, poly(grow(q, 0.22), [q]), 6.75, **white)
        # Paving with beds and shrubs, and a covered bridge from hall to hall.
        lid(p.b, q, -1.0, color=(120, 112, 100), mat=CONCRETE)
        v0, v1 = q[0][1], q[2][1]
        house(p.b, rect(-25.5, v0, -23.4, v1), -1.0, 2.1, paint(70, 74, 78), (130, 124, 114), 0.05)
        rng = np.random.default_rng(415 + i)
        for u in np.arange(-38.5, -5.0, 3.1):
            if -27.5 < u < -21.5:
                continue
            v = v0 + (1.3 if rng.random() < 0.5 else v1 - v0 - 1.3)
            bed = rect(u - 1.2, v - 0.8, u + 1.2, v + 0.8)
            walls(p.b, bed, -1.0, -0.55, **pale)
            lid(p.b, bed, -0.6, color=(58, 66, 40), mat=PLANTING)
            for k in range(3):
                r = rng.uniform(0.45, 0.8)
                cone(p.b, (u - 0.8 + 0.8 * k, v + rng.uniform(-0.2, 0.2)), [(r * 0.7, -0.6), (r, -0.6 + r * 0.8), (r * 0.7, -0.6 + r * 1.6), (0, -0.6 + r * 2.0)], 7, color=(62 + int(rng.integers(12)), 78, 44), mat=PLANTING)
    for u, v in ((1.0, 40.5), (1.0, 14.6), (-0.8, 33.0), (-0.8, 21.0), (-10.0, 27.2), (-22.0, 27.2), (-34.0, 27.2)):
        unit(p, u, v, 2.4, 1.5, 5.4, 6.6)
    p.place(low, 5.6, id="f415_halls", basis="measured")


@front("f345")
def f345(p):
    """Annex Lofts: two old halls side by side under one roof line, big square windows."""
    wall, wall2 = brick(140, 88, 66), brick(118, 66, 52)
    for (u0, u1, h), look, bay in (((0.0, 22.9, 9.3), wall, 4.5), ((22.9, 45.6, 10.4), wall2, 4.5)):
        f, right, back, left = p.faces((u0, 0, u1, 51.7))
        n = 5
        w = f.L / n
        ground(f, [(w * k + 0.5, w * (k + 1) - 0.5, 3.5, [("g", 1), ("g", 1)] if k != 2 else [("g", 0.6), ("D", 1), ("g", 0.6)], dict(depth=0.3, transom=0.8, lights=6, frame=STEEL, stall=look, **SHOPS)) for k in range(n)], 4.4, look)
        f.win(0, f.L, 4.4, h - 0.6, 1, n, pattern(3.0, 2.7 if h < 10 else 3.4, 0.0, mull=(0.75, 1.4)), **look)
        f.wall(0, f.L, h - 0.6, h + 0.3, 0.0, **look)
        f.blocks([(max(0, w * k - 0.42), min(f.L, w * k + 0.42), -1.5, h - 0.4) for k in range(n + 1)], 0.1, faces="flrt", **look)
        f.blocks([(0, f.L, h - 0.35, h - 0.15), (0, f.L, h + 0.3, h + 0.45)], 0.16, -0.05, faces="flrtb", **LIME)
        for q, open_ in ((right, u1 > 40), (back, True), (left, u0 < 1)):
            if open_:
                q.win(0, q.L, 0.4, h - 0.6, 2, int(q.L / 5.2), pattern(2.4, 2.2, 0.12, mull=(0.8, 1.1)), **look)
                q.wall(0, q.L, -4.0, 0.4, 0.0, **look)
                q.wall(0, q.L, h - 0.6, h + 0.3, 0.0, **look)
            else:
                q.wall(0, q.L, 8.0, h + 0.3, 0.0, **look)
        roof(p.b, rect(u0, 0, u1, 51.7), h, h + 0.45, 0.3, (182, 180, 166), look, LIME)
    house(p.b, rect(-3.6, 11.8, 0.0, 38.3), -4.0, 6.5, wall, (132, 134, 138), 0.2)
    house(p.b, rect(38.8, 29.0, 44.4, 35.0), 10.4, 14.5, wall2, (150, 148, 140), 0.2)
    house(p.b, rect(19.0, 32.2, 21.8, 37.8), 9.3, 12.8, wall, (150, 148, 140), 0.2)
    for q in ((36.9, 14.8, 5.0, 3.0, 1.5), (31.1, 32.0, 5.0, 3.0, 1.3), (11.6, 33.2, 4.0, 3.0, 1.7), (11.4, 18.2, 4.0, 3.0, 1.7)):
        y = 9.3 if q[0] < 22 else 10.4
        unit(p, *q[:4], y, y + q[4])
    p.place((-3.6, 0, 45.6, 51.7), 10.9, basis="measured")


@front("f485", "bluffs")
def f485(p):
    """Potter Lofts: a plain brick block of three floors on the river side of the street."""
    wall = brick(126, 76, 60)
    ring = [(-28.7, 0.1), (-6.8, 0.1), (-6.8, 7.1), (0.0, 7.1), (0.0, 0.1), (27.8, 0.1), (27.8, 22.6), (-6.6, 22.6), (-6.6, 28.3), (-28.7, 28.3)]
    h = 12.0
    for f in p.faces(ring):
        n = max(1, int(round(f.L / 4.3)))
        f.wall(0, f.L, -4.0, 0.5, 0.0, **wall)
        f.win(0, f.L, 0.5, h - 0.4, 3, n, pattern(2.2, 2.2, 0.0, mull=(0.73, 1.1)), **wall)
        f.wall(0, f.L, h - 0.4, h + 0.3, 0.0, **wall)
        w = f.L / n
        if f.L > 5:
            f.blocks([(max(0, w * k - 0.35), min(f.L, w * k + 0.35), -2.0, h - 0.3) for k in range(n + 1)], 0.08, faces="flrt", **wall)
        f.blocks([(0, f.L, h + 0.2, h + 0.38)], 0.12, -0.3, faces="flrtb", **CAST)
        if f.t[0] > 0.9 and f.L > 10:
            for k in range(1, n, 2):
                for j in (1, 2):
                    balcony(f, w * k + 0.5, w * (k + 1) - 0.5, 0.6 + 3.7 * j, 1.3, paint(96, 98, 100), paint(40, 42, 45), "bars")
            canopy(f, w * 2 + 0.4, w * 3 - 0.4, 3.2, 1.2, 0.18, paint(40, 42, 45), rods=2, lamps=1)
    lid(p.b, ring, h, color=(72, 80, 86), mat=MATTE)
    house(p.b, rect(18.5, 9.2, 22.7, 15.2), h, 14.6, wall, (90, 96, 100), 0.1)
    for q in ((14.1, 14.2, 4.0, 2.4, 1.5), (5.0, 13.2, 2.4, 1.8, 1.4), (-14, 12, 2.4, 1.8, 1.4), (-20, 20, 2.4, 1.8, 1.4)):
        unit(p, *q[:4], h, h + q[4])
    p.place(ring, h + 0.4, basis="measured")


@front("f352")
def f352(p):
    """Low hall with two taller corner pavilions, today a court of studios round a flat roof."""
    wall, trim_ = brick(120, 66, 56), CAST
    f = p.face((0, 0), (35.25, 0))
    L = f.L
    holes = [(1.6, 4.6), (5.6, 8.6), (9.6, 12.6), (13.6, 16.4), (18.6, 21.0), (21.8, 24.2), (26.2, 29.8), (31.6, 34.2)]
    ground(f, [(a, b, 3.5, [("g", 1), ("g", 1)] if k != 4 else [("g", 0.6), ("D", 1), ("g", 0.6)], dict(depth=0.3, transom=0.8, lights=4, frame=STEEL, stall=wall, **SHOPS)) for k, (a, b) in enumerate(holes)], 4.3, wall)
    top = lambda s: 11.2 if s < 17.5 or 25.0 < s < 31.0 else 8.0
    up_ = [(a + 0.3, b - 0.3, 5.0, 7.0) for a, b in holes]
    opened(f, up_, 4.3, 8.0, 0.2, **wall)
    hung(f, up_, frame=STEEL, cols=2)
    sills(f, up_, trim_)
    for a, b in ((0.0, 17.5), (25.0, 31.0)):
        third = [(s0 + 0.3, s1 - 0.3, 8.6, 10.3) for s0, s1 in holes if s0 >= a and s1 <= b]
        opened(f, third, 8.0, 11.3, 0.2, s0=a, s1=b, **wall)
        hung(f, third, frame=STEEL, cols=2)
        sills(f, third, trim_)
        cornice(f, 10.9, 0.5, 0.3, trim_, s0=a, s1=b, dentils=0.5)
        f.blocks([(a, b, 11.3, 11.45)], 0.12, -0.3, faces="flrtb", **trim_)
    for a, b in ((17.5, 25.0), (31.0, 35.25)):
        f.blocks([(a, b, 7.75, 8.15)], 0.16, -0.3, faces="flrtb", **trim_)
    body(p, wall, coping=trim_, sides={}, back=rear_(1.2, 1.9))
    p.place((0, 0, 35.2, 50.2), 11.4, basis="measured")


def rear_(w, h):
    """Plain windows on the backs."""
    return dict(w=w, h=h, recess=0.14, mull=(0, h / 2), bar=0.05, frame=(172, 168, 158), use=FLATS, blinds=0.5, lift=0.15)


@front("f364")
def f364(p):
    wall = paint(150, 154, 156)
    f = p.face((0, 0), (11.17, 0))
    ground(f, [(0.8, 10.4, 3.5, [("g", 1), ("g", 1), ("D", 0.9), ("g", 1), ("g", 1)], dict(depth=0.35, transom=0.8, lights=8, frame=STEEL, stall=wall, **SHOPS))], 4.3, wall)
    holes = spots(4, 1.3, 0.5, 10.7, 5.0, 7.1)
    opened(f, holes, 4.3, 8.3, 0.2, **wall)
    hung(f, holes, frame=(200, 198, 190))
    sills(f, holes, CAST)
    lintels(f, holes, CAST)
    cornice(f, 7.75, 0.4, 0.25, CAST, dentils=0.4)
    parapet(f, stepped(f.L, 8.35, [(0.0, 0.0), (3.4, 0.45), (7.8, 0.0)]), 8.0, wall, 0.3, CAST)
    body(p, brick(136, 84, 66), coping=CAST, back=rear_(1.1, 1.7))
    p.place((0, 0, 11.2, 45.6), 8.8, basis="measured")


@front("f374")
def f374(p):
    wall = brick(142, 92, 70)
    W, D, h = 21.7, 29.8, 10.9
    loft(p, wall, W, D, h, 3, 4.3, pattern(1.6, 1.9, 0.16), words="374 SOUTH FRONT")
    roof(p.b, rect(0, 0, W, D), h, h + 0.42, 0.3, (200, 190, 180), wall, LIME)
    house(p.b, rect(13.4, D, 22.8, 33.9), -4.0, 4.0, wall, (164, 162, 146), 0.2)
    for q in ((11.4, 19.0, 1.8, 1.6, 1.4), (5.0, 12.0, 1.8, 1.6, 1.3), (16.0, 12.0, 1.8, 1.6, 1.3)):
        unit(p, *q[:4], h, h + q[4])
    p.place((0, 0, W, 33.9), 11.4, basis="measured")


@landmark("museum_lofts", "lorraine")
def museum_lofts(p):
    """Four storeys of 2020 round a light court: cars in a brick podium, three floors of flats in pale bays between recesses
    with balconies. Plan, court, roof and the rhythm of the side on Mulberry Street are read off the aerial of 2025."""
    base, pale, dark = brick(112, 74, 62), paint(176, 176, 170), paint(72, 76, 80)
    u0, v0, u1, v1 = ring = (-26.8, -22.3, 26.7, 22.5)
    y0, st, top = 3.0, 3.1, 12.35
    sash = dict(w=1.85, h=1.8, recess=0.13, mull=(0.92, 0.9), bar=0.06, frame=(48, 52, 56), use=FLATS, blinds=0.45, lift=0.1)
    doors = dict(w=2.5, h=2.35, recess=0.05, mull=(1.25, 0), bar=0.07, frame=(48, 52, 56), use=FLATS, blinds=0.35, lift=-0.25)

    def flats(f, marks):
        """Bays from mark to mark: pale wall and recess take turns, beginning with a wall."""
        for k, (a, b) in enumerate(zip(marks, marks[1:])):
            if k % 2 == 0:
                f.win(a, b, y0, y0 + 3 * st, 3, max(1, int(round((b - a) / 3.6))), sash, **pale)
                f.wall(a, b, y0 + 3 * st, top + 0.65, 0.0, **pale)
                continue
            f.win(a, b, y0, y0 + 3 * st, 3, 1, doors | dict(w=min(2.5, b - a - 0.7)), out=-1.35, **dark)
            f.hollow(a, b, y0, y0 + 3 * st, 1.35, **dark)
            f.blocks([(a, b, y0 + st * j - 0.22, y0 + st * j) for j in range(1, 3)], 0.05, -1.35, faces="ftb", **paint(146, 146, 142))
            f.wall(a, b, y0 + 3 * st, top + 0.45, 0.0, **dark)
            for j in range(3):
                railing(p.d, [(*f.plan(s, -0.04), y0 + st * j) for s in (a, b)], 1.05, 1.9, "bars", (44, 47, 50), step=0.26)
        f.blocks([(0, f.L, y0 - 0.16, y0 + 0.06)], 0.07, faces="flrtb", **CAST)

    huling, martin, north, mulberry = p.faces(ring)
    flats(mulberry, [0, 2.8, 6.4, 14.2, 18.2, 26.0, 30.0, 37.8, 41.6, mulberry.L])
    flats(martin, [0, 2.8, 6.4, 14.2, 18.2, 26.0, 30.0, 37.8, 41.6, martin.L])
    flats(huling, [0, 4.6, 8.4, 16.2, 20.0, 23.4, 30.1, 33.5, 37.3, 45.1, 48.9, huling.L])
    flats(north, [0, 4.6, 8.4, 16.2, 20.0, 33.5, 37.3, 45.1, 48.9, north.L])
    # The podium: entrance and fitness room behind glass on Huling Avenue, open grilles to the cars on the lower side.
    glazed = dict(depth=0.35, transom=0.7, lights=5, frame=(48, 52, 56), stall=base, use=OFFICE, level=0.1, blinds=0.1)
    ground(huling, [(24.0, 29.6, 2.6, [("G", 1), ("D", 1), ("G", 1)], glazed)] + [(a, a + 4.6, 2.5, [("g", 1), ("g", 1), ("g", 1)], glazed) for a in (31.2, 37.0, 42.8)], y0, base)
    canopy(huling, 23.6, 30.0, 2.62, 1.6, 0.2, dark, lamps=2)
    for f, n in ((martin, 7), (north, 8)):
        w = f.L / n
        holes = [(w * k + 0.8, w * (k + 1) - 0.8, 0.5, 2.2) for k in range(n) if not (f is martin and k == 3)]
        if f is martin:
            holes.append((w * 3 + 0.3, w * 4 - 0.3, -2.4, 2.2))
        opened(f, holes, -4.0, y0, 0.5, **base)
        for a, b, c, d in holes:
            f.wall(a, b, c, d, -0.5, color=(24, 25, 27), mat=MATTE, light=0.004, prog=WITH_LAMPS)
            f.blocks([(s - 0.03, s + 0.03, max(c, -1.6), d) for s in np.arange(a + 0.2, b, 0.2)], -0.1, -0.13, faces="flr", fine=True, **dark)
    mulberry.wall(0, mulberry.L, -4.0, y0, 0.0, **base)
    # The court on top of the podium.
    court = rect(-4.8, -11.5, 5.5, 15.3)
    for a, c in zip(court, np.roll(court, 1, 0)):
        f = p.face(a, c)
        f.win(0, f.L, y0, y0 + 3 * st, 3, int(round(f.L / 3.3)), sash, **pale)
        f.wall(0, f.L, y0 + 3 * st, top + 0.3, 0.0, **pale)
    lid(p.b, court, y0, color=(134, 130, 122), mat=CONCRETE, ao=0.7)
    for v in (-7.0, 0.0, 7.0, 12.0):
        q = rect(-2.4, v - 0.9, 3.1, v + 0.9)
        walls(p.b, q, y0, y0 + 0.5, **dark)
        lid(p.b, q, y0 + 0.45, color=(66, 74, 46), mat=PLANTING)
    white = (204, 197, 189)
    roof(p.b, rect(*ring), top, top + 0.55, 0.25, white, pale, dark, holes=[court])
    walls(p.b, grow(court, 0.2), top, top + 0.3, **pale)
    lid(p.b, poly(grow(court, 0.2), [court]), top + 0.3, **pale)
    # Rows of small condensers, one for each flat.
    for u, a, b, step in ((-18.6, -20.0, 18.0, 1.05), (-10.4, 4.0, 17.0, 1.05), (12.0, -4.0, 6.0, 1.3)):
        for v in np.arange(a, b, step):
            if int((v - a) / step) % 9 < 7:
                p.d.box(up((u, v), top + 0.42), (0.85, 0.7, 0.4), skip=("-y",), **paint(120, 122, 120))
    for v in (-17.0, -9.0, 0.5, 9.0, 16.0):
        for du in (0.0, 1.5):
            for dv in (0.0, 1.3, 2.6):
                p.d.box(up((18.5 + du, v + dv), top + 0.42), (0.85, 0.7, 0.4), skip=("-y",), **paint(120, 122, 120))
    p.place(ring, top + 0.65, basis="measured")


@landmark("vance115", "row")
def vance115(p):
    """Shop of about 1915 on the corner of Vance Avenue and Mulberry Street, later a disco, painted dark. The avenue is on the
    side of high v. A lower wing with a covered yard stands beside it."""
    wall, side = brick(84, 78, 80), brick(112, 90, 80)
    main = rect(0.9, -10.6, 9.8, 10.1)
    south, east, f, west = p.faces(main)
    h, n = 4.75, 3
    w = f.L / n
    shop = dict(depth=0.3, transom=0.6, lights=4, frame=(30, 30, 32), stall=wall, use=SHOP, level=0.1, blinds=0.1)
    ground(f, [(w * k + 0.4, w * (k + 1) - 0.4, 2.75, [("g", 1), ("g", 1)] if k != 1 else [("w", 0.5), ("D", 1), ("w", 0.5)], shop) for k in range(n)], 3.3, wall)
    parapet(f, stepped(f.L, h, [(0.0, 0.0), (f.L * 0.3, 0.45), (f.L * 0.7, 0.0)]), 3.3, wall, 0.3, CAST)
    f.awning(0.3, f.L - 0.3, 3.3, 1.3, 0.55, (30, 30, 33))
    f.blocks([(f.L / 2 - 2.0, f.L / 2 + 2.0, 3.75, 4.6)], 0.12, faces="flrtb", **paint(24, 24, 26))
    neon(f, "WKND", f.L / 2, 3.86, 0.56, (255, 120, 190), 3.0, "josefin-sans", out=0.18, tube=0.02, wide=3.2, curve=3)
    holes = [q for q in spots(4, 1.1, 1.0, east.L - 1.0, 1.0, 2.7)]
    opened(east, holes, -2.5, h, 0.2, **wall)
    hung(east, holes, frame=(40, 40, 42))
    south.wall(0, south.L, -2.0, h, 0.0, **side)
    west.wall(0, west.L, -2.0, h, 0.0, **side)
    roof(p.b, main, 4.25, h, 0.28, (196, 188, 177), wall, CAST)
    unit(p, 5.0, 4.0, 1.8, 1.4, 4.25, 5.35)
    unit(p, 4.0, -4.5, 1.2, 1.0, 4.25, 5.1)
    wing = rect(-6.0, -10.6, 0.9, -2.6)
    for g in p.faces(wing):
        g.wall(0, g.L, -2.0, 4.65, 0.0, **side)
    roof(p.b, wing, 4.4, 4.65, 0.25, (196, 188, 177), side)
    low = [(-9.3, -2.6), (0.9, -2.6), (0.9, 4.8), (-1.7, 4.8), (-1.7, 12.0), (-9.3, 12.0)]
    for g in p.faces(low):
        if g.o[1] > 11 and g.t[0] < -0.9:
            ground(g, [(0.6, 2.4, 2.2, [("w", 0.4), ("d", 1), ("w", 0.4)], shop)], 2.7, wall)
        else:
            g.wall(0, g.L, -2.0, 2.7, 0.0, **side)
    lid(p.b, rect(-9.3, -2.6, 0.9, 4.8), 2.65, color=(196, 188, 177), mat=MATTE)
    # The yard in front of the wing lies under dark slats.
    lid(p.b, rect(-9.3, 4.8, -1.7, 12.0), 0.1, color=(118, 108, 96), mat=WOOD, ao=0.6)
    for u in np.arange(-9.1, -1.7, 0.42):
        p.b.box((u, 2.66, -8.4), (0.14, 0.2, 7.2), skip=("-z", "+z"), **paint(46, 46, 48))
    p.place(ccw(shapely.union_all([poly(main), poly(wing), poly(low)]).buffer(0.01).simplify(0.05).exterior.coords[:-1]), h + 0.5, basis="measured")


@landmark("slider_inn", "row")
def slider_inn(p):
    """Tee's Garage of about 1920 on the corner of Talbot Avenue (low v) and Mulberry Street (high u), a burger bar today:
    roll-up doors, two roof monitors that face apart, and a terrace under a long white roof."""
    wall, white = brick(156, 96, 72), matte(206, 198, 191)
    ring = [(-6.8, -8.3), (12.6, -8.3), (12.6, 4.5), (-10.3, 4.5), (-10.3, -4.6)]
    talbot, east, back, west, corner = p.faces(ring)
    y, h = 4.5, 4.95
    kinds = dict(depth=0.25, transom=0.6, lights=5, frame=(44, 46, 48), stall=wall, use=SHOP, level=0.14, blinds=0.0)
    for g, n, entry in ((talbot, 5, 2), (east, 3, 0), (back, 5, 3)):
        w = g.L / n
        ground(g, [(w * k + 0.45, w * (k + 1) - 0.45, 3.0, [("G", 1), ("G", 1), ("G", 1)] if k != entry else [("g", 0.6), ("D", 1), ("g", 0.6)], kinds) for k in range(n)], 3.6, wall)
    for g in (talbot, east):
        parapet(g, stepped(g.L, h, [(0.0, 0.0), (g.L * 0.3, 0.4), (g.L * 0.7, 0.0)]), 3.6, wall, 0.3, CAST)
        g.text("SLIDER INN", g.L / 2, 3.98, 0.62, 0.03, "alfa-slab-one", color=(222, 214, 196), mat=PAINT, light=0.05, prog=WITH_LAMPS, depth=0.05, curve=3)
    back.wall(0, back.L, 3.6, h, 0.0, **wall)
    west.wall(0, west.L, -2.0, h, 0.0, **wall)
    ground(corner, [(1.6, corner.L - 1.6, 2.7, [("D", 1)], kinds)], h, wall)
    roof(p.b, ring, y, h, 0.3, (208, 200, 194), wall, CAST)
    # Each monitor has its glass in the high side and slopes down to the middle of the roof.
    for high, low_ in ((-4.4, 1.0), (7.5, 1.4)):
        a, b = ((high, 1.6), (high, -4.7)) if high < low_ else ((high, -4.7), (high, 1.6))
        g = p.face(a, b)
        g.win(0, g.L, y, 6.05, 1, 4, dict(w=1.35, h=1.1, recess=0.04, mull=(0.45, 0.55), bar=0.04, frame=(60, 62, 62), use=SHOP, level=0.06, blinds=0.0), **white)
        at = lambda u, v, z: (u, z, -v)
        q = [at(high, -4.7, 6.05), at(low_, -4.7, 4.6), at(low_, 1.6, 4.6), at(high, 1.6, 6.05)]
        quads(p.b, [q if high < low_ else q[::-1]], **white)
        for v, s in ((-4.7, 1), (1.6, -1)):
            tri = [at(high, v, y), at(low_, v, y), at(low_, v, 4.6), at(high, v, 6.05)]
            quads(p.b, [tri if (s > 0) == (high < low_) else tri[::-1]], **white)
    for u, v in ((10.4, 0.5), (9.8, -5.8)):
        unit(p, u, v, 1.7, 1.3, y, y + 1.3)
    # The terrace on the north side: planks, tables, a small and a long shelter with strings of lamps between them.
    steel, planks = paint(52, 54, 56), dict(color=(122, 104, 84), mat=WOOD)
    yard = [(-10.3, 4.5), (12.0, 4.5), (12.0, 14.2), (-11.0, 14.2)]
    lid(p.b, yard, 0.75, **planks)
    for g in p.faces(yard):
        if g.t[0] < 0.5:
            g.wall(0, g.L, -1.5, 0.75, 0.0, **tone(planks, 0.7))
            railing(p.d, [(*g.plan(0, -0.1), 0.75), (*g.plan(g.L, -0.1), 0.75)], 1.0, 2.2, "rails", (52, 54, 56))
    for (a, b, c, d), z in (((-11.0, 10.7, 12.2, 14.3), 3.6), ((5.0, 9.2, 12.2, 10.7), 3.6), ((-10.0, 5.2, -1.2, 9.4), 3.4)):
        p.b.box(((a + c) / 2, z, -(b + d) / 2), (c - a, 0.18, d - b), **white)
        for u in np.linspace(a + 0.2, c - 0.2, max(2, int((c - a) / 3.6))):
            for v in (b + 0.2, d - 0.2):
                p.d.box((u, (z + 0.75) / 2, -v), (0.1, z - 0.75, 0.1), skip=("-y", "+y"), **steel)
    for u in np.arange(-9.0, 12.0, 2.6):
        for v in (6.6, 12.5):
            if v > 10 or u < 9:
                p.d.box((u, 1.5, -v), (1.7, 0.06, 0.8), **planks)
                p.d.box((u, 1.1, -v), (0.1, 0.75, 0.6), skip=("-y",), **steel)
                for s in (-0.75, 0.75):
                    p.d.box((u, 1.2, -v - s), (1.6, 0.05, 0.28), **planks)
    for k in range(5):
        u = -9.5 + 5.0 * k
        pips(p.d, [(u + 2.0 * s, 3.5 - 1.2 * s * (1 - s), -(4.7 + 6.1 * s)) for s in np.linspace(0, 1, 13)], 0.04, kcd=5.0)
    p.place(ccw(shapely.union_all([poly(ring), poly(yard)]).buffer(0.01).simplify(0.05).exterior.coords[:-1]), h + 0.4, basis="measured")
