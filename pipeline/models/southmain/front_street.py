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
        f.text(words, W / 2, base + 0.35, 0.42, pilaster + 0.02, "league-gothic", spacing=0.2, color=(206, 200, 186), mat=PAINT, depth=0.02, curve=3)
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
    roof(p.b, rect(0, 0, W, D), h, h + 0.42, 0.35, (118, 122, 128), wall, LIME)
    # Later storey set back on the roof, glass between slim posts.
    q = rect(8.4, 13.8, 22.2, 37.2)
    for f in p.faces(q):
        n = int(f.L / 2.3)
        f.win(0, f.L, h, h + 3.6, 1, n, dict(w=f.L / n - 0.16, h=3.0, recess=0.02, mull=(1.05, 0), bar=0.07, frame=STEEL, use=FLATS, blinds=0.3), **paint(120, 122, 122))
    roof(p.b, grow(q, 0.7), h + 3.7, h + 4.0, 0.2, (190, 190, 186), paint(150, 152, 152))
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


@front("f436")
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


@front("f415")
def f415(p):
    """Nettleton: a tall old loft block to the south, long low halls with parking and shops to the north."""
    wall, pale = brick(136, 78, 58), brick(150, 142, 128)
    block_ = [(-69.0, 0.2, -40.5, 61.0)]
    u0, v0, u1, v1 = block_[0]
    top = 15.9
    for i, f in enumerate(p.faces(block_[0])):
        n = int(round(f.L / 4.75))
        f.win(0, f.L, 0.4, top - 0.4, 4, n, pattern(2.4, 2.3, 0.14, mull=(0.8, 1.15)), **wall)
        f.wall(0, f.L, -4.0, 0.4, 0.0, **wall)
        f.wall(0, f.L, top - 0.4, top + 0.4, 0.0, **wall)
        w = f.L / n
        f.blocks([(max(0, w * k - 0.4), min(f.L, w * k + 0.4), -4.0, top - 0.5) for k in range(n + 1)], 0.1, faces="flrt", **wall)
        cornice(f, top - 0.45, 0.6, 0.35, wall, dentils=0.6)
    roof(p.b, rect(*block_[0]), top, top + 0.45, 0.35, (148, 144, 134), wall, LIME)
    q = (-64.5, 2.5, -55.0, 40.5)
    for f in p.faces(q):
        n = max(2, int(f.L / 2.6))
        f.win(0, f.L, top, 19.0, 1, n, dict(w=2.1, h=2.4, recess=0.03, mull=(1.05, 0), bar=0.07, frame=STEEL, use=FLATS, blinds=0.35), **paint(104, 108, 112))
    roof(p.b, rect(*q), 19.05, 19.4, 0.25, (160, 158, 150), paint(104, 108, 112))
    house(p.b, rect(-52.6, 9.0, -42.8, 23.4), top, 19.1, wall, (160, 156, 146), 0.2)
    house(p.b, rect(-46.6, 32.6, -41.8, 41.8), top, 20.3, wall, (160, 156, 146), 0.2)
    tank(p, -58.0, 50.0, top, top + 7.4, 3.6, paint(150, 152, 152), legs=0.45)
    low = [(-40.5, 5.0), (0.0, 5.0), (0.0, 0.0), (23.2, 0.0), (23.2, 11.5), (12.0, 11.5), (11.6, 50.4), (-40.5, 50.4)]
    for f in p.faces(low):
        if f.t[0] > 0.9 and f.L > 8:
            h = 3.9 if f.o[1] < 1 else 5.3
            n = int(round(f.L / 4.4))
            w = f.L / n
            ground(f, [(w * k + 0.45, w * (k + 1) - 0.45, h - 1.0, [("g", 1), ("g", 1)] if k % 3 else [("g", 0.7), ("D", 1), ("g", 0.7)], dict(depth=0.25, transom=0.6, lights=5, frame=STEEL, stall=pale, **SHOPS)) for k in range(n)], h + 0.3, pale)
        else:
            f.wall(0, f.L, -4.0, 5.5 if f.plan(f.L / 2)[1] > 11.4 or f.plan(1)[0] < 0 else 4.2, 0.0, **pale)
    lid(p.b, [(-40.5, 5.0), (12.0, 5.0), (12.0, 11.5), (11.6, 50.4), (-40.5, 50.4)], 5.3, color=(202, 196, 186), mat=MATTE)
    lid(p.b, rect(0, 0, 23.2, 11.5), 3.9, color=(202, 196, 186), mat=MATTE)
    for u, v in ((-5, 33), (-25, 36), (-34, 24), (-12, 18), (-11, 30)):
        unit(p, u, v, 4.2, 1.6, 5.3, 6.7)
    p.place([(-69.0, 0.2), (-40.5, 0.2), (-40.5, 61.0), (-69.0, 61.0)], 19.4, basis="measured")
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


