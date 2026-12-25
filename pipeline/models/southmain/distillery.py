"""Front Street south of Pontotoc Avenue: the Old Dominick Distillery with its rooster, Gus's, and the Oliver on the bluff."""
from southmain.kit import *  # noqa: F403
from southmain.onebeale import corner_balconies, dice, mass
from southmain.site import landmark

GREY = dict(color=(104, 102, 98), mat=BRICK)
DARK = paint(46, 47, 49)
LIME = paint(150, 148, 142)


@landmark("old_dominick", "row")
def old_dominick(p):
    """Two warehouses of the early 1900s, a distillery since 2017. u towards Front Street, v north."""
    conc = dict(color=(132, 130, 124), mat=CONCRETE)
    top = 8.4
    a, b, c = p.outline(), p.outline("dominick_bar"), p.outline("dominick_front")
    pane = dict(frame=DARK["color"], use=SHOP, bar=0.055, blinds=0.0)
    for ring, h in ((a, top), (b, 6.0), (c, 5.4)):
        for f in p.faces(ring):
            east = f.t[1] > 0.9
            n = max(2, int(round(f.L / 4.8)))
            w = f.L / n
            wall = GREY if ring is not c else brick(120, 72, 58)
            tall = h - 1.9
            f.win(0, f.L, 0.9, 0.9 + tall, 1, n, dict(w=w - 1.0, h=tall - 0.1, mull=((w - 1.0) / 4, 0.92), recess=0.25, level=0.015 if east else 0.05) | pane, **wall)
            f.wall(0, f.L, -4.5, 0.9, 0.0, **wall)
            f.wall(0, f.L, 0.9 + tall, h + 0.5, 0.0, **wall)
            f.blocks([(max(0, w * k - 0.42), min(f.L, w * k + 0.42), -3.0, 0.9 + tall + 0.25) for k in range(n + 1)], 0.1, faces="flrt", **(conc if ring is a else wall))
            f.blocks([(0, f.L, h + 0.5, h + 0.65)], 0.1, -0.3, faces="flrtb", **LIME)
            f.blocks([(0, f.L, 0.9 + tall + 0.25, 0.9 + tall + 0.5)], 0.14, faces="flrtb", **LIME)
        roof(p.b, ring, h, h + 0.55, 0.3, (186, 190, 190), GREY, LIME)
    # Black shop front on Front Street with the name over it.
    f = p.face((26.55, -14.0), (26.55, 13.1))
    opened(f, [(9.0, 19.0, -3, 3.6)], -2.0, 4.6, 0.0, s0=8.2, s1=19.8, out=0.14, **DARK)
    shopfront(f, 9.0, 19.0, 3.6, [("g", 2), ("D", 1.4), ("g", 2)], depth=0.2, transom=0.9, lights=8, frame=DARK["color"], use=SHOP, level=0.026, blinds=0.0, out=0.12)
    f.blocks([(8.2, 19.8, 4.6, 4.75)], 0.3, faces="flrtb", **DARK)
    f.text("OLD DOMINICK DISTILLERY", 14.0, 3.85, 0.42, 0.16, "alfa-slab-one", wide=9.4, color=(218, 214, 204), mat=PAINT, light=0.006, prog=WITH_LAMPS, depth=0.04, curve=3)
    canopy(f, 9.6, 18.4, 3.62, 1.6, 0.16, DARK, rods=2, lamps=3)
    # Skylights, plant, still house vents.
    for u, v in ((-14, 3), (-4, 3), (6, 3)):
        house(p.b, rect(u - 2, v - 1.6, u + 2, v + 1.6), top, top + 1.0, DARK, (150, 160, 164), 0.02)
    equipment(p.b, ((-22, -13), (2, -13), (2, 0), (-22, 0)), top, 3, 0.8)
    for u in (-20.5, -18.6):
        p.b.tube([up((u, 9.0), top), up((u, 9.0), top + 4.2)], 0.22, sides=10, color=(150, 152, 154), mat=METAL)
    # Roof deck on the lower house in the middle: boards, red sofas, strings of lamps.
    y = 6.05
    lid(p.b, rect(-6.0, 13.6, 26.0, 25.4), y, color=(122, 108, 92), mat=WOOD)
    railing(p.d, [(*q, y) for q in ((-6.0, 25.2), (26.1, 25.2), (26.1, 13.6))], 1.1, 1.8, "bars", (44, 46, 48))
    p.b.box(up((-6.0, 19.4), y + 1.6), (0.3, 3.2, 11.6), skip=("-y",), **GREY)
    f = p.face((-5.85, 25.2), (-5.85, 13.8))
    for u, v, r in ((14.0, 24.2, 0), (20.0, 24.2, 0), (24.8, 18.0, 1)):
        d = (3.4, 0.45, 0.9) if not r else (0.9, 0.45, 3.4)
        p.b.box(up((u, v), y + 0.3), d, skip=("-y",), **paint(150, 24, 26))
    house(p.b, rect(2.0, 17.0, 9.0, 20.0), y, y + 1.1, paint(128, 124, 118), (110, 86, 64), 0.02)
    ends = [((-5, 14.5), (25, 24.8)), ((-5, 24.8), (25, 14.5)), ((4, 14.0), (10, 25.0)), ((16, 14.0), (22, 25.0))]
    for q, r in ends:
        s = np.linspace(0, 1, 22)[:, None]
        w = np.array(q) + (np.array(r, float) - q) * s
        h = y + 3.8 - 0.7 * np.sin(np.pi * s[:, 0])
        p.d.tube([up(x, k) for x, k in zip(w, h)], 0.008, sides=3, caps=False, **BLACK)
        pips(p.d, [up(x, k) for x, k in zip(w[1:-1], h[1:-1])], 0.035, (255, 214, 150), 5.0, WITH_POWER, 0.06)
    for q in ((-5, 14.3), (25.6, 14.3), (25.6, 25.0), (-5, 25.0), (10, 25.0), (16, 25.0)):
        p.b.box(up(q, y + 1.9), (0.1, 3.8, 0.1), skip=("-y",), **DARK)
    sign(p, top)
    p.place([tuple(a[i]) for i in range(len(a))], 9.0, basis="measured")
    p.place([(-23.6, 13.1), (26.6, 13.1), (26.7, 39.4), (-23.6, 39.4)], 6.5, id="dominick_bar", basis="measured")


