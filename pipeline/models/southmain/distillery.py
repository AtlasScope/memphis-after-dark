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
    for ring, h, street in ((a, top, True), (b, 6.0, True), (c, 5.4, False)):
        for f in p.faces(ring):
            east, west = f.t[1] > 0.9, f.t[1] < -0.9
            n = max(2, int(round(f.L / 4.8)))
            w = f.L / n
            wall = GREY if ring is not c else brick(120, 72, 58)
            tall = h - 1.9
            f.win(0, f.L, 0.9, 0.9 + tall, 1, n, dict(w=w - 1.0, h=tall - 0.1, mull=((w - 1.0) / 4, 0.92), recess=0.25, level=0.09 if east else 0.05) | pane, **wall)
            f.wall(0, f.L, -4.5, 0.9, 0.0, **wall)
            f.wall(0, f.L, 0.9 + tall, h + 0.5, 0.0, **wall)
            f.blocks([(max(0, w * k - 0.42), min(f.L, w * k + 0.42), -3.0, 0.9 + tall + 0.25) for k in range(n + 1)], 0.1, faces="flrt", **(conc if ring is a else wall))
            f.blocks([(0, f.L, h + 0.5, h + 0.65)], 0.1, -0.3, faces="flrtb", **LIME)
            f.blocks([(0, f.L, 0.9 + tall + 0.25, 0.9 + tall + 0.5)], 0.14, faces="flrtb", **LIME)
        roof(p.b, ring, h, h + 0.55, 0.3, (186, 190, 190), GREY, LIME)
    # Black shop front on Front Street with the name over it.
    f = p.face((26.55, -14.0), (26.55, 13.1))
    opened(f, [(9.0, 19.0, -3, 3.6)], -2.0, 4.6, 0.0, s0=8.2, s1=19.8, out=0.14, **DARK)
    shopfront(f, 9.0, 19.0, 3.6, [("g", 2), ("D", 1.4), ("g", 2)], depth=0.2, transom=0.9, lights=8, frame=DARK["color"], use=SHOP, level=0.16, blinds=0.0, out=0.12)
    f.blocks([(8.2, 19.8, 4.6, 4.75)], 0.3, faces="flrtb", **DARK)
    f.text("OLD DOMINICK DISTILLERY", 14.0, 3.85, 0.42, 0.16, "alfa-slab-one", wide=9.4, color=(218, 214, 204), mat=PAINT, light=0.06, prog=WITH_LAMPS, depth=0.04, curve=3)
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


def sign(p, top):
    """Red script and a speckled rooster on a steel lattice, facing north over the deck; the bird stands at the river end."""
    a, c = np.array(p.local(175.6, -730.0)), np.array(p.local(163.6, -722.3))
    # From the deck the script runs from the street (left) to the river (right).
    f = p.face(a, c)
    steel = paint(128, 132, 136)
    y0, L = top + 0.05, f.L
    for w in (0.0, -1.2):
        for h in (1.2, 3.0, 4.6):
            p.b.beam(f.at(0.2, y0 + h, w), f.at(L - 0.2, y0 + h, w), 0.1, 0.1, **steel)
        for s in np.linspace(0.2, L - 0.2, 6):
            p.b.beam(f.at(s, y0, w * 1.5), f.at(s, y0 + 4.8, w), 0.12, 0.12, **steel)
        for s0, s1 in zip(np.linspace(0.2, L - 0.2, 6), np.linspace(0.2, L - 0.2, 6)[1:]):
            p.d.beam(f.at(s0, y0 + 0.2, w), f.at(s1, y0 + 3.0, w), 0.06, 0.06, **steel)
            p.d.beam(f.at(s1, y0 + 0.2, w), f.at(s0, y0 + 3.0, w), 0.06, 0.06, **steel)
    for s in np.linspace(0.2, L - 0.2, 6):
        for h in (1.2, 3.0, 4.6):
            p.b.beam(f.at(s, y0 + h, 0.0), f.at(s, y0 + h, -1.2), 0.07, 0.07, **steel)
    red, white = dict(color=(186, 26, 34), mat=PAINT), dict(color=(228, 226, 220), mat=PAINT)
    m = 4.9
    back = p.face(c, a)
    for g, x in ((f, m),):
        g.text("Dominick", x, y0 + 2.2, 2.5, 0.35, "kaushan-script", wide=9.4, depth=0.2, curve=2, light=0.5, prog=WITH_POWER, **red)
        g.text("Dominick", x, y0 + 2.2, 2.5, 0.2, "kaushan-script", wide=9.4, fine=True, depth=0.12, curve=3, line=0.1, light=0.35, prog=WITH_POWER, **white)
        g.text("OLD", x - 1.6, y0 + 4.95, 0.5, 0.3, "league-gothic", spacing=0.2, depth=0.1, light=0.7, prog=WITH_POWER, **white)
        g.text("DISTILLERY", x + 1.7, y0 + 1.45, 0.5, 0.3, "league-gothic", spacing=0.2, depth=0.1, light=0.7, prog=WITH_POWER, **white)
    rooster(p, f, L - 2.3, y0 + 1.3)