@front("f485", "station")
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
    """Long three-storey warehouse between Huling and Mulberry, flats today."""
    wall = brick(134, 80, 62)
    ring = p.outline()
    lo, hi = np.min(ring, 0), np.max(ring, 0)
    W, D = hi - lo
    q = rect(*lo, *hi)
    h = 11.2
    for f in p.faces(q):
        n = int(round(f.L / 4.5))
        f.wall(0, f.L, -3.0, 0.6, 0.0, **wall)
        f.win(0, f.L, 0.6, h - 0.5, 3, n, pattern(2.3, 2.2, 0.14, mull=(0.77, 1.1)), **wall)
        f.wall(0, f.L, h - 0.5, h + 0.3, 0.0, **wall)
        w = f.L / n
        f.blocks([(max(0, w * k - 0.4), min(f.L, w * k + 0.4), -2.0, h - 0.45) for k in range(n + 1)], 0.1, faces="flrt", **wall)
        f.blocks([(0, f.L, h - 0.4, h - 0.2), (0, f.L, h + 0.3, h + 0.45)], 0.16, -0.05, faces="flrtb", **LIME)
    roof(p.b, q, h, h + 0.45, 0.3, (150, 148, 142), wall, LIME)
    equipment(p.b, q, h, 6, 0.7)
    p.place(q, h + 0.5, basis="measured")


@landmark("vance115", "row")
def vance115(p):
    """Shop and club of about 1915 on Vance Avenue, painted dark today."""
    wall = brick(84, 78, 80)
    ring = p.outline()
    lo, hi = np.min(ring, 0), np.max(ring, 0)
    q = rect(*lo, *hi)
    f, right, back, left = p.faces(q)
    h = 5.6
    n = 3
    w = f.L / n
    ground(f, [(w * k + 0.5, w * (k + 1) - 0.5, 3.3, [("g", 1), ("g", 1)] if k != 1 else [("w", 0.5), ("D", 1), ("w", 0.5)], dict(depth=0.3, transom=0.7, lights=4, frame=(30, 30, 32), stall=wall, use=SHOP, level=0.1, blinds=0.1)) for k in range(n)], 4.2, wall)
    parapet(f, stepped(f.L, h, [(0.0, 0.0), (f.L * 0.3, 0.6), (f.L * 0.7, 0.0)]), 4.2, wall, 0.3, CAST)
    f.blocks([(f.L / 2 - 2.4, f.L / 2 + 2.4, 4.35, 5.35)], 0.12, faces="flrtb", **paint(24, 24, 26))
    neon(f, "WKND", f.L / 2, 4.5, 0.62, (255, 120, 190), 3.0, "josefin-sans", out=0.18, tube=0.02, wide=3.6, curve=3)
    for g in (right, back, left):
        g.wall(0, g.L, -2.0, h, 0.0, **wall)
    lid(p.b, q, h - 0.5, color=(118, 114, 108), mat=MATTE)
    unit(p, *(q.mean(0)), 2.4, 1.8, h - 0.5, h + 1.0)
    p.place(q, h + 0.6, basis="measured")


@landmark("slider_inn", "row")
def slider_inn(p):
    """Tee's Garage of about 1920, a burger bar today: roll-up doors, a covered terrace with strings of lamps."""
    wall = brick(156, 96, 72)
    ring = p.outline()
    lo, hi = np.min(ring, 0), np.max(ring, 0)
    q = rect(*lo, *hi)
    f, right, back, left = p.faces(q)
    h = 4.9
    for g in (f, left):
        n = max(3, int(round(g.L / 4.2)))
        w = g.L / n
        ground(g, [(w * k + 0.5, w * (k + 1) - 0.5, 3.1, [("G", 1), ("G", 1), ("G", 1)] if k != 1 else [("g", 0.6), ("D", 1), ("g", 0.6)], dict(depth=0.25, transom=0.6, lights=5, frame=(44, 46, 48), stall=wall, use=SHOP, level=0.14, blinds=0.0)) for k in range(n)], 3.9, wall)
        parapet(g, stepped(g.L, h, [(0.0, 0.0), (g.L * 0.28, 0.55), (g.L * 0.72, 0.0)]), 3.9, wall, 0.3, CAST)
        g.text("SLIDER INN", g.L / 2, 4.15, 0.62, 0.03, "alfa-slab-one", color=(222, 214, 196), mat=PAINT, light=0.05, prog=WITH_LAMPS, depth=0.05, curve=3)
    for g in (right, back):
        g.wall(0, g.L, -2.0, h, 0.0, **wall)
    lid(p.b, q, h - 0.4, color=(196, 192, 184), mat=MATTE)
    unit(p, *(q.mean(0)), 2.4, 1.8, h - 0.4, h + 1.0)
    p.place(q, h + 0.6, basis="measured")