# The word on the roof as strokes: width, then points (metres from the street end, height above the roof), scaled in a photograph.
WORD = [
    (0.2, [(0.12, 4.58), (-0.35, 4.55), (-0.9, 4.45), (-1.35, 4.15), (-1.4, 3.95), (-1.2, 3.72), (-0.8, 3.6), (-0.5, 3.62), (-0.35, 3.9)]),
    (0.38, [(-0.2, 3.85), (-0.2, 2.9)]),
    (0.2, [(0.1, 4.58), (0.7, 4.6), (1.1, 4.35), (1.15, 4.0), (1.12, 3.3), (0.8, 3.0), (0.2, 2.9), (-0.6, 2.8), (-1.0, 2.62), (-1.05, 2.45), (-0.8, 2.3), (-0.4, 2.33), (0.1, 2.45)]),
    (0.35, [(1.1, 4.4), (1.1, 3.1)]),
    (0.3, [(0.1, 2.42), (2.8, 2.8), (4.5, 2.98), (7.5, 3.4), (9.2, 3.6), (9.8, 3.8), (10.15, 4.2), (10.0, 4.6), (9.6, 4.8), (9.2, 4.8)]),
    (0.34, [(1.8, 4.15), (1.8, 3.25)]), (0.36, [(2.6, 4.15), (2.6, 3.15)]), (0.16, [(1.8, 4.1), (2.15, 4.3), (2.6, 4.1)]), (0.16, [(1.8, 3.27), (2.2, 3.05), (2.6, 3.17)]),
    (0.33, [(3.15, 4.35), (3.15, 3.2)]), (0.33, [(3.85, 4.45), (3.85, 3.3)]), (0.33, [(4.6, 4.5), (4.6, 3.4)]), (0.16, [(3.15, 4.2), (3.5, 4.5), (3.85, 4.35)]), (0.16, [(3.85, 4.3), (4.25, 4.6), (4.6, 4.4)]),
    (0.36, [(5.25, 4.72), (5.25, 3.48)]), (0.36, [(5.95, 4.72), (5.95, 3.55)]), (0.36, [(6.65, 4.7), (6.65, 3.65)]), (0.16, [(5.95, 4.55), (6.35, 4.82), (6.65, 4.6)]),
    (0.36, [(7.25, 4.95), (7.25, 3.72)]), (0.36, [(7.88, 4.9), (7.88, 3.95)]), (0.18, [(7.88, 4.8), (8.25, 5.0), (8.6, 4.78)]), (0.16, [(7.95, 3.98), (8.2, 3.86), (8.55, 3.95), (8.8, 4.3), (8.95, 4.6)]),
    (0.36, [(9.1, 5.6), (9.1, 4.05)]), (0.2, [(9.2, 4.8), (9.45, 5.1), (9.75, 5.25), (10.0, 5.1), (10.1, 4.98)]),
]
BIRD = [(11.55, 5.25), (11.8, 5.15), (12.0, 4.98), (12.2, 4.75), (12.3, 4.5), (12.28, 4.2), (12.45, 4.05), (12.65, 4.05), (12.85, 4.25), (13.0, 4.5), (13.25, 4.68), (13.6, 4.8), (14.0, 4.84), (14.4, 4.75), (14.7, 4.6),
        (14.9, 4.35), (15.0, 4.0), (14.9, 3.6), (14.65, 3.12), (14.5, 3.4), (14.55, 4.1), (14.3, 3.5), (14.1, 3.28), (13.9, 3.45), (13.6, 3.25), (13.3, 3.05), (12.7, 2.95), (12.55, 2.6), (12.3, 2.55), (11.9, 2.6), (11.4, 2.95),
        (11.0, 3.15), (10.7, 3.35), (10.45, 3.6), (10.28, 3.85), (10.35, 4.1), (10.6, 4.4), (10.85, 4.6), (11.2, 4.7), (11.45, 5.0)]


