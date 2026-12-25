"""The signs of Beale Street from Second to B.B. King Boulevard.

Words, places and sizes come from signs.json. Letters are set in open typefaces close to the originals and pictures are
redrawn plainly: they are here so that people know where they stand, not as copies of anyone's artwork.
"""
import json

import numpy as np
import shapely
from shapely import affinity

import kit
from kit import HERE, rect
from mesh_format import METAL, PAINT
from neon import CLIMB, FLICKER, SPELL, STEADY, SWAP, TWINKLE, Sign, along, blade, circle, flat_sign, hangers, smoothed

LIST = {r["id"]: r for r in json.loads((HERE / "signs.json").read_text())}
CREAM = (232, 224, 200)
STEEL = (34, 35, 37)


def spot(fr, key, margin=0.25):
    """How far along a front a sign of the list hangs, in any case on its own house."""
    r = LIST[key]
    p = np.array([r["e"], r["n"]]) - fr.block.origin
    return min(max(float((p - fr.a) @ fr.t), margin), fr.length - margin)


def hung(g, fr, key, w, h, s=None, **kw):
    """A blade where the list puts it, as large as it was measured and as far from the wall; drawn on a plan of w by h.

    Returns its place on the front, its gap to the wall and its two faces.
    """
    r = LIST[key]
    s = spot(fr, key) if s is None else s
    middle = float((np.array([r["e"], r["n"]]) - fr.block.origin - fr.a) @ fr.o)
    gap = max(middle - r["w"] / 2, 0.12)
    return s, gap, blade(g, fr, s, r["y0"], w, h, gap=gap, size=(r["w"], r["y1"] - r["y0"]), **kw)


def held(fr, key, s, gap, arms, **kw):
    """The steel that carries it; arms: heights as shares of the sign's own height."""
    r = LIST[key]
    hangers(fr, s, r["y0"], r["w"], r["y1"] - r["y0"], gap=gap, arms=arms, **kw)


def disc(x, y, r, n=40, ry=None):
    return shapely.Polygon(circle(x, y, r, n, ry=ry))


def rim(shape, w):
    return shape.difference(shape.buffer(-w, join_style="mitre"))


def edge(F, shape, inset, color, d=0.045, prog=STEADY, phase=0, r=0.0075):
    """A tube that follows the edge of a board."""
    g = shape.buffer(-inset, join_style="round")
    for q in getattr(g, "geoms", [g]):
        F.line(np.asarray(q.exterior.simplify(0.002).coords)[:-1], color, r, d, prog, phase, closed=True)


def mirror(F, w):
    """Shapes drawn with u counted from the wall, turned round for the face whose readers have the wall on their right."""
    return (lambda q: q) if F.wall_left else (lambda q: affinity.scale(q, -1, 1, origin=(w / 2, 0)))


def hook(fr, s, y, out, drop=0.0, at=(0.18, 0.85)):
    """A board that hangs from a steel pipe."""
    kw = {"color": (62, 56, 50), "mat": PAINT}
    fr.rod(fr.f, [(s, y, 0.0), (s, y, out)], 0.035, sides=8, **kw)
    fr.box(fr.f, s - 0.12, s + 0.12, y - 0.12, y + 0.12, 0.0, 0.02, **kw)
    if drop:
        for u in at:
            fr.beam(fr.f, (s, y, out * u), (s, y - drop, out * u), 0.05, 0.03, **kw)
    for k in (-1, 1):
        fr.rod(fr.f, [(s, y, out * 0.94), (s + k * min(out * 0.5, 1.4), y + 0.75, 0.02)], 0.006, sides=3, color=(110, 110, 108), mat=METAL)


# Blues City Cafe ---------------------------------------------------------------------
def fork(F, x, y, tall, lean, d, gas="red", deep=0.0):
    """A dinner fork as tall as a man, bent from tubes, that stands on a board; deep: its handle shows so far below y - deep."""
    turn = lambda p: affinity.rotate(shapely.LineString(p), lean, origin=(x, y))
    put = lambda p, r=0.0085: F.line(np.asarray(turn(p).coords), gas, d=d, r=r)
    q = 0.36 * tall  # height of the shoulder
    for k in (-1.5, -0.5, 0.5, 1.5):
        c = x + 0.115 * k
        top = y + tall - 0.03 * (abs(k) > 1)
        put([(c - 0.024, y + q + 0.02), (c - 0.024, top - 0.03), (c, top), (c + 0.024, top - 0.03), (c + 0.024, y + q + 0.02)])
    for e in (-1, 1):
        put(smoothed([(x + e * 0.21, y + q + 0.02), (x + e * 0.2, y + q * 0.66), (x + e * 0.055, y + q * 0.42), (x + e * 0.04, y + 0.02)], 2))
        put(smoothed([(x + e * 0.12, y + q + 0.02), (x + e * 0.11, y + q * 0.8), (x + e * 0.018, y + q * 0.52), (x + e * 0.014, y + 0.02)], 2), 0.007)
    for a, b in (((x - 0.2, y + q + 0.03), (x + 0.2, y + q + 0.03)), ((x - 0.2, y + tall * 0.74), (x + 0.2, y + tall * 0.74)), ((x, y), (x, y + q))):
        a, b = np.asarray(turn([a, b]).coords)
        F.f.tube([F.local(*a, d - 0.03), F.local(*b, d - 0.03)], 0.011, sides=4, caps=False, color=(168, 170, 170), mat=METAL)


def handles(F, xs, y, d, gas="red", deep=0.5):
    for x in xs:
        for k, r in ((1.0, 0.0085), (0.6, 0.007)):
            F.line(smoothed([(x - 0.13 * k, y + 0.02), (x - 0.15 * k, y - deep * 0.62 * k), (x - 0.07 * k, y - deep * k), (x + 0.07 * k, y - deep * k), (x + 0.15 * k, y - deep * 0.62 * k), (x + 0.13 * k, y + 0.02)], 2), gas, d=d, r=r)


def blues_city(fr, key):
    g = Sign(key, "blues-city-cafe")
    g.wall = 1.8  # and here it glows
    w, h, low, top = 1.9, 4.3, 0.6, 2.55
    c = w / 2
    s, gap, faces = hung(g, fr, key, w, h, thick=0.32, board=rect(0, low, w, top), color=(30, 42, 40), edge=(30, 34, 34))
    red = (188, 34, 38)
    # In the photograph of 2016 board and forks burn out to yellow, much as clear neon does on film.
    for F in faces:
        F.glow = 3.0
        full = rect(0, low, w, top)
        F.paint(full.buffer(-0.045, join_style="mitre"), (138, 138, 134), 0.004)
        blocks = [rect(x, y, x + 0.12, y + 0.055) for x in np.arange(0.16, w - 0.2, 0.24) for y in (low + 0.055, top - 0.11)] + [rect(x, y, x + 0.055, y + 0.12) for y in np.arange(low + 0.16, top - 0.2, 0.24) for x in (0.055, w - 0.11)]
        F.paint(blocks, (168, 74, 80), 0.007, fine=True)
        F.paint(full.buffer(-0.12, join_style="mitre"), (238, 230, 212), 0.009)
        for words, y in (("BLUES", 1.69), ("CAFE", 0.77)):
            t = F.text(words, c, y, 0.69, "rokkitt", red, width=1.5, weight=800, d=0.014)
            F.outline(t, "orange", inset=0.004, d=0.055, r=0.0085)
        o = disc(c, 1.575, 0.43, ry=0.115)
        F.paint(o, (24, 108, 62), 0.018)
        F.text("CITY", c, 1.525, 0.1, "bowlby-one", CREAM, d=0.022, width=0.46, fine=True)
        F.line(circle(c, 1.575, 0.415, 44, ry=0.1), "green", d=0.06, closed=True)
        F.script("CITY", c, 1.527, 0.095, "bowlby-one", "mint", r=0.005, d=0.05, width=0.44)
    F = faces[0]
    for x, lean in ((0.46, 19), (c, 1), (w - 0.46, -21)):
        fork(F, x, top, h - top, lean, -0.16, "orange")
    handles(F, (0.45, c, w - 0.45), low, -0.16, "orange")
    held(fr, key, s, gap, (0.2, 0.54))
    return g