def rooster(p, f, s, y):
    """The bird, drawn as flat plates: tail, body, breast and neck in black with white speckles, red comb and wattle."""
    bird = shapely.union_all([
        shapely.affinity.rotate(shapely.affinity.scale(shapely.Point(s, y + 2.0).buffer(1.0, 12), 1.45, 1.0), 18),
        poly([(s + 0.2, y + 2.3), (s + 1.35, y + 2.2), (s + 1.62, y + 3.6), (s + 1.45, y + 4.35), (s + 1.0, y + 4.3), (s + 0.75, y + 3.5)]),
        shapely.Point(s + 1.3, y + 4.25).buffer(0.36, 8),
        *[poly([(s - 0.7, y + 2.2), (s - 1.0 - 0.32 * k, y + 4.3 - 0.52 * k), (s - 1.55 - 0.3 * k, y + 4.35 - 0.6 * k), (s - 2.0 - 0.12 * k, y + 3.6 - 0.66 * k), (s - 0.9, y + 1.9)]).buffer(0.08) for k in range(4)]]).buffer(0.06, 3).buffer(-0.06, 3).simplify(0.015)
    legs = shapely.union_all([box(s - 0.15, y - 0.1, s - 0.02, y + 1.2), box(s + 0.45, y - 0.1, s + 0.58, y + 1.2), box(s - 0.35, y - 0.12, s + 0.2, y), box(s + 0.25, y - 0.12, s + 0.8, y)])
    comb = shapely.union_all([shapely.Point(s + 1.05 + 0.2 * k, y + 4.62 + 0.09 * np.sin(k)).buffer(0.17, 5) for k in range(4)])
    wattle = shapely.affinity.scale(shapely.Point(s + 1.52, y + 3.85).buffer(0.17, 6), 0.8, 1.6)
    beak = poly([(s + 1.6, y + 4.32), (s + 1.95, y + 4.18), (s + 1.6, y + 4.08)])
    glow = dict(light=0.12, prog=WITH_POWER)
    f.sheet(bird.buffer(0.07, 2).simplify(0.02), 0.3, 0.15, **(paint(214, 212, 206) | glow))
    f.sheet(bird, 0.38, 0.3, **paint(30, 30, 31))
    f.sheet(legs, 0.34, 0.2, **(paint(206, 170, 60) | glow))
    f.sheet(comb.union(wattle), 0.42, 0.25, **(paint(196, 28, 34) | dict(light=0.4, prog=WITH_POWER)))
    f.sheet(beak, 0.4, 0.3, **(paint(222, 178, 60) | glow))
    x0, y0, x1, y1 = bird.bounds
    dots = [shapely.affinity.rotate(shapely.affinity.scale(shapely.Point(x + 0.15 * (dice(i, j) - 0.5), z + 0.12 * (dice(j, i, 3) - 0.5)).buffer(0.075, 3), 1.7, 0.75), 30 * dice(i, j, 7)) for i, x in enumerate(np.arange(x0, x1, 0.27)) for j, z in enumerate(np.arange(y0, y1, 0.2))]
    inner = bird.buffer(-0.07)
    f.sheet(shapely.union_all([q for q in dots if inner.contains(q)]), 0.39, 0.39, fine=True, **(paint(232, 230, 224) | dict(light=0.35, prog=WITH_POWER)))
    f.sheet(shapely.Point(s + 1.36, y + 4.3).buffer(0.07, 6), 0.41, 0.39, **paint(226, 178, 50))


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
    glass(f, 3.85, 4.55, y + 1.3, y + 1.85, 0.1, 2, 1, (222, 200, 46), use=SHOP, level=0.12, fine=True)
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
    deck = rect(u0, v0, 9.4, v1)
    for a, b in ((8.0, v1 - 19), (v0 + 19, -11.0)):
        court = rect(u0, a, 9.0, b)
        lid(p.b, court, 3.5, color=(188, 184, 174), mat=CONCRETE)
        f = p.face((u0, b), (u0, a))
        f.wall(0, f.L, -8.0, 3.5, 0.0, **brick(120, 72, 58))
        railing(p.d, [(*q, 3.5) for q in ((u0 + 0.1, a), (u0 + 0.1, b))], 1.1, 1.8, "glass", (150, 154, 156), METAL)
    pool = rect(-14.0, 12.5, 0.0, 20.0)
    lid(p.b, pool, 3.62, color=(70, 186, 196), mat=POOL, light=0.03, prog=WITH_POWER)
    for c, a, b in (((u0, v1), (1, 0), (0, -1)), ((u0, v0), (1, 0), (0, 1))):
        corner_balconies(p, c, a, b, 5, 3.05, 6.45)
    for i, (u, v) in enumerate([(u, v) for v in (v1 - 9.5, -1.5, v0 + 9.5) for u in np.arange(-22, 24, 4.6)] + [(18.5, v) for v in np.arange(-40, 40, 4.6)]):
        p.d.box(up((u, v), top - 0.3), (1.9, 0.8, 0.9), skip=("-y",), color=(108, 106, 102), mat=METAL)
    p.place(ring, top)