def stroke(pts, w, n=2, **cap):
    """A line of a given width with its corners rounded off."""
    q = np.asarray(pts, float)
    for _ in range(n if len(q) > 2 else 0):
        a, b = q[:-1], q[1:]
        q = np.concatenate([q[:1], np.stack([0.75 * a + 0.25 * b, 0.25 * a + 0.75 * b], 1).reshape(-1, 2)[1:-1], q[-1:]])
    return shapely.LineString(q).buffer(w / 2, quad_segs=3, **cap)


def sign(p, top):
    """Red script and a speckled rooster on a steel lattice, facing north over the deck; the bird stands at the river end."""
    a, c = np.array(p.local(175.6, -730.0)), np.array(p.local(163.6, -722.3))
    f = p.face(a, c)  # seen from the deck the word runs from the street (left) to the river (right)
    steel, dark = paint(150, 142, 132), paint(62, 58, 56)
    y0 = top + 0.05
    posts = (0.0, 3.7, 7.3, 10.8, 14.2)
    for s in posts:
        p.b.beam(f.at(s, y0, 0.0), f.at(s, y0 + 4.95, 0.0), 0.2, 0.14, **steel)
        p.b.beam(f.at(s, y0, -2.0), f.at(s, y0 + 4.2, -0.08), 0.16, 0.12, **steel)
        p.d.beam(f.at(s, y0 + 1.9, 0.0), f.at(s, y0 + 1.9, -1.1), 0.08, 0.08, **steel)
    for h in (2.1, 2.7, 3.2, 3.75, 4.3, 4.9):
        p.b.beam(f.at(-0.1, y0 + h, 0.0), f.at(14.3, y0 + h, 0.0), 0.09, 0.07, **dark)
    for s0, s1 in ((4.9, 8.7), (8.0, 11.6)):
        for w in (0.0, -1.6):
            p.d.beam(f.at(s0, y0 + (0.15 if w else 0.4), w), f.at(s1, y0 + 1.95, w * 0.5), 0.09, 0.07, **steel)
            p.d.beam(f.at(s1, y0 + (0.15 if w else 0.4), w), f.at(s0, y0 + 1.95, w * 0.5), 0.09, 0.07, **steel)
    red, white = paint(178, 28, 38), paint(214, 212, 206)
    glow = lambda k: dict(light=k, prog=WITH_POWER)
    dots = [shapely.Point(5.25, 4.9).buffer(0.2, 4), shapely.Point(7.2, 5.12).buffer(0.2, 4)]
    ends = lambda i: dict(cap_style="flat") if len(WORD[i][1]) == 2 else {}
    word = shapely.union_all([stroke(q, w, **ends(i)) for i, (w, q) in enumerate(WORD)] + dots).simplify(0.008)
    f.sheet(shapely.affinity.translate(word, 0, y0), 0.42, 0.14, **red, **glow(0.16))
    core = shapely.union_all([stroke(q, 0.05, cap_style="flat") for _, q in WORD])
    f.sheet(shapely.affinity.translate(core, 0, y0), 0.43, fine=True, color=(255, 96, 92), mat=LAMP, light=1.1, prog=WITH_POWER)
    f.text("OLD", 2.45, y0 + 4.66, 0.5, 0.3, "alfa-slab-one", wide=2.0, depth=0.16, curve=2, **white, **glow(0.3))
    r = Face(f.b, f.d, f.plan(5.9), f.plan(10.4))
    rise = 0.47 / 4.5
    n = len("DISTILLERY")
    for k, ch in enumerate("DISTILLERY"):
        s = 0.22 + k * 4.06 / (n - 1)
        r.text(ch, s, y0 + 2.46 + rise * s, 0.38, 0.3, "alfa-slab-one", depth=0.12, curve=2, **white, **glow(0.3))
    rooster(f, y0, white, dark, glow)