def corner_cafe(fr, key="bcc_corner_cafe"):
    """The black cabinet high on the wall in Second Street, with forks of its own."""
    g = Sign(key, "blues-city-cafe")
    r = LIST[key]
    w, h = r["w"], 1.08
    s = spot(fr, key, 1.1)
    end = [(w - 0.34 + 0.34 * np.cos(a), h / 2 + h / 2 * np.sin(a)) for a in np.linspace(np.pi / 2, -np.pi / 2, 12)]
    F = flat_sign(g, fr, s - w / 2, r["y0"], w, h, out=r["out"], thick=0.5, board=shapely.Polygon([(0, 0), (0, h), *end]), color=(26, 20, 22), edge=(34, 30, 34))
    for k in range(4):  # speed lines round the end
        y = 0.24 + 0.17 * k
        F.paint(rect(w - 0.42 + 0.03 * abs(k - 1.5), y, w - 0.05 - 0.05 * abs(k - 1.5), y + 0.06), ((70, 128, 140), (96, 76, 140))[k % 2], 0.004)
    t = F.text("CAFE", 0.78, 0.29, 0.5, "bowlby-one", (176, 40, 36), width=1.24)
    F.outline(t, "red", inset=0.0, r=0.0085)
    F.outline(t, "orange", inset=0.034, least=0.35)
    for y, e in ((h - 0.08, 1), (0.08, -1)):
        for k, c in enumerate(("lilac", "clear")):
            v = y - e * 0.055 * k
            F.line(smoothed([(0.05, v), (w - 0.36, v), (w - 0.14, v - e * 0.05), (w - 0.03, v - e * 0.2)], 2), c, r=0.0085)
    for x, lean in ((0.5, 9), (0.95, 0), (1.4, -9)):
        fork(F, x, h, r["y1"] - r["y0"] - h, lean, -0.25)
    handles(F, (0.55, 0.95, 1.35), 0.0, -0.25, deep=0.38)
    for x in (0.3, w - 0.5):
        for y in (0.2, 0.85):
            fr.beam(fr.f, (s - w / 2 + x, r["y0"] + y, 0.0), (s - w / 2 + x, r["y0"] + y, 0.12), 0.06, 0.06, color=STEEL, mat=PAINT)
    return g


def bar(fr, key="bar_neon"):
    g = Sign(key, "blues-city-cafe", "dusk")
    w, h = 0.8, 1.4
    board = rect(0, 0.58, w, 1.02).buffer(-0.03).buffer(0.03)
    s, gap, faces = hung(g, fr, key, w, h, thick=0.16, board=board, color=(26, 24, 34), edge=(60, 62, 66))
    faces[1].share = None
    for F in faces:
        t = F.text("BAR", w / 2, 0.69, 0.22, "archivo-black", (150, 40, 44), width=0.56)
        F.outline(t, "red", inset=0.006, r=0.007)
        for y in (0.615, 0.65, 0.95, 0.985):
            F.line([(0.05, y), (w - 0.05, y)], "blue")
        # A note above, a cocktail glass below
        x = F.u(0.52)
        F.line([(x - 0.05, 1.07), (x - 0.05, 1.36), (x + 0.05, 1.3), (x + 0.1, 1.2)], "clear", d=-0.06)
        F.line(circle(x - 0.1, 1.08, 0.055, 16, ry=0.04), "clear", d=-0.06, closed=True)
        x = F.u(0.4)
        F.line([(x - 0.2, 0.48), (x, 0.26), (x + 0.2, 0.48)], "yellow", d=-0.06, closed=True)
        F.line([(x, 0.26), (x, 0.06), (x - 0.12, 0.02), (x + 0.12, 0.02)], "yellow", d=-0.06)
        F.line(circle(x + 0.04, 0.4, 0.03, 10), "green", d=-0.05, closed=True)
    held(fr, key, s, gap, (0.56,), guys=False)
    return g