def rooster(f, y, white, dark, glow):
    """The bird, white with black feather marks of our own, faces the word; its tail hangs over the river end."""
    put = lambda g: shapely.affinity.translate(g, 0, y)
    body = stroke([*BIRD, BIRD[0], BIRD[1]], 0.02, 1).union(poly(BIRD).buffer(0)).buffer(0.04, 2).simplify(0.012)
    body = poly(np.asarray(shapely.get_parts(body)[0].exterior.coords)[:-1])
    comb = shapely.union_all([shapely.Point(s, h).buffer(r, 4) for s, h, r in ((11.0, 5.3, 0.12), (11.25, 5.42, 0.14), (11.5, 5.42, 0.15), (11.72, 5.38, 0.13))] + [box(11.0, 5.12, 11.8, 5.36), poly([(10.95, 5.15), (11.5, 5.1), (11.4, 4.75), (11.2, 4.62), (11.0, 4.72)])])
    beak = poly([(10.76, 5.0), (11.06, 5.16), (11.06, 4.98)])
    legs = shapely.union_all([stroke([(12.4, 2.75), (12.35, 2.4), (12.1, 2.0)], 0.13), stroke([(11.45, 1.93), (12.5, 1.93)], 0.1), stroke([(12.0, 1.95), (12.35, 2.12)], 0.08), stroke([(12.0, 2.65), (11.5, 2.8), (10.8, 2.72), (10.62, 2.4)], 0.12), stroke([(10.6, 2.45), (10.75, 2.15), (11.0, 2.0)], 0.07)])
    jar = shapely.union_all([box(10.86, 1.98, 11.42, 2.42), box(10.98, 2.4, 11.3, 2.56)]).buffer(0.03, 2)
    back = body.union(comb).union(legs).union(jar).buffer(0.03, 2)
    f.sheet(put(back), 0.2, 0.12, **dark)
    f.sheet(put(body), 0.3, 0.16, **paint(146, 145, 141), **glow(0.09))
    f.sheet(put(body), 0.305, fine=True, **white, **glow(0.16))
    f.sheet(put(jar), 0.3, 0.16, **white, **glow(0.12))
    f.sheet(put(legs), 0.33, 0.16, **paint(204, 176, 84), **glow(0.12))
    f.sheet(put(comb.difference(body.buffer(-0.12))), 0.33, 0.16, **paint(186, 30, 40), **glow(0.2))
    f.sheet(put(beak), 0.33, 0.16, **paint(214, 180, 70), **glow(0.12))
    f.sheet(put(shapely.Point(11.28, 4.98).buffer(0.05, 4)), 0.345, fine=True, **paint(24, 22, 22))
    # Marks: small crescents in rows on neck, breast and wing, longer dashes that follow the sweep of the tail.
    marks = []
    trunk = box(10.2, 2.5, 12.95, 5.0)
    for j, h in enumerate(np.arange(2.62, 5.0, 0.115)):
        for i, s in enumerate(np.arange(10.3, 12.95, 0.165)):
            x = s + 0.082 * (j % 2) + 0.03 * (dice(i, j) - 0.5)
            lean = -0.9 + 0.5 * (h - 2.6) + 0.35 * (x - 10.3)
            k = shapely.affinity.rotate(poly([(-0.08, 0.04), (-0.035, -0.045), (0.035, -0.045), (0.08, 0.04), (0.0, 0.005)]), np.degrees(lean) * 0.5, origin=(0, 0))
            marks.append(shapely.affinity.translate(k, x, h))
    marks = [m for m in marks if trunk.contains(m) and body.buffer(-0.05).contains(m)]
    tail = body.intersection(box(12.7, 2.9, 15.2, 5.0)).buffer(-0.05)
    for i, k in enumerate(np.linspace(0.3, 1.02, 6)):
        t = np.linspace(np.radians(195), np.radians(-38), 40)
        arc = np.stack([13.72 + 1.22 * k * np.cos(t), 3.72 + 1.06 * k * np.sin(t)], 1)
        for m in range((i % 2) * 2, 37, 5):
            d = stroke(arc[m:m + 4], 0.085, 0, cap_style="flat").intersection(tail)
            marks += [g for g in shapely.get_parts(d) if g.geom_type == "Polygon" and g.area > 0.004]
    marks += [box(10.95, 2.1, 11.33, 2.14), box(10.95, 2.24, 11.33, 2.28), box(11.02, 2.46, 11.26, 2.49)]
    f.sheet(put(shapely.union_all(marks)), 0.315, fine=True, **paint(26, 25, 25))


@landmark("guss", "row")
def guss(p):
    """Gus's: a windowless brick box with a yellow door, a striped awning and a box sign with a black hen."""
    wall = brick(150, 82, 60)
    yellow, red = paint(222, 200, 46), paint(196, 40, 36)
    ring = rect(-9.7, -5.9, 9.7, 5.9)
    for f in p.faces(ring):
        f.wall(0, f.L, -1.5, 3.9, 0.0, **wall)
        f.blocks([(0, f.L, 3.6, 3.75), (0, f.L, 3.9, 4.0)], 0.06, -0.25, faces="flrtb", **wall)
    roof(p.b, ring, 3.7, 4.2, 0.28, (196, 198, 192), wall, paint(150, 146, 138))
    f = p.faces(ring)[3]
    y = f.lowest(3, 6)
    f.blocks([(3.4, 5.0, y, y + 2.35)], 0.06, faces="flrt", **yellow)
    f.blocks([(3.55, 4.85, y + 0.05, y + 2.2)], 0.09, faces="f", **tone(yellow, 1.08))
    glass(f, 3.85, 4.55, y + 1.3, y + 1.85, 0.1, 2, 1, (222, 200, 46), use=SHOP, level=0.020, fine=True)
    f.awning(2.2, 6.4, y + 3.15, 1.5, 0.6, (214, 210, 196), 0.3)
    stripes = [(2.2 + 0.42 * k, 2.41 + 0.42 * k) for k in range(10)]
    for a, b in stripes:
        q = [[f.at(a, y + 2.56, 1.52), f.at(b, y + 2.56, 1.52), f.at(b, y + 3.17, 0.02), f.at(a, y + 3.17, 0.02)]]
        quads(p.d, q, **yellow)
        f.blocks([(a, b, y + 2.27, y + 2.55)], 1.53, 1.51, faces="fb", fine=True, **yellow)
    # Box sign across the pavement.
    s, o, W, H, h0 = 5.7, 0.3, 2.6, 1.7, y + 3.35
    a, c, t = np.array(f.plan(s, o)), np.array(f.plan(s, o + W)), f.t * 0.17
    hen = poly([(0.0, 0.32), (0.08, 0.5), (0.0, 0.72), (0.2, 0.55), (0.42, 0.5), (0.52, 0.72), (0.56, 0.84), (0.66, 0.82), (0.72, 0.74), (0.63, 0.7), (0.62, 0.45), (0.5, 0.2), (0.4, 0.14), (0.42, 0.0), (0.36, 0.0), (0.34, 0.13), (0.26, 0.13), (0.26, 0.0), (0.2, 0.0), (0.2, 0.15)])
    for i, (q, r) in ((-1, (a, c)), (1, (c, a))):
        g = Face(p.b, p.d, q + t * i, r + t * i)
        g.sheet(box(0, h0, W, h0 + H).buffer(0.06), 0.0, -0.17, **red)
        g.sheet(box(0.09, h0 + 0.09, W - 0.09, h0 + H - 0.09), 0.02, light=0.16, prog=WITH_POWER, **paint(238, 222, 96))
        ink = dict(mat=PAINT, depth=0.0, curve=3)
        g.text("GUS'S", 0.98, h0 + 1.02, 0.46, 0.03, "alfa-slab-one", wide=1.55, color=(206, 40, 34), light=0.03, prog=WITH_POWER, **ink)
        g.text("FRIED CHICKEN", 0.98, h0 + 0.7, 0.21, 0.03, "archivo-black", wide=1.6, color=(206, 40, 34), light=0.03, prog=WITH_POWER, **ink)
        g.text("WORLD FAMOUS", 1.35, h0 + 0.24, 0.27, 0.03, "archivo-black", wide=2.1, color=(30, 34, 26), **ink)
        g.sheet(shapely.affinity.translate(hen, 1.8, h0 + 0.66), 0.03, **paint(24, 24, 24))
    unit(p, 2, 0, 2.2, 1.8, 3.7, 5.0)
    unit(p, -4, 1, 1.6, 1.4, 3.7, 4.8)
    for v in (-4.6, -2.8, 3.4):
        p.b.box(up((-10.5, v), 0.55), (1.2, 1.4, 1.3), skip=("-y",), color=(52, 82, 38), mat=PLANTING)
    p.place(ring, 4.2, basis="measured")