def bandbox(fr, key="bandbox"):
    """Theatre marquee of the band box: white letter board, a chain of pink diamonds round it, lamps that run along its edge."""
    g = Sign(key, "blues-city-band-box")
    w, h = 2.9, 1.8
    s, gap, faces = hung(g, fr, key, w, h, thick=0.44, color=(150, 30, 42), edge=(90, 24, 34))
    faces[1].share = None
    for F in faces:
        m = mirror(F, w)
        x = F.u(1.38)
        F.paint(m(rect(0.08, 1.45, 2.62, 1.75)), (24, 30, 74), 0.004)
        F.text("BLUES CITY BAND BOX", x, 1.51, 0.18, "limelight", (150, 182, 226), width=2.36, d=0.008)
        F.script("BLUES CITY BAND BOX", x, 1.51, 0.18, "limelight", "sky", width=2.36, r=0.0065)
        box = rect(0.34, 0.33, 2.42, 1.25)
        F.paint(m(box.buffer(0.03, join_style="mitre")), (40, 34, 60), 0.004)
        F.paint(m(box), (234, 240, 236), 0.008)
        F.panel(m(box), (236, 250, 248), 0.11, d=0.014)
        for k, (words, cap) in enumerate((("LIVE MUSIC", 0.15), ("7 NIGHTS A WEEK", 0.15), ("THE BEALE STREET BAND", 0.13), ("PUT SOME SOUTH IN YOUR MOUTH", 0.115))):
            F.text(words, x, 1.05 - 0.215 * k, cap, "oswald", (20, 18, 22), d=0.026, weight=700, width=min(1.94, len(words) * cap * 0.62), glow=False)
        # Two strands that cross each other all round the board
        for sign_ in (1, -1):
            for y in (0.2, 1.36):
                n = 14
                F.line([(F.u(0.2 + 2.36 * k / n), y + 0.062 * sign_ * (-1) ** k) for k in range(n + 1)], "magenta", prog=SWAP, phase=(sign_ + 1) // 2, r=0.0085)
            for x0 in (0.2, 2.56):
                n = 7
                F.line([(F.u(x0 + 0.062 * sign_ * (-1) ** k), 0.2 + 1.16 * k / n) for k in range(n + 1)], "magenta", prog=SWAP, phase=(sign_ + 1) // 2, r=0.0085)
        F.line([(F.u(2.79), 0.08), (F.u(2.79), 1.72)], "red", r=0.01)
        F.line([(F.u(2.71), 0.1), (F.u(2.71), 1.7)], "violet", r=0.01)
        F.bulbs([(F.u(q[0]), q[1]) for q in along([(0.05, 1.775), (0.05, 0.045), (2.865, 0.045), (2.865, 1.775)], 0.135)], r=0.028)
    held(fr, key, s, gap, (0.06, 0.94), stay=1.6)
    return g


def general_store(fr, key="bcgs"):
    g = Sign(key, "blues-city-general-store")
    w, h = 1.95, 2.34
    towers = [(0.42, 0.62, 1.86), (0.70, 1.02, 2.08), (1.08, 1.30, 1.74), (1.36, 1.66, 1.96)]
    sky = shapely.union_all([rect(a, 0.7, b, t) for a, b, t in towers])
    board = shapely.union_all([rect(0.36, 0, 1.80, 0.86), rect(0.12, 0.62, w, 1.42), disc(0.26, 1.18, 0.24), disc(0.26, 0.8, 0.27), sky])
    s, gap, faces = hung(g, fr, key, w, h, thick=0.28, board=board, color=(22, 30, 62), edge=(26, 28, 40))
    faces[1].share = None
    for F in faces:
        m = mirror(F, w)
        F.paint(m(rect(0.36, 0, 1.80, 0.56)), (96, 20, 30), 0.004)
        F.paint(m(rect(0.36, 0.56, 1.80, 0.84)), (60, 18, 28), 0.004)
        F.paint([m(q) for q in [disc(0.26, 1.18, 0.2), disc(0.26, 0.8, 0.23), rect(0.2, 1.3, 0.3, 1.42)]], (24, 72, 100), 0.004)
        F.paint(m(sky.difference(rect(0, 0, w, 1.42))), (18, 54, 70), 0.004)
        rng = np.random.default_rng(5)
        lit = [rect(x, y, x + 0.045, y + 0.07) for a, b, t in towers for x in np.arange(a + 0.04, b - 0.06, 0.085) for y in np.arange(1.47, t - 0.1, 0.125) if rng.random() < 0.55]
        F.paint([m(q) for q in lit], (240, 190, 70), 0.008, fine=True)
        F.panel(shapely.union_all([m(q) for q in lit]), (255, 196, 70), 0.05, d=0.012)
        t = F.text("BLUES", w / 2 + 0.03, 0.88, 0.5, "anton", (70, 104, 190), width=1.55)
        F.outline(t, "blue", inset=-0.012, r=0.0095)
        F.outline(t, "sky", inset=0.03, least=0.3)
        t = F.text("CITY", w / 2 + 0.05, 0.605, 0.2, "alfa-slab-one", (150, 44, 26), width=1.04, d=0.01)
        F.outline(t, "red", inset=0.0, d=0.045)
        for words, y, wide in (("GENERAL", 0.31, 1.16), ("STORE", 0.085, 0.84)):
            t = F.text(words, w / 2 + 0.11 * (1 if F.wall_left else -1), y, 0.165, "alfa-slab-one", (232, 228, 220), width=wide)
            F.panel(shapely.union_all(t), (240, 244, 255), 0.03, d=0.017)
        # The guitar that is the B: body, neck and head
        F.line([(F.u(x), y) for x, y in smoothed([(0.42, 1.36), (0.24, 1.44), (0.03, 1.3), (0.06, 1.05), (0.0, 0.84), (0.1, 0.56), (0.36, 0.55)], 2)], "pool", r=0.009)
        F.paint(m(rect(0.2, 1.42, 0.3, 2.06)), (190, 60, 90), 0.0, thick=0.05)
        F.paint(m(shapely.Polygon([(0.16, 2.06), (0.34, 2.06), (0.36, 2.3), (0.2, 2.34)])), (214, 160, 60), 0.0, thick=0.05)
        for x in (0.215, 0.285):
            F.line([(F.u(x), 1.42), (F.u(x), 2.05)], "pink")
        F.line([(F.u(x), y) for x, y in smoothed([(0.17, 2.07), (0.17, 2.32), (0.36, 2.28), (0.33, 2.07)], 1)], "gold", closed=True)
    held(fr, key, s, gap, (0.2, 0.55))
    return g


def heart(fr, key="bealest_heart"):
    g = Sign(key, "beale-sweets", "dusk")
    w, h = 1.2, 1.7
    pick = shapely.Polygon(smoothed([(0.6, 0.0), (0.05, 0.85), (0.0, 1.35), (0.25, 1.6), (0.95, 1.6), (1.2, 1.35), (1.15, 0.85)], 3, True))
    s, gap, faces = hung(g, fr, key, w, h, thick=0.24, board=pick, color=(26, 24, 26), edge=(22, 20, 22))
    for F in faces:
        F.paint(F.board.buffer(-0.13), (228, 214, 184), 0.006)
        F.text("BEALE", 0.6, 0.98, 0.28, "bevan", (120, 28, 30), width=0.78, d=0.012)
        F.text("STREET", 0.6, 0.68, 0.18, "bevan", (120, 28, 30), width=0.66, d=0.012)
        F.bulbs(along(np.asarray(F.board.buffer(-0.065).exterior.coords)[:-1], 0.13, True), r=0.026)
        F.line([(0.3, 1.64), (0.9, 1.64)], "pink", d=-0.06)
        F.line([(0.34, 1.69), (0.86, 1.69)], "pink", d=-0.06)
    held(fr, key, s, gap, (0.82,))
    return g


def sweets(fr, key="sweets"):
    g = Sign(key, "beale-sweets")
    w, h = 1.9, 1.25
    s, gap, faces = hung(g, fr, key, w, h, thick=0.22, color=(18, 18, 22), edge=(40, 42, 44))
    for F in faces:
        o = disc(w / 2, h / 2 + 0.03, 0.82, 56, ry=0.46)
        F.paint(o, (120, 24, 52), 0.004)
        F.paint(o.buffer(-0.06), (18, 18, 22), 0.007)
        for d_, c in ((0.0, "pink"), (0.045, "red")):
            F.line(circle(w / 2, h / 2 + 0.03, 0.82 - d_, 56, ry=0.46 - d_), c, closed=True)
        F.text("Beale", w / 2 - 0.16, 0.72, 0.24, "pacifico", (90, 190, 190), d=0.012)
        F.text("Sweets", w / 2 + 0.1, 0.4, 0.26, "pacifico", (90, 190, 190), d=0.012)
        F.script("Beale", w / 2 - 0.16, 0.72, 0.24, "pacifico", "aqua")
        F.script("Sweets", w / 2 + 0.1, 0.4, 0.26, "pacifico", "aqua")
        F.text("SUGAR SHACK", w / 2, 0.06, 0.1, "anton", (226, 220, 210), width=1.0, d=0.012)
        for x, y, a, b in ((0.0, 0.0, 1, 1), (w, 0.0, -1, 1), (0.0, h, 1, -1), (w, h, -1, -1)):
            F.line(smoothed([(x + a * 0.05, y + b * 0.42), (x + a * 0.05, y + b * 0.08), (x + a * 0.1, y + b * 0.05), (x + a * 0.42, y + b * 0.05), (x + a * 0.36, y + b * 0.14), (x + a * 0.26, y + b * 0.12)], 1), "aqua", r=0.006)
    held(fr, key, s, gap, (0.9,))
    return g


def kings_palace(fr, key="kings_palace"):
    """Stepped steel box on a pipe; bare red tubes over worn lettering, and an unlit plank below."""
    g = Sign(key, "kings-palace-cafe")
    w, h = 2.4, 1.9
    c = w / 2
    top = shapely.Polygon([(0, 1.42), (w, 1.42), (w, 1.76), (w - 0.12, 1.86), (0.12, 1.86), (0, 1.76)])
    low = rect(0.58, 0.98, w - 0.58, 1.44)
    ears = [shapely.Polygon([(x, 1.43), *[(x + e * 0.3 * np.cos(a), 1.43 - 0.36 * np.sin(a)) for a in np.linspace(0, np.pi / 2, 10)]]) for x, e in ((0.58, -1), (w - 0.58, 1))]
    s, gap, faces = hung(g, fr, key, w, h, thick=0.26, board=shapely.union_all([top, low, *ears]), color=(92, 58, 42), edge=(78, 52, 40))
    for F in faces:
        F.paint([top.buffer(-0.05, join_style="mitre"), low.buffer(-0.05, join_style="mitre")], (36, 28, 26), 0.004)
        for x, e in ((0.58, -1), (w - 0.58, 1)):
            for r0, col in ((0.26, (110, 48, 36)), (0.17, (150, 140, 124)), (0.09, (110, 48, 36))):
                F.paint(shapely.Polygon([(x, 1.41), *[(x + e * r0 * np.cos(a), 1.41 - r0 * 1.2 * np.sin(a)) for a in np.linspace(0, np.pi / 2, 9)]]), col, 0.004 + (0.3 - r0) * 0.02)
        F.text("KING'S PALACE", c, 1.5, 0.28, "anton", (104, 96, 90), width=2.12)
        F.text("CAFE", c, 1.06, 0.31, "anton", (104, 96, 90), width=0.92)
        F.script("KING'S PALACE", c, 1.5, 0.28, "league-gothic", "red", width=2.12, r=0.009)
        F.script("CAFE", c, 1.06, 0.31, "league-gothic", "red", width=0.9, r=0.009, prog=FLICKER, phase=3)
        F.paint(rect(0.42, 0.0, w - 0.42, 0.34), (186, 184, 174), -0.1, thick=0.05)
        F.text("AIR CONDITIONED", c, 0.09, 0.17, "bebas-neue", (84, 100, 112), width=1.32, d=-0.094)
    F = faces[0]
    for x in (0.7, w - 0.7):
        F.f.tube([F.local(x, 0.34, -0.13), F.local(x, 0.98, -0.13)], 0.012, sides=4, caps=False, color=(70, 60, 52), mat=METAL)
    r = LIST[key]
    hook(fr, s, r["y1"] + 0.12, gap + r["w"] + 0.1, drop=0.16, at=(0.36, 0.88))
    return g


def absinthe(fr, s, key="absinthe"):
    """Eight letters one below the other on the wall beside the door to the stairs."""
    g = Sign(key, "absinthe-room")
    r = LIST[key]
    F = flat_sign(g, fr, s - 0.17, r["y0"] - 0.06, 0.34, 1.76, out=0.05, thick=0.04, color=(20, 34, 28), edge=(30, 40, 36))
    for k, ch in enumerate("ABSINTHE"):
        t = F.text(ch, 0.17, 1.55 - 0.205 * k, 0.15, "limelight", (120, 176, 124), d=0.006, width=0.14 if ch != "I" else 0.05)
        F.outline(t, "green", inset=-0.004, r=0.005, d=0.035)
    return g


def tap_room(fr, key="taproom"):
    """A mug of beer. Only TAP ROOM is glass, the rest is paint."""
    g = Sign(key, "tap-room", "dusk")
    w, h = 1.3, 1.65
    foam = shapely.union_all([disc(0.2 + 0.16 * k, 1.44 + 0.05 * np.sin(k * 2.1), 0.15) for k in range(5)])
    mug = shapely.Polygon([(0.08, 0.0), (0.92, 0.0), (0.98, 1.45), (0.04, 1.45)])
    grip = rect(0.9, 0.35, 1.28, 1.22).buffer(-0.08).buffer(0.08).difference(rect(1.0, 0.5, 1.15, 1.08).buffer(-0.04).buffer(0.04))
    s, gap, faces = hung(g, fr, key, w, h, thick=0.22, board=shapely.union_all([mug, foam, grip]), color=(214, 152, 62), edge=(110, 74, 34))
    faces[1].share = None
    for F in faces:
        m = mirror(F, w)
        F.paint(m(foam.union(mug.intersection(rect(0, 1.24, 1, 1.5)))), (240, 234, 216), 0.004)
        for x in (0.24, 0.5, 0.76):
            F.paint(m(rect(x - 0.012, 0.06, x + 0.012, 1.2)), (178, 116, 40), 0.004, fine=True)
        F.text("King's", F.u(0.42), 1.03, 0.13, "yellowtail", (52, 28, 18), d=0.01)
        F.text("Palace Cafe's", F.u(0.5), 0.88, 0.105, "yellowtail", (52, 28, 18), d=0.01)
        for words, y, wide in (("TAP", 0.5, 0.5), ("ROOM", 0.17, 0.68)):
            t = F.text(words, F.u(0.5), y, 0.26, "alfa-slab-one", (178, 34, 36), d=0.01, width=wide)
            F.outline(t, "red", inset=0.0, d=0.045, r=0.0085)
    held(fr, key, s, gap, (0.3, 0.78))
    return g


def strange_cargo(fr, key="strange_cargo"):
    """A crate from which three springs of neon jump; its name is a light box."""
    g = Sign(key, "strange-cargo")
    w, h = 1.7, 2.7
    c = w / 2
    hexa = shapely.Polygon([(c, 0.0), (c + 0.55, 0.3), (c + 0.55, 1.0), (c, 1.28), (c - 0.55, 1.0), (c - 0.55, 0.3)])
    strip = rect(0, 0.44, w, 0.84)
    s, gap, faces = hung(g, fr, key, w, h, thick=0.3, board=hexa.union(strip), color=(132, 134, 134), edge=(70, 72, 74))
    faces[1].share = None
    for F in faces:
        F.paint(hexa.intersection(rect(c, 0, 2, 2)), (206, 206, 200), 0.003)
        F.paint(rect(0, 0.44, c, 0.84), (34, 36, 42), 0.006)
        F.paint(rect(c, 0.44, w, 0.84), (232, 232, 226), 0.006)
        F.panel(rect(c + 0.01, 0.45, w - 0.27, 0.83), (206, 224, 255), 0.03, d=0.0075)
        t = F.text("STRANGE", c - 0.04, 0.52, 0.24, "anton", (226, 226, 222), align="right", width=0.78, d=0.01)
        F.panel(shapely.union_all(t), (206, 224, 255), 0.03, d=0.012)
        F.text("CARGO", c + 0.04, 0.52, 0.24, "anton", (34, 36, 42), align="left", width=0.54, d=0.02)
        F.text("GREAT  GIFTS", c, 0.26, 0.08, "archivo-black", (40, 42, 46), d=0.01, fine=True)
        stripes = [shapely.Polygon([(w - 0.26 + 0.09 * k, 0.44), (w - 0.21 + 0.09 * k, 0.44), (w - 0.15 + 0.09 * k, 0.84), (w - 0.2 + 0.09 * k, 0.84)]).intersection(rect(w - 0.26, 0.44, w, 0.84)) for k in range(-1, 3)]
        F.paint(stripes, (236, 190, 30), 0.012, fine=True)
        # From the wall outwards: green, violet, red
        for u, col, name, t in ((0.42, (122, 200, 62), "green", 13), (c, (194, 184, 208), "lilac", 0), (w - 0.42, (206, 84, 56), "red", -13)):
            z = [(u + 0.15 * (-1) ** k, 1.08 + 0.2 * k) for k in range(8)]
            z = affinity.rotate(shapely.LineString(z), t, origin=(u, 1.0))
            z = shapely.LineString([(F.u(x), y) for x, y in z.coords])
            F.paint(z.buffer(0.045, cap_style="flat", join_style="mitre"), col, -0.1, thick=0.06)
            F.line(np.asarray(z.coords), name, r=0.01, d=-0.05)
    held(fr, key, s, gap, (0.18, 0.4))
    return g


def blues_hall(fr, key="blueshall"):
    g = Sign(key, "blues-hall")
    w, h = 2.0, 2.0
    c = w / 2
    s, gap, faces = hung(g, fr, key, w, h, thick=0.34, board=rect(0, 0.75, w, h), color=(58, 104, 146), edge=(48, 84, 118))
    for F in faces:
        F.paint(rim(F.board, 0.03), (44, 76, 110), 0.004)
        F.paint(rect(c - 0.5, 1.8, c + 0.5, 1.95), (24, 42, 104), 0.006)
        F.text("RUM BOOGIE CAFE'S", c, 1.835, 0.085, "archivo-black", (228, 228, 222), d=0.01, width=0.88, fine=True)
        for words, y, wide in (("BLUES", 1.32, 1.6), ("HALL", 0.84, 1.24)):
            t = F.text(words, c, y, 0.4, "archivo-black", (226, 230, 230), width=wide)
            F.outline(t, "ice", inset=0.0, r=0.0085)
        F.outline([rect(c - 0.5, 1.8, c + 0.5, 1.95).buffer(0.015)], "blue", inset=0.0)
        F.paint(rect(0.25, 0.1, w - 0.25, 0.56), (228, 224, 210), -0.12, thick=0.04)
        F.text("JUKE JOINT", c, 0.2, 0.25, "alegreya-sc", (32, 52, 132), d=-0.114, weight=900, width=1.34)
    F = faces[0]
    for x in (0.5, w - 0.5):
        F.f.tube([F.local(x, 0.56, -0.15), F.local(x, 0.75, -0.15)], 0.012, sides=4, caps=False, color=(70, 72, 74), mat=METAL)
    r = LIST[key]
    y = r["y1"] + 0.14
    hook(fr, s, y, gap + r["w"] + 0.1, drop=0.14, at=(0.36, 0.92))
    fr.rod(fr.f, [(s, y, 0.45), (s - 0.25, y + 0.3, 0.45), (s - 0.5, y + 0.26, 0.45), (s - 0.55, y + 0.12, 0.45)], 0.012, sides=4, color=STEEL, mat=PAINT)
    return g


def guitar(x, y, k=1.0, waist=True):
    """Body, hole and neck of a small guitar, head upwards."""
    body = shapely.union_all([disc(x, y + 0.16 * k, 0.15 * k, 22), disc(x, y + 0.36 * k, 0.115 * k, 20)]) if waist else shapely.Polygon(smoothed([(x - 0.13 * k, y), (x + 0.13 * k, y), (x + 0.17 * k, y + 0.2 * k), (x + 0.1 * k, y + 0.3 * k), (x + 0.17 * k, y + 0.5 * k), (x + 0.03 * k, y + 0.4 * k), (x - 0.06 * k, y + 0.4 * k), (x - 0.15 * k, y + 0.47 * k), (x - 0.1 * k, y + 0.3 * k), (x - 0.17 * k, y + 0.2 * k)], 2, True))
    return body, rect(x - 0.022 * k, y + 0.38 * k, x + 0.022 * k, y + 1.02 * k), rect(x - 0.045 * k, y + 1.0 * k, x + 0.045 * k, y + 1.2 * k)


def rum_boogie(fr, key="rumboogie_big"):
    """Tall painted panel: five guitars on their hooks, the name in script and two dancers."""
    g = Sign(key, "rum-boogie-cafe")
    w, h = 2.2, 3.2
    s, gap, faces = hung(g, fr, key, w, h, thick=0.3, color=(20, 20, 20), edge=(44, 46, 50))
    for F in faces:
        for y0, y1 in ((0.0, 0.42), (h - 0.34, h)):
            F.paint(rect(0, y0, w, y1), (226, 224, 214), 0.004)
            for y in (y0 + 0.05, y1 - 0.05):
                F.paint(rect(0, y - 0.012, w, y + 0.012), (40, 40, 42), 0.006, fine=True)
        for words, x, y, cap, wide in (("RESTAURANT", w / 2, h - 0.255, 0.17, 1.7), ("RESTAURANT", 0.62, 0.12, 0.17, 0.98), ("BLUES CLUB", 1.62, 0.12, 0.17, 0.92)):
            F.text(words, x, y, cap, "league-gothic", (184, 44, 40), width=wide, d=0.01)
            F.script(words, x, y, cap, "league-gothic", "red", width=wide, r=0.0065)
        looks = [((196, 60, 72), "violet", False), ((206, 160, 122), "orange", True), ((120, 184, 214), "ice", False), ((222, 112, 140), "rose", True), ((226, 176, 60), "amber", False)]
        for k, (col, gas, round_) in enumerate(looks):
            body, neck, head = guitar(0.32 + 0.39 * k, 1.68 + 0.05 * (k % 2), 0.92, round_)
            F.paint(body, col, 0.008)
            F.paint([neck, head], (150, 104, 72), 0.012, fine=True)
            F.outline(body, "pink", inset=0.0, r=0.0065, prog=CLIMB, phase=k * 16 + 5)
            x0, y0, x1, y1 = neck.union(head).bounds
            for x in (x0 + 0.018, x1 - 0.018):
                F.line([(x, y0), (x, y1)], gas, prog=CLIMB, phase=k * 16 + 5)
        for words, x, y, cap, col, gas in (("Rum", 0.62, 1.22, 0.36, (150, 206, 226), "pool"), ("Boogie", 0.80, 0.86, 0.36, (150, 206, 226), "pool"), ("Cafe", 0.98, 0.52, 0.33, (240, 170, 160), "salmon")):
            t = F.text(words, x, y, cap, "lobster", col, d=0.008, turn=6)
            F.outline(t, gas, inset=-0.008, r=0.0065)
            for q in range(2):
                y2 = y + 0.1 + 0.07 * q
                F.line([(x - 0.18 - cap * len(words) * 0.28, y2 - 0.04), (x - 0.10 - cap * len(words) * 0.28, y2 - 0.03)], gas, r=0.006)
        # Two dancers, each in a few strokes
        for dx, col in ((0.0, "sky"), (0.3, "ice")):
            put = lambda p: F.line([(x + 1.42 + dx, y + 0.5) for x, y in smoothed(p, 2)], col, d=0.06, r=0.007)
            limbs = [[(-0.1, 0.0), (0.02, 0.3), (0.12, 0.52), (0.06, 0.78)], [(0.12, 0.5), (0.26, 0.28), (0.18, 0.02)], [(0.08, 0.74), (-0.12, 0.62), (-0.22, 0.8)], [(0.08, 0.74), (0.26, 0.86), (0.32, 1.02)]]
            for p in limbs:
                F.paint(shapely.LineString([(x + 1.42 + dx, y + 0.5) for x, y in smoothed(p, 1)]).buffer(0.05), (110, 160, 200), 0.008, fine=True)
                put(p)
            F.paint(disc(1.5 + dx, 1.39, 0.075, 14), (110, 160, 200), 0.009, fine=True)
            F.line(circle(1.5 + dx, 1.39, 0.07, 12), col, d=0.06, closed=True, r=0.006)
    held(fr, key, s, gap, (0.08, 0.92), stay=1.6)
    return g


def drum(fr, key="rumboogie_drum"):
    """Round drum on the wedge that carries it."""
    g = Sign(key, "rum-boogie-cafe")
    w, h = 1.4, 2.4
    c, cy = w / 2, 1.52
    wedge = shapely.Polygon([(0.12, 1.0), (c - 0.12, 0.0), (c + 0.12, 0.0), (w - 0.12, 1.0)])
    s, gap, faces = hung(g, fr, key, w, h, thick=0.5, board=disc(c, cy, c, 48, ry=0.87).union(wedge), color=(26, 48, 48), edge=(24, 40, 42))
    for F in faces:
        F.paint(disc(c, cy, c - 0.05, 48, ry=0.82), (20, 18, 22), 0.004)
        for words, y, wide in (("RUM", 1.86, 0.62), ("BOOGIE", 1.40, 1.04), ("CAFE", 0.96, 0.66)):
            t = F.text(words, c, y, 0.34, "anton", (190, 36, 32), width=wide, d=0.008)
            F.outline(t, "red", inset=0.0, r=0.0085)
        F.line(circle(c, cy, c - 0.055, 56, ry=0.815), "peri", closed=True, r=0.0095)
    held(fr, key, s, gap, (0.42, 0.85))
    return g


# South side ------------------------------------------------------------------------------
def bb_king(fr, key):
    """The tall one at the corner: crown, two letters, a bent banner, and the outline of a guitar round its lower half."""
    g = Sign(key, "bb-kings")
    g.wall = 0.35  # the brick beside it stays dark in every photograph
    W, h = 2.6, 6.0
    c = W / 2
    pylon = rect(c - 0.5, 1.9, c + 0.5, 5.2)
    R = 3.6
    arc = lambda r, a0, a1, n=20: [(c + r * np.sin(a), 1.62 - R + r * np.cos(a)) for a in np.linspace(a0, a1, n)]
    banner = shapely.Polygon([*arc(R + 0.36, -0.33, 0.33), *arc(R - 0.36, 0.33, -0.33)])
    club = shapely.Polygon([(c - 0.56, 0.25), (c - 0.12, 0.25), (c, 0.05), (c + 0.12, 0.25), (c + 0.56, 0.25), (c + 0.56, 1.5), (c - 0.56, 1.5)])
    points = [(-0.62, 5.2), (0.62, 5.2), (0.70, 5.68), (0.45, 5.56), (0.36, 5.86), (0.16, 5.62), (0.0, 6.0), (-0.16, 5.62), (-0.36, 5.86), (-0.45, 5.56), (-0.70, 5.68)]
    crown = shapely.Polygon([(c + x, y) for x, y in points])
    s, gap, faces = hung(g, fr, key, W, h, thick=0.5, board=shapely.union_all([pylon, banner, club, crown]), color=(26, 24, 28), edge=(34, 34, 40))
    for F in faces:
        F.paint(crown, (232, 162, 40), 0.004)
        for x in (-0.46, -0.28, -0.1, 0.1, 0.28, 0.46):
            F.paint(rect(c + x - 0.012, 1.95, c + x + 0.012, 5.16), (150, 166, 196), 0.004, fine=True)
            F.line([(c + x, 2.02), (c + x, 5.12)], "sky" if abs(x) > 0.4 else "blue", d=0.03, r=0.0085 if abs(x) > 0.4 else 0.0075)
        for y, k in ((3.82, 0), (2.42, 1)):
            t = F.text("B", c, y, 1.16, "alfa-slab-one", (214, 62, 26), d=0.05, width=0.88)
            F.outline(t, "ruby", inset=0.028, d=0.09, prog=SPELL, phase=k * 16 + 3, r=0.0105)
            F.outline(t, "orange", inset=0.082, d=0.09, prog=SPELL, phase=k * 16 + 3)
        F.paint(rim(banner, 0.045), (226, 224, 216), 0.05, thick=0.05)
        F.paint(banner.buffer(-0.045, join_style="mitre"), (30, 22, 22), 0.048, thick=0.05)
        t = F.text("KING'S", c, 1.62 - R, 0.46, "bowlby-one", (198, 56, 34), d=0.056, arc=(R - 0.23, 90), width=1.8)
        F.outline(t, "red", inset=0.016, d=0.1, prog=SPELL, phase=2 * 16 + 3, r=0.0095)
        for e in (-1, 1):
            for k in range(3):
                a0, a1, r0 = e * 0.31, e * 0.395, R - 0.22 + 0.22 * k
                F.line(smoothed([*arc(r0 - 0.045, a0, a1, 3), *arc(r0 + 0.045, a1, a0, 3)], 1), "yellow", d=0.1)
        for words, y, cap, col, gas in (("BLUES", 0.76, 0.6, (222, 234, 234), "ice"), ("CLUB", 0.33, 0.34, (232, 228, 214), "cream")):
            t = F.text(words, c, y, cap, "anton", col, d=0.008, width=0.94)
            F.outline(t, gas, inset=0.016, d=0.05)
        F.line([(c - 0.1, 0.27), (c, 0.1), (c + 0.1, 0.27)], "yellow", closed=True)
        # The crown: rows of lamps and a tube round every point
        lamps = [q for y in (5.28, 5.40, 5.52) for q in [(c + x, y) for x in np.linspace(-0.56, 0.56, 10)] if crown.buffer(-0.04).contains(shapely.Point(q))]
        F.bulbs(lamps, r=0.022, prog=TWINKLE, phase=7)
        F.line([(c + x, y + 0.02) for x, y in points[1:]] + [(c - 0.62, 5.22)], "gold", d=0.05, r=0.01)
        for x, y in points[2::2]:
            F.bulbs([(c + x, y + 0.07)], "gold", r=0.035, prog=STEADY, phase=0)
        # The curves of a guitar's body on both sides: pale blue channels with two tubes in each
        for e in (-1, 1):
            up = smoothed([(c + e * 0.52, 4.0), (c + e * 0.80, 4.04), (c + e * 0.98, 3.75), (c + e * 0.84, 3.3), (c + e * 0.74, 2.95), (c + e * 0.96, 2.35), (c + e * 1.12, 1.98)], 3)
            down = smoothed([(c + e * 1.02, 1.12), (c + e * 0.9, 0.72), (c + e * 0.56, 0.5)], 3)
            for path in (up, down):
                F.paint(shapely.LineString(path).buffer(0.09, cap_style="flat"), (92, 146, 180), -0.12, thick=0.12)
                for off in (-0.034, 0.034):
                    q = shapely.LineString(path).offset_curve(off)
                    F.line(np.asarray(q.coords), "pool", d=-0.07, r=0.0085)
    r = LIST[key]
    held(fr, key, s, gap, (0.16, 0.74), stay=2.2)
    for k, reach in ((0.74, 0.8), (0.16, 0.72)):
        y = r["y0"] + (r["y1"] - r["y0"]) * k
        fr.beam(fr.f, (s, y, 0.0), (s, y, gap + reach), 0.09, 0.09, color=(58, 60, 62), mat=PAINT)
    return g


def memphis_music(fr, key="memphis_music"):
    g = Sign(key, "memphis-music")
    w, h = 2.4, 2.4
    c, m = w / 2, h / 2
    s, gap, faces = hung(g, fr, key, w, h, thick=0.34, board=disc(c, m, 1.12, 60), color=(24, 26, 32), edge=(30, 32, 36))
    for F in faces:
        lens = shapely.Polygon([*circle(c, m - 1.02, 1.05, 14, 42, 138), *circle(c, m + 0.38, 1.05, 14, 222, 318)])
        F.paint(lens, (232, 232, 228), 0.006)
        F.panel(lens, (226, 236, 255), 0.018, d=0.008)
        F.text("m u s i c", c, m - 0.385, 0.13, "leckerli-one", (24, 24, 30), d=0.02, width=0.9)
        F.text("Everything Blues, Soul & Rock'n'Roll", c, m - 0.74, 0.075, "archivo-black", (222, 222, 216), d=0.01, width=1.3, fine=True)
        letters = [("M", -1.18, -0.14, -0.62, 0.76, "bevan", (70, 120, 214), "blue"), ("e", -0.62, 0.04, -0.24, 0.42, "chango", (200, 48, 36), "red"), ("m", -0.24, -0.10, 0.18, 0.32, "alfa-slab-one", (70, 160, 84), "green"),
                   ("p", 0.18, -0.20, 0.48, 0.56, "bevan", (222, 186, 60), "yellow"), ("h", 0.48, 0.04, 0.82, 0.74, "bevan", (150, 120, 200), "violet"), ("i", 0.80, -0.04, 0.96, 0.56, "bevan", (70, 120, 200), "sky"), ("s", 0.90, -0.12, 1.18, 0.36, "bowlby-one", (220, 110, 40), "orange")]
        for k, (ch, x0, v0, x1, v1, font, paint, gas) in enumerate(letters):
            t = F.fit(ch, c + x0 + 0.015, m + v0 + 0.1, c + x1 - 0.015, m + v1 + 0.1, font, paint, d=0.03, turn=(k % 3 - 1) * 4)
            F.outline(t, gas, inset=0.012, d=0.07, prog=SPELL, phase=k * 16 + 7, r=0.009)
            if ch in "Mh":
                F.outline(t, "sky" if ch == "M" else "lilac", inset=0.048, d=0.07, least=0.25, prog=SPELL, phase=k * 16 + 7)
        F.line(circle(c - 0.43, m + 0.33, 0.075, 14, 0, 300), "red", d=0.075, prog=SPELL, phase=1 * 16 + 7)
        for e in (-0.05, 0.0, 0.05):  # the prongs of a plug over the i
            F.line([(c + 0.88 + e, m + 0.72), (c + 0.88 + e, m + 0.86)], "sky", d=0.06, r=0.006)
        F.line(circle(c, m, 1.15, 60, 4, 176), "clear", d=-0.05, r=0.01)
        F.line(circle(c, m, 1.15, 60, 184, 356), "clear", d=-0.05, r=0.01)
    held(fr, key, s, gap, (0.42, 0.62))
    return g


def lawler(fr, key="lawler"):
    g = Sign(key, "king-lawlers")
    r, w = 0.82, 1.8
    c = w / 2
    panel = rect(c - 0.76, 1.62, c + 0.76, 2.72)
    crown = shapely.Polygon([(c - 0.42, 2.72), (c + 0.42, 2.72), (c + 0.62, 3.5), (c + 0.27, 3.12), (c, 3.6), (c - 0.27, 3.12), (c - 0.62, 3.5)])
    s, gap, faces = hung(g, fr, key, w, 3.65, thick=0.36, board=shapely.union_all([disc(c, r, r), panel, crown]), color=(22, 22, 26), edge=(28, 40, 90))
    for F in faces:
        F.paint(crown, (240, 216, 26), 0.004)
        F.line(np.asarray(crown.buffer(-0.04).exterior.simplify(0.002).coords)[:-1], "yellow", closed=True, r=0.009)
        F.bulbs([(c - 0.62, 3.53), (c, 3.63), (c + 0.62, 3.53)], "gold", r=0.04, prog=STEADY, phase=0)
        F.text("KING", c, 2.78, 0.17, "archivo-black", (190, 34, 34), width=0.56, d=0.01)
        F.paint(rim(panel, 0.05), (40, 84, 180), 0.006)
        edge(F, panel, 0.03, "sky")
        F.text("Jerry", c - 0.2, 2.34, 0.27, "yellowtail", (230, 230, 226), d=0.01, turn=9)
        F.text("Lawler", c + 0.06, 2.0, 0.29, "yellowtail", (230, 230, 226), d=0.01, turn=9)
        F.script("Jerry", c - 0.2, 2.34, 0.27, "yellowtail", "clear", turn=9, r=0.0085)
        F.script("Lawler", c + 0.06, 2.0, 0.29, "yellowtail", "clear", turn=9, r=0.0085)
        t = F.text("HALL OF FAME", c, 1.75, 0.13, "archivo-black", (186, 34, 40), width=1.26)
        F.outline(t, "ruby", inset=0.012, r=0.005, least=0.12)
        F.line(circle(c, r, r - 0.05, 56), "clear", closed=True, r=0.0095)
        F.paint(disc(c, r, 0.46), (44, 104, 160), 0.006)
        F.line(circle(c, r, 0.47, 40), "ruby", closed=True)
        t = F.text("BAR", c, r, 0.2, "archivo-black", (190, 34, 40), arc=(0.53, 90), width=0.52, d=0.01)
        F.outline(t, "ruby", inset=0.012, r=0.006)
        F.paint(rect(c - 0.76, r - 0.16, c + 0.76, r + 0.16), (22, 22, 26), 0.012)
        t = F.text("RESTAURANT", c, r - 0.115, 0.23, "anton", (226, 214, 204), width=1.42, d=0.018)
        F.outline(t, "red", inset=0.0, r=0.0085)
        F.text("159 BEALE", c, r, 0.15, "archivo-black", (190, 34, 40), arc=(-0.7, 270), width=0.86, d=0.01)
        F.outline(F.text("159 BEALE", c, r, 0.15, "archivo-black", None, arc=(-0.7, 270), width=0.86), "ruby", inset=0.012, r=0.005)
    held(fr, key, s, gap, (0.22, 0.6))
    return g


def schwab(fr, key="schwab"):
    """Black shield on a long pipe; one red tube runs round it, name and year are paint."""
    g = Sign(key, "a-schwab")
    w, h = 1.85, 1.08
    c = w / 2
    left = [(0.0, 0.5), (0.10, 0.72), (0.12, 0.92), (0.06, 1.0)]
    bottom = [(c + 0.93 * np.cos(a), 0.5 + 0.5 * np.sin(a)) for a in np.linspace(np.pi, 2 * np.pi, 20)]
    board = shapely.Polygon([*left[::-1], *bottom, *[(w - x, y) for x, y in left], *[(x, 1.0 + 0.06 * np.sin((x - 0.06) / (w - 0.12) * np.pi)) for x in np.linspace(w - 0.06, 0.06, 10)]]).buffer(0)
    s, gap, faces = hung(g, fr, key, w, h, thick=0.26, board=board, color=(222, 218, 206), edge=(36, 34, 34))
    for F in faces:
        F.paint(board.buffer(-0.055), (26, 26, 28), 0.004)
        edge(F, board, 0.03, "red", r=0.0105)
        F.text("A. Schwab", c, 0.52, 0.34, "yellowtail", (232, 228, 216), d=0.01, width=1.45)
        band = shapely.Polygon([*[(c + x, 0.42 - 0.10 * (1 - (x / 0.76) ** 2)) for x in np.linspace(-0.76, 0.76, 13)], *[(c + x, 0.24 - 0.10 * (1 - (x / 0.70) ** 2)) for x in np.linspace(0.70, -0.70, 13)]])
        F.paint(band.intersection(board.buffer(-0.06)), (226, 222, 210), 0.008)
        F.text("ESTABLISHED 1876", c, 2.775, 0.1, "alegreya-sc", (30, 30, 32), d=0.014, weight=800, arc=(-2.6, 270), width=1.16, fine=True)
    r = LIST[key]
    hook(fr, s, r["y1"] + 0.14, gap + r["w"] + 0.15, drop=0.16, at=(0.56, 0.92))
    return g


def pig(fr, key="pig_disc"):
    g = Sign(key, "the-pig")
    w, h, q = 1.8, 2.65, 0.875
    c, cy = w / 2, 1.775
    board = shapely.union_all([disc(c, cy, q, 60), rect(0, 0, w, 0.86).buffer(-0.08).buffer(0.08), rect(c - 0.2, 0.8, c + 0.2, 1.2)])
    s, gap, faces = hung(g, fr, key, w, h, thick=0.3, board=board, color=(30, 26, 28), edge=(34, 32, 34))
    faces[1].share = None
    for F in faces:
        F.paint(disc(c, cy, q * 0.9), (196, 62, 54), 0.004)
        F.line(circle(c, cy, q - 0.035, 64), "red", closed=True, r=0.0095)
        F.line(circle(c, cy, q - 0.085, 64), "red", closed=True, r=0.0085)
        # P I G as wedges along the upper edge
        for ch, a in (("P", 122), ("I", 91), ("G", 59)):
            t = F.text(ch, c, cy, 0.31 , "bowlby-one", (24, 18, 18), arc=(0.37, a), width=0.31 if ch != "I" else 0.15, d=0.01)
            F.outline(t, "clear", inset=-0.012, r=0.0085)
        # A plain pig's head with dark glasses, drawn for this model
        y = cy - 0.28
        head = shapely.union_all([disc(c, y, 0.27, 30, ry=0.23), shapely.Polygon([(c - 0.25, y + 0.1), (c - 0.28, y + 0.34), (c - 0.11, y + 0.2)]), shapely.Polygon([(c + 0.25, y + 0.1), (c + 0.28, y + 0.34), (c + 0.11, y + 0.2)])])
        F.paint(head, (236, 214, 200), 0.008)
        F.paint(disc(c, y - 0.09, 0.115, 20, ry=0.08), (216, 160, 152), 0.014)
        F.paint([disc(c - 0.04, y - 0.09, 0.021, 10), disc(c + 0.04, y - 0.09, 0.021, 10)], (70, 30, 34), 0.018, fine=True)
        F.paint([rect(c - 0.22, y + 0.02, c - 0.03, y + 0.13).buffer(0.013), rect(c + 0.03, y + 0.02, c + 0.22, y + 0.13).buffer(0.013), rect(c - 0.04, y + 0.09, c + 0.04, y + 0.115)], (20, 20, 24), 0.018)
        F.line(np.asarray(head.exterior.simplify(0.004).coords)[:-1], "pink", closed=True)
        for e in (-1, 1):
            F.line([(c + e * 0.03, y + 0.13), (c + e * 0.22, y + 0.13), (c + e * 0.2, y + 0.02), (c + e * 0.05, y + 0.02)], "violet", closed=True)
        F.line(circle(c, y - 0.09, 0.11, 20, ry=0.075), "rose", closed=True)
        # and a rack of ribs beside it
        x = F.u(c + 0.45)
        for k in range(4):
            F.line([(x - 0.12, y - 0.12 + 0.07 * k), (x + 0.1, y - 0.06 + 0.07 * k)], "orange", r=0.0085)
        box = rect(0.03, 0.03, w - 0.03, 0.83).buffer(-0.07).buffer(0.07)
        F.paint(box, (196, 72, 60), 0.004)
        edge(F, box, 0.02, "red", r=0.009)
        for words, v, wide in (("PORK WITH", 0.47, 1.26), ("AN ATTITUDE!", 0.15, 1.5)):
            t = F.text(words, c, v, 0.23, "bowlby-one", (232, 226, 212), width=wide, d=0.01)
            F.outline(t, "ice", inset=0.016, r=0.006, least=0.16)
    held(fr, key, s, gap, (0.42, 0.82))
    return g


def spots(F, xs, y, out, lumens):
    """Small lamps on arms before a painted board, shining down on it."""
    for x in xs:
        a, b = F.local(x, y, 0.0), F.local(x, y, out)
        F.f.tube([a - [0, 0.3, 0], a, b], 0.011, sides=4, caps=False, color=(40, 42, 44), mat=PAINT)
        F.f.lathe([(0.0, 0.1), (0.035, 0.09), (0.075, 0.0), (0.0, 0.01)], center=b - [0, 0.08, 0], sides=8, color=(40, 42, 44), mat=PAINT)
        p = F.at(x, y - 0.09, out)
        aim = F.at(x, F.h * 0.45, 0.0) - p
        F.sign.tube([p], "bulb", 0.03, face=F)
        F.sign.lamp(p, lumens, "bulb", face=aim / np.linalg.norm(aim))


def silky_board(fr, key="silky_irish_bar"):
    """Painted board, seen by the light of the street and of two small lamps."""
    g = Sign(key, "silky-osullivans", "dusk")
    w, h = 2.9, 1.2
    s, gap, faces = hung(g, fr, key, w, h, thick=0.12, board=rect(0, 0, w, h).buffer(-0.12).buffer(0.12), color=(230, 216, 170), edge=(60, 70, 60))
    faces[1].share = None
    for F in faces:
        F.paint(rect(0, 0.62, w, h).intersection(F.board), (62, 104, 72), 0.004)
        x = 0.42
        F.paint(disc(x, h / 2, 0.36, 30), (234, 234, 228), 0.008)
        leaves = [disc(x + 0.12 * np.cos(np.radians(a)), h / 2 + 0.03 + 0.12 * np.sin(np.radians(a)), 0.1, 16) for a in (90, 210, 330)]
        F.paint([*leaves, rect(x - 0.012, h / 2 - 0.25, x + 0.02, h / 2)], (34, 140, 70), 0.012)
        F.text("SILKY O'SULLIVAN'S", 1.84, 0.74, 0.27, "alegreya-sc", (232, 216, 112), weight=900, width=1.96)
        F.text("WORLD FAMOUS IRISH BAR", 1.84, 0.25, 0.19, "alegreya-sc", (96, 96, 88), weight=800, width=1.94)
        spots(F, (0.7, w - 0.7), h + 0.35, 0.7, 260)
    held(fr, key, s, gap, (0.92,))
    return g


def store_letters(fr, key="bbking_store"):
    """Painted name of the company store, lit by small lamps on arms."""
    g = Sign(key, "bb-kings", "dusk")
    r = LIST[key]
    w, h = min(r["w"], fr.length - 0.3), r["y1"] - r["y0"]
    s0 = min(max(spot(fr, key) - w / 2, 0.15), fr.length - w - 0.15)
    F = flat_sign(g, fr, s0, r["y0"], w, h, out=0.05, thick=0.05, color=(46, 52, 62))
    F.text("B.B. KING'S", w / 2, h * 0.54, h * 0.32, "alfa-slab-one", (226, 214, 182), width=w * 0.7)
    F.text("COMPANY STORE", w / 2, h * 0.12, h * 0.3, "alfa-slab-one", (226, 214, 182), width=w * 0.92)
    for k in range(4):
        x = s0 + w * (k + 0.5) / 4
        kit.gooseneck(fr, x, r["y1"], out=0.7)
        g.tube([fr.world(x, r["y1"] + 0.12, 0.7)], "bulb", 0.04)
    return g