@landmark("the_oliver", "row")
def the_oliver(p):
    """Flats of 2025 on the bluff: a bar along Wagner Street, three fingers towards the river, a pool court between two of them."""
    u0, v0, u1, v1 = -26.1, -50.2, 27.7, 46.4
    ring = [(u0, v0), (u1, v0), (u1, v1), (u0, v1), (u0, v1 - 19), (9.0, v1 - 19), (9.0, 8.0), (u0, 8.0), (u0, -11.0), (9.0, -11.0), (9.0, v0 + 19), (u0, v0 + 19)]
    top = 22.5
    mass(p, ring, 3.4, 6, 3.05, 19, top - 0.6)
    lid(p.b, ring, top - 0.65, color=(206, 208, 204), mat=MATTE)
    for a, b in ((8.0, v1 - 19), (v0 + 19, -11.0)):
        court = rect(u0, a, 9.0, b)
        lid(p.b, court, 3.5, color=(188, 184, 174), mat=CONCRETE)
        f = p.face((u0, b), (u0, a))
        f.wall(0, f.L, -8.0, 3.5, 0.0, **brick(120, 72, 58))
        railing(p.d, [(*q, 3.5) for q in ((u0 + 0.1, a), (u0 + 0.1, b))], 1.1, 1.8, "glass", (150, 154, 156), METAL)
    pool = rect(-14.0, 12.5, 0.0, 20.0)
    lid(p.b, pool, 3.62, color=(70, 186, 196), mat=POOL, light=0.0035, prog=WITH_POWER)
    for c, a, b in (((u0, v1), (1, 0), (0, -1)), ((u0, v0), (1, 0), (0, 1))):
        corner_balconies(p, c, a, b, 5, 3.05, 6.45)
    for u, v in [(u, v) for v in (v1 - 9.5, -1.5, v0 + 9.5) for u in np.arange(-22, 24, 4.6)] + [(18.5, v) for v in np.arange(-40, 40, 4.6)]:
        p.d.box(up((u, v), top - 0.3), (1.9, 0.8, 0.9), skip=("-y",), color=(108, 106, 102), mat=METAL)
    p.place(ring, top)
