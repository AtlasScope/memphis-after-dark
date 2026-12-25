"""The signs of Beale Street from Second to B.B. King Boulevard.

Words, places and sizes come from signs.json. Letters are set in open typefaces close to the originals and pictures are
redrawn plainly: they are here so that people know where they stand, not as copies of anyone's artwork.
"""
import json

import numpy as np
import shapely
from shapely import affinity

import kit
from kit import BLACK, HERE, Front, rect
from mesh_format import LAMP, METAL, PAINT, WITH_LAMPS
from neon import BLINK, BREATHE, CHASE, CLIMB, FLICKER, SPELL, STEADY, SWAP, TWINKLE, Sign, along, blade, circle, flat_sign, hangers, smoothed

LIST = {r["id"]: r for r in json.loads((HERE / "signs.json").read_text())}
GREY = (122, 124, 124)
CREAM = (232, 224, 200)


def spot(fr, key):
    """How far along a front a sign of the list hangs; the list is good to a metre or two, so it stays on its own house."""
    r = LIST[key]
    p = np.array([r["e"], r["n"]]) - fr.block.origin
    return min(max(float((p - fr.a) @ fr.t), 0.7), fr.length - 0.7)


def disc(x, y, r, n=40, ry=None):
    return shapely.Polygon(circle(x, y, r, n, ry=ry))


def rim(shape, w):
    return shape.difference(shape.buffer(-w, join_style="mitre"))


def edge(F, shape, inset, color, d=0.045, prog=STEADY, phase=0, r=0.0075):
    """A tube that follows the edge of a board."""
    g = shape.buffer(-inset, join_style="round")
    for q in getattr(g, "geoms", [g]):
        F.line(np.asarray(q.exterior.simplify(0.002).coords)[:-1], color, r, d, prog, phase, closed=True)


def hook(fr, s, y, out, drop=0.0):
    """A board that hangs from a steel pipe."""
    kw = {"color": (62, 56, 50), "mat": PAINT}
    fr.rod(fr.f, [(s, y, 0.0), (s, y, out)], 0.035, sides=8, **kw)
    fr.box(fr.f, s - 0.12, s + 0.12, y - 0.12, y + 0.12, 0.0, 0.02, **kw)
    if drop:
        for u in (0.18, 0.85):
            fr.beam(fr.f, (s, y, out * u), (s, y - drop, out * u), 0.05, 0.03, **kw)
    for k in (-1, 1):
        fr.rod(fr.f, [(s, y, out * 0.94), (s + k * out * 0.5, y + 0.75, 0.02)], 0.006, sides=3, color=(110, 110, 108), mat=METAL)


# Blues City Cafe ---------------------------------------------------------------------
def blues_city(fr, key):
    s, y0 = spot(fr, key), LIST[key]["y0"]
    g = Sign(key, "blues-city-cafe")
    w, h, low = 1.36, 1.5, 0.56
    faces = blade(g, fr, s, y0 + low, w, h, gap=0.5, thick=0.3, color=(236, 226, 200), edge=(70, 72, 74))
    red = (186, 40, 36)
    for F in faces:
        full = rect(0, 0, w, h)
        F.paint(rim(full, 0.07), GREY, 0.004)
        F.paint([rect(x, y, x + 0.16, y + 0.045) for x in np.arange(0.1, w - 0.2, 0.32) for y in (0.012, h - 0.057)] + [rect(x, y, x + 0.045, y + 0.16) for y in np.arange(0.16, h - 0.2, 0.32) for x in (0.012, w - 0.057)], red, 0.007, fine=True)
        for words, y in (("BLUES", 0.86), ("CAFE", 0.12)):
            t = F.text(words, w / 2, y, 0.5, "bevan", red, width=1.12)
            F.outline(t, "red", inset=-0.004, d=0.05)
            F.outline(t, "ruby", inset=0.034, d=0.05, least=0.3)
        o = disc(w / 2, 0.735, 0.36, ry=0.085)
        F.paint(o, (24, 104, 60), 0.012)
        F.text("CITY", w / 2, 0.695, 0.085, "archivo-black", CREAM, d=0.018, width=0.42, fine=True)
        F.line(circle(w / 2, 0.735, 0.35, 44, ry=0.078), "green", d=0.05, closed=True)
        F.script("CITY", w / 2, 0.697, 0.08, "archivo-black", "green", r=0.005, d=0.045, width=0.4)
    # Three giant forks stuck through the board, seen from both sides
    F = faces[0]
    mid = -0.15
    for x, lean in ((0.30, 15), (w / 2, 0), (w - 0.30, -15)):
        turn = lambda p: affinity.rotate(shapely.LineString(p), lean, origin=(x, h * 0.4))
        put = lambda p, c="salmon": F.line(np.asarray(turn(p).coords), c, d=mid, r=0.0085)
        top = h + 1.22
        for k in (-1.5, -0.5, 0.5, 1.5):
            c = x + k * 0.092
            foot = x + k * 0.03
            loop = [(foot, h + 0.02), (c - 0.02, h + 0.38), (c - 0.02, top - 0.03), (c, top), (c + 0.02, top - 0.03), (c + 0.02, h + 0.38), (foot + 0.012, h + 0.02)]
            put(smoothed(loop, 2))
        put([(x - 0.17, h + 0.40), (x + 0.17, h + 0.40)])
        for e in (-0.028, 0.028):
            put([(x + e * 0.7, h + 0.2), (x + e * 0.7, h + 0.02)])
        put(smoothed([(x - 0.03, -0.02), (x - 0.05, -0.3), (x - 0.035, -0.44), (x, -0.49), (x + 0.035, -0.44), (x + 0.05, -0.3), (x + 0.03, -0.02)], 2))
        q = [np.asarray(turn([(x + e, h), (x + e, h + 0.42)]).coords) for e in (-0.05, 0.05)]
        for a, b in q:
            fr.f.tube([F.local(*a, mid), F.local(*b, mid)], 0.012, sides=4, caps=False, color=(170, 172, 172), mat=METAL)
    hangers(fr, s, y0 + low, w, h, gap=0.5, arms=(0.1, 0.9))
    return g


def corner_cafe(fr, s, y0):
    """The black board over the corner door of the cafe."""
    g = Sign("bcc_corner_cafe", "blues-city-cafe")
    w, h = 1.9, 1.0
    F = flat_sign(g, fr, s - w / 2, y0, w, h, out=0.22, thick=0.2, color=(20, 20, 24), edge=(50, 52, 54))
    t = F.text("CAFE", w / 2 + 0.12, 0.27, 0.46, "bowlby-one", (170, 36, 36), width=1.2)
    F.outline(t, "ruby", inset=0.0)
    F.outline(t, "red", inset=0.03, least=0.3)
    for k in range(4):
        y = 0.12 + 0.05 * k
        F.line([(0.1 + 0.12 * k, y), (w - 0.1, y)] if k % 2 == 0 else [(0.1 + 0.12 * k, y), (w - 0.35, y)], ("aqua", "violet")[k % 2])
        F.line([(0.12, h - y), (w - 0.1 - 0.2 * k, h - y)], ("violet", "aqua")[k % 2])
    for x in (0.2, 0.3):
        F.line(smoothed([(x, 0.3), (x, 0.55), (x - 0.045, 0.62), (x - 0.045, 0.78)], 1), "orange", r=0.006)
        F.line([(x, 0.55), (x, 0.78)], "orange", r=0.006)
        F.line(smoothed([(x, 0.55), (x + 0.045, 0.62), (x + 0.045, 0.78)], 1), "orange", r=0.006)
    return g


def bar(fr, key="bar_neon"):
    s, y0 = spot(fr, key), LIST[key]["y0"]
    g = Sign(key, "blues-city-cafe", "dusk")
    w, h = 1.3, 0.72
    faces = blade(g, fr, s, y0 + 0.8, w, h, gap=0.25, thick=0.2, color=(24, 30, 62), edge=(60, 62, 66))
    for F in faces:
        t = F.text("BAR", w / 2, 0.14, 0.44, "archivo-black", (70, 90, 170), width=0.98)
        F.outline(t, "blue", inset=0.0)
        F.outline(t, "sky", inset=0.035, least=0.3)
        edge(F, rect(0, 0, w, h), 0.045, "red")
        # A note above, a glass below
        x = F.u(0.95)
        F.paint(disc(x - 0.13, h + 0.14, 0.09, ry=0.065).union(rect(x - 0.06, h + 0.14, x - 0.035, h + 0.62)), (220, 220, 214), -0.05, thick=0.03)
        F.line([(x - 0.05, h + 0.13), (x - 0.05, h + 0.6), (x + 0.04, h + 0.5), (x + 0.1, h + 0.36)], "white", d=0.0)
        F.line(circle(x - 0.13, h + 0.14, 0.085, 18, ry=0.06), "white", d=0.0, closed=True)
        x = F.u(0.55)
        F.line([(x - 0.27, -0.14), (x, -0.42), (x + 0.27, -0.14)], "gold", d=-0.06, closed=True)
        F.line([(x, -0.42), (x, -0.68), (x - 0.15, -0.72), (x + 0.15, -0.72)], "gold", d=-0.06)
        F.line(circle(x + 0.06, -0.2, 0.035, 10), "green", d=-0.05, closed=True)
        F.line([(x - 0.02, -0.28), (x + 0.2, -0.02)], "red", d=-0.05)
    hangers(fr, s, y0 + 0.8, w, h, gap=0.25, arms=(0.5,))
    return g


def bandbox(fr, key="bandbox"):
    """Theatre marquee of the band box: white letter board, crossing pink border, lamps that run along its edge."""
    s, y0 = spot(fr, key), LIST[key]["y0"]
    g = Sign(key, "blues-city-band-box")
    w, h = 2.7, 2.05
    fin = shapely.Polygon([(0, 0), (w - 0.1, 0), *smoothed([(w - 0.1, 0), (w + 0.16, 0.45), (w + 0.05, 1.05), (w + 0.2, 1.6), (w + 0.02, h)], 2), (0, h)])
    faces = blade(g, fr, s, y0, w + 0.2, h, gap=0.2, thick=0.42, board=fin, color=(96, 26, 38), edge=(80, 24, 34))
    faces[1].share = None
    for F in faces:
        m = lambda q: q if F.wall_left else affinity.scale(q, -1, 1, origin=((w + 0.2) / 2, 0))
        x = F.u(w / 2 - 0.06)
        F.text("BLUES CITY BAND BOX", x, h - 0.33, 0.2, "limelight", (168, 206, 226), width=2.3)
        F.script("BLUES CITY BAND BOX", x, h - 0.33, 0.2, "limelight", "sky", width=2.3, r=0.006)
        box = rect(0.2, 0.3, w - 0.32, h - 0.46)
        F.paint(m(box.buffer(0.05, join_style="mitre")), (30, 44, 110), 0.004)
        F.paint(m(box), (232, 232, 226), 0.008)
        F.panel(m(box), (255, 244, 224), 0.16, d=0.014)
        for k, (words, cap) in enumerate((("LIVE MUSIC", 0.2), ("7 NIGHTS A WEEK", 0.2), ("THE BEALE STREET BAND", 0.165), ("PUT SOME SOUTH IN YOUR MOUTH", 0.13))):
            F.text(words, x, h - 0.76 - 0.29 * k, cap, "oswald", (24, 22, 24), d=0.026, weight=700, width=min(2.0, len(words) * cap * 0.62), glow=False)
        # Two strands that cross each other all round the board
        for sign_ in (1, -1):
            for a, b in (((0.12, h - 0.42), (w - 0.24, h - 0.42)), ((0.12, 0.24), (w - 0.24, 0.24))):
                n = 14
                p = [(a[0] + (b[0] - a[0]) * k / n, a[1] + 0.035 * sign_ * (-1) ** k) for k in range(n + 1)]
                F.line([(F.u(q[0]), q[1]) for q in p], "pink" if sign_ > 0 else "rose", prog=SWAP, phase=(sign_ + 1) // 2)
            for x0 in (0.12, w - 0.24):
                n = 8
                p = [(x0 + 0.035 * sign_ * (-1) ** k, 0.24 + (h - 0.66) * k / n) for k in range(n + 1)]
                F.line([(F.u(q[0]), q[1]) for q in p], "pink" if sign_ > 0 else "rose", prog=SWAP, phase=(sign_ + 1) // 2)
        F.bulbs([(F.u(q[0]), q[1]) for q in along([(0.1, 0.1), (w - 0.14, 0.1)], 0.13)], r=0.03)
        F.bulbs([(F.u(q[0]), q[1]) for q in along([(w - 0.04, 0.2), (w + 0.05, 0.5), (w - 0.03, 1.05), (w + 0.07, 1.55), (w - 0.06, h - 0.08)], 0.13)], r=0.03)
    hangers(fr, s, y0, w, h, gap=0.2, arms=(0.05, 0.96), stay=1.6)
    return g


def general_store(fr, key="bcgs"):
    s, y0 = spot(fr, key), LIST[key]["y0"]
    g = Sign(key, "blues-city-general-store")
    w, h = 1.9, 1.95
    towers = [(0.42, 0.62, 1.86), (0.70, 1.02, 2.02), (1.08, 1.30, 1.74), (1.36, 1.66, 1.9)]
    sky = shapely.union_all([rect(a, 0.7, b, t) for a, b, t in towers])
    board = shapely.union_all([rect(0.36, 0, 1.76, 0.86), rect(0.12, 0.62, w, 1.42), disc(0.26, 1.18, 0.24), disc(0.26, 0.8, 0.27), sky])
    faces = blade(g, fr, s, y0, w, h, gap=0.2, thick=0.26, board=board, color=(28, 40, 84), edge=(26, 28, 40))
    faces[1].share = None
    for F in faces:
        m = lambda q: q if F.wall_left else affinity.scale(q, -1, 1, origin=(w / 2, 0))
        F.paint(m(rect(0.36, 0, 1.76, 0.56)), (150, 26, 30), 0.004)
        F.paint(m(rect(0.36, 0.56, 1.76, 0.82)), (196, 96, 30), 0.004)
        F.paint([m(q) for q in [disc(0.26, 1.18, 0.2), disc(0.26, 0.8, 0.23), rect(0.2, 1.3, 0.3, 1.42)]], (30, 96, 116), 0.004)
        F.paint(m(sky.difference(rect(0, 0, w, 1.42))), (44, 88, 110), 0.004)
        rng = np.random.default_rng(5)
        lit = [rect(x, y, x + 0.045, y + 0.07) for a, b, t in towers for x in np.arange(a + 0.04, b - 0.06, 0.085) for y in np.arange(1.47, t - 0.1, 0.125) if rng.random() < 0.45]
        F.paint([m(q) for q in lit], (240, 190, 70), 0.008, fine=True)
        F.panel(shapely.union_all([m(q) for q in lit]), (255, 196, 90), 0.05, d=0.012)
        t = F.text("BLUES", w / 2 + 0.03, 0.88, 0.5, "anton", (96, 130, 200), width=1.5)
        F.outline(t, "blue", inset=-0.012)
        F.outline(t, "ice", inset=0.03, least=0.3)
        t = F.text("CITY", w / 2 + 0.05, 0.6, 0.2, "alfa-slab-one", (120, 20, 22), width=0.98, d=0.01)
        F.outline(t, "red", inset=0.0, d=0.045)
        for words, y in (("GENERAL", 0.31), ("STORE", 0.09)):
            F.text(words, w / 2 + 0.11 * (1 if F.wall_left else -1), y, 0.16, "alfa-slab-one", (226, 222, 214), width=1.1 if words == "GENERAL" else 0.8)
        # The guitar that is the B: body, neck and head
        F.line([(F.u(x), y) for x, y in smoothed([(0.42, 1.36), (0.24, 1.44), (0.03, 1.3), (0.06, 1.05), (0.0, 0.84), (0.1, 0.56), (0.36, 0.55)], 2)], "ice")
        F.paint(m(rect(0.2, 1.42, 0.3, 2.06)), (206, 90, 130), 0.0, thick=0.05)
        F.paint(m(shapely.Polygon([(0.16, 2.06), (0.34, 2.06), (0.36, 2.3), (0.2, 2.34)])), (214, 160, 60), 0.0, thick=0.05)
        for x in (0.215, 0.285):
            F.line([(F.u(x), 1.42), (F.u(x), 2.05)], "pink")
        F.line([(F.u(x), y) for x, y in smoothed([(0.17, 2.07), (0.17, 2.32), (0.36, 2.28), (0.33, 2.07)], 1)], "gold")
        F.line([(F.u(x), y) for x, y in smoothed([(w - 0.1, 0.72), (w + 0.02, 0.86), (w - 0.06, 1.02), (w + 0.04, 1.2), (w - 0.08, 1.4)], 1)], "cream")
        F.line([(F.u(w - 0.12), 1.42), (F.u(w - 0.12), 1.86)], "red")
    hangers(fr, s, y0, w, h, gap=0.2, arms=(0.25, 0.7))
    return g


def club152(fr, key="club152"):
    """Unlit: the club behind it is closed."""
    s, y0 = spot(fr, key), LIST[key]["y0"]
    g = Sign(key, "club-152", "dark")
    r = 0.47
    boards = [disc(0.5, 0.5 + 1.0 * k, r) for k in range(4)]
    faces = blade(g, fr, s, y0, 1.0, 4.0, gap=0.25, thick=0.22, board=shapely.union_all([*boards, rect(0.42, 0.3, 0.58, 3.7)]), color=(196, 194, 186), edge=(48, 50, 54))
    for F in faces:
        for k, words in enumerate(("2", "5", "1", "CLUB")):
            F.paint(disc(0.5, 0.5 + k, r - 0.06), (30, 44, 92), 0.005)
            t = F.text(words, 0.5, 0.5 + k - (0.1 if k == 3 else 0.24), 0.2 if k == 3 else 0.48, "anton", (222, 218, 206), d=0.01)
            F.outline(t, "white", inset=0.02)
            F.line(circle(0.5, 0.5 + k, r - 0.03, 40), "sky", closed=True)
    hangers(fr, s, y0, 1.0, 4.0, gap=0.25, arms=(0.12, 0.5, 0.88))
    return g


def heart(fr, key="bealest_heart"):
    s, y0 = spot(fr, key), LIST[key]["y0"]
    g = Sign(key, "beale-sweets", "dusk")
    w, h = 1.2, 1.6
    pick = shapely.Polygon(smoothed([(0.6, 0.0), (0.05, 0.85), (0.0, 1.35), (0.25, 1.6), (0.95, 1.6), (1.2, 1.35), (1.15, 0.85)], 3, True))
    faces = blade(g, fr, s, y0, w, h, gap=0.12, thick=0.24, board=pick, color=(26, 24, 26), edge=(22, 20, 22))
    for F in faces:
        F.paint(F.board.buffer(-0.13), (228, 214, 184), 0.006)
        F.text("BEALE", 0.6, 0.98, 0.28, "bevan", (120, 28, 30), width=0.78, d=0.012)
        F.text("STREET", 0.6, 0.68, 0.18, "bevan", (120, 28, 30), width=0.66, d=0.012)
        F.bulbs(along(np.asarray(F.board.buffer(-0.065).exterior.coords)[:-1], 0.13, True), r=0.026)
        F.line([(0.3, 1.63), (0.9, 1.63)], "pink", d=-0.06)
        F.line([(0.34, 1.68), (0.86, 1.68)], "pink", d=-0.06)
    hangers(fr, s, y0, w, h, gap=0.12, arms=(0.8,))
    return g


def sweets(fr, key="sweets"):
    s, y0 = spot(fr, key), LIST[key]["y0"]
    g = Sign(key, "beale-sweets")
    w, h = 1.9, 1.25
    faces = blade(g, fr, s, y0, w, h, gap=0.12, thick=0.22, color=(18, 18, 22), edge=(40, 42, 44))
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
    hangers(fr, s, y0, w, h, gap=0.12, arms=(0.9,))
    return g


def kings_palace(fr, key="kings_palace"):
    """Stepped steel box on a pipe; bare red tubes over worn lettering."""
    s, y0 = spot(fr, key), LIST[key]["y0"]
    g = Sign(key, "kings-palace-cafe")
    w, h = 2.45, 1.34
    top = shapely.Polygon([(0, 0.76), (w, 0.76), (w, h - 0.12), (w - 0.14, h), (0.14, h), (0, h - 0.12)])
    low = rect(0.62, 0, w - 0.62, 0.8)
    ears = [shapely.Polygon([(x, 0.78), *[(x + e * 0.34 * np.cos(a), 0.78 - 0.5 * np.sin(a)) for a in np.linspace(0, np.pi / 2, 10)]]) for x, e in ((0.62, -1), (w - 0.62, 1))]
    board = shapely.union_all([top, low, *ears])
    faces = blade(g, fr, s, y0 + 0.44, w, h, gap=0.12, thick=0.26, board=board, color=(150, 146, 138), edge=(96, 72, 54))
    for F in faces:
        F.paint([top.buffer(-0.07, join_style="mitre"), low.buffer(-0.07, join_style="mitre")], (32, 32, 34), 0.004)
        for x, e in ((0.62, -1), (w - 0.62, 1)):
            for r0, c in ((0.3, (140, 60, 44)), (0.2, (196, 188, 172)), (0.1, (140, 60, 44))):
                F.paint(shapely.Polygon([(x, 0.76), *[(x + e * r0 * np.cos(a), 0.76 - r0 * 1.4 * np.sin(a)) for a in np.linspace(0, np.pi / 2, 9)]]), c, 0.004 + (0.3 - r0) * 0.02)
        F.text("KING'S PALACE", w / 2, 0.88, 0.32, "anton", (112, 110, 106), width=2.12)
        F.text("CAFE", w / 2, 0.14, 0.46, "anton", (112, 110, 106), width=0.94)
        F.script("KING'S PALACE", w / 2, 0.88, 0.32, "league-gothic", "red", width=2.12)
        F.script("CAFE", w / 2, 0.14, 0.46, "league-gothic", "red", width=0.92, prog=FLICKER, phase=3)
        F.paint(rect(0.62, -0.42, w - 0.62, -0.06), (190, 178, 138), -0.1, thick=0.05)
        F.text("AIR CONDITIONED", w / 2, -0.33, 0.17, "bebas-neue", (84, 112, 128), width=1.08, d=-0.094)
    hook(fr, s, y0 + 0.44 + h + 0.14, w + 0.2, drop=0.14)
    return g


def absinthe(fr, key="absinthe"):
    s, y0 = spot(fr, key), LIST[key]["y0"]
    g = Sign(key, "absinthe-room")
    w, h = 0.6, 2.7
    faces = blade(g, fr, s, y0, w, h, gap=0.3, thick=0.18, color=(22, 46, 34), edge=(34, 40, 38))
    for F in faces:
        for k, c in enumerate("ABSINTHE"):
            t = F.text(c, w / 2, h - 0.36 - 0.315 * k, 0.24, "limelight", (150, 214, 150), d=0.008)
            F.script(c, w / 2, h - 0.36 - 0.315 * k, 0.24, "poiret-one", "green", width=min(0.2, 0.2))
            del t
        edge(F, F.board, 0.04, "lime")
    hangers(fr, s, y0, w, h, gap=0.3, arms=(0.1, 0.9), guys=False)
    return g


def tap_room(fr, key="taproom"):
    s, y0 = spot(fr, key), LIST[key]["y0"]
    g = Sign(key, "tap-room", "dusk")
    w, h = 1.3, 1.65
    foam = shapely.union_all([disc(0.2 + 0.16 * k, 1.44 + 0.05 * np.sin(k * 2.1), 0.15) for k in range(5)])
    mug = shapely.Polygon([(0.08, 0.0), (0.92, 0.0), (0.98, 1.45), (0.04, 1.45)])
    grip = rect(0.9, 0.35, 1.28, 1.22).buffer(-0.08).buffer(0.08).difference(rect(1.0, 0.5, 1.15, 1.08).buffer(-0.04).buffer(0.04))
    faces = blade(g, fr, s, y0, w, h, gap=0.15, thick=0.2, board=shapely.union_all([mug, foam, grip]), color=(222, 190, 128), edge=(110, 84, 50))
    faces[1].share = None
    for F in faces:
        m = lambda q: q if F.wall_left else affinity.scale(q, -1, 1, origin=(w / 2, 0))
        F.paint(m(foam.union(mug.intersection(rect(0, 1.24, 1, 1.5)))), (238, 234, 222), 0.004)
        for x in (0.24, 0.5, 0.76):
            F.paint(m(rect(x - 0.012, 0.06, x + 0.012, 1.2)), (196, 158, 92), 0.004, fine=True)
        F.text("King's", F.u(0.42), 1.0, 0.14, "yellowtail", (60, 36, 24), d=0.01)
        F.text("Palace Cafe's", F.u(0.5), 0.83, 0.12, "yellowtail", (60, 36, 24), d=0.01)
        for words, y, wide in (("TAP", 0.5, 0.42), ("ROOM", 0.2, 0.62)):
            t = F.text(words, F.u(0.5), y, 0.25, "alfa-slab-one", (178, 34, 36), d=0.01, width=wide)
            F.outline(t, "ice", inset=-0.012, d=0.045)
        F.line([(F.u(x), y) for x, y in smoothed([(0.04, 1.3), (0.02, 1.5), (0.2, 1.6), (0.4, 1.58), (0.6, 1.62), (0.82, 1.58), (1.0, 1.5), (0.98, 1.3)], 2)], "white")
        F.line([(F.u(x), y) for x, y in [(0.98, 1.28), (0.94, 0.02), (0.07, 0.02), (0.03, 1.28)]], "gold")
        F.line([(F.u(x), y) for x, y in smoothed([(0.98, 1.2), (1.24, 1.2), (1.26, 1.1), (1.26, 0.45), (1.22, 0.37), (0.95, 0.37)], 1)], "gold")
    hangers(fr, s, y0, w, h, gap=0.15, arms=(0.75,))
    return g


def strange_cargo(fr, key="strange_cargo"):
    """A crate from which three springs of neon jump; its name is a light box."""
    s, y0 = spot(fr, key), LIST[key]["y0"]
    g = Sign(key, "strange-cargo")
    w, h = 1.5, 1.2
    hexa = shapely.Polygon([(0.75, 0.0), (1.3, 0.3), (1.3, 0.95), (0.75, 1.2), (0.2, 0.95), (0.2, 0.3)])
    strip = rect(-0.1, 0.42, 1.6, 0.78)
    faces = blade(g, fr, s, y0, w, h, gap=0.2, thick=0.3, board=hexa.union(strip), color=(150, 152, 152), edge=(70, 72, 74))
    for F in faces:
        F.paint(hexa.intersection(rect(0.75, 0, 2, 2)), (212, 212, 206), 0.003)
        F.panel(rect(0.76, 0.43, 1.33, 0.77), (214, 228, 255), 0.018, d=0.0075)
        F.paint(rect(-0.1, 0.42, 0.75, 0.78), (40, 42, 46), 0.006)
        F.paint(rect(0.75, 0.42, 1.6, 0.78), (232, 230, 222), 0.006)
        F.panel(shapely.union_all(F.text("STRANGE", 0.71, 0.49, 0.22, "anton", (226, 224, 216), align="right", width=0.74, d=0.01)), (214, 228, 255), 0.018, d=0.012)
        F.text("CARGO", 0.79, 0.49, 0.22, "anton", (40, 42, 46), align="left", width=0.5, d=0.01)
        F.text("GREAT  GIFTS", 0.75, 0.24, 0.07, "archivo-black", (40, 42, 46), d=0.01, fine=True)
        F.paint([shapely.Polygon([(1.34 + 0.09 * k, 0.42), (1.39 + 0.09 * k, 0.42), (1.45 + 0.09 * k, 0.78), (1.40 + 0.09 * k, 0.78)]).intersection(rect(1.34, 0.42, 1.6, 0.78)) for k in range(-1, 3)], (236, 190, 30), 0.012, fine=True)
        for x, c, t in ((0.36, (206, 84, 56), 14), (0.75, (194, 184, 208), 0), (1.14, (122, 200, 62), -14)):
            z = [(x + 0.09 * (-1) ** k, 1.0 + 0.14 * k) for k in range(6)]
            F.paint(affinity.rotate(shapely.LineString(z).buffer(0.035, cap_style="flat", join_style="mitre"), t, origin=(x, 1.0)), c, -0.1, thick=0.06)
            F.line(np.asarray(affinity.rotate(shapely.LineString(z), t, origin=(x, 1.0)).coords), {14: "green", 0: "violet", -14: "red"}[t], r=0.0085, d=-0.05)
    hangers(fr, s, y0, w, h, gap=0.2, arms=(0.35, 0.65))
    return g


def blues_hall(fr, key="blueshall"):
    s, y0 = spot(fr, key), LIST[key]["y0"]
    g = Sign(key, "blues-hall")
    w, h = 2.15, 1.05
    faces = blade(g, fr, s, y0 + 0.42, w, h, gap=0.12, thick=0.34, color=(74, 128, 168), edge=(62, 104, 138))
    for F in faces:
        F.paint(rim(F.board, 0.03), (56, 92, 124), 0.004)
        F.paint(rect(0.62, 0.86, 1.54, 1.0).buffer(0.02), (30, 52, 120), 0.006)
        F.text("RUM BOOGIE CAFE'S", w / 2, 0.885, 0.085, "archivo-black", (228, 228, 222), d=0.01, width=0.82, fine=True)
        for words, y, wide in (("BLUES", 0.47, 1.45), ("HALL", 0.09, 1.16)):
            t = F.text(words, w / 2, y, 0.31, "archivo-black", (230, 228, 220), width=wide)
            F.outline(t, "ice", inset=0.0)
        F.outline([rect(0.62, 0.86, 1.54, 1.0).buffer(0.04)], "blue", inset=0.0)
        F.paint(rect(0.42, -0.4, w - 0.36, -0.08), (232, 228, 214), -0.12, thick=0.04)
        F.text("JUKE JOINT", w / 2 + 0.03, -0.35, 0.2, "alegreya-sc", (36, 62, 150), d=-0.114, weight=900, width=1.15)
    hook(fr, s, y0 + 0.42 + h + 0.12, w + 0.15, drop=0.12)
    return g


def rum_boogie(fr, key="rumboogie_big"):
    s, y0 = spot(fr, key), LIST[key]["y0"]
    g = Sign(key, "rum-boogie-cafe")
    w, h = 2.3, 2.2
    board = shapely.union_all([rect(0, 0, w, h - 0.35), shapely.Polygon([(0, h - 0.36), (w, h - 0.36), (w - 0.25, h - 0.05), (w / 2, h + 0.06), (0.25, h - 0.05)])])
    faces = blade(g, fr, s, y0, w, h, gap=0.2, thick=0.3, board=board, color=(20, 20, 24), edge=(44, 46, 50))
    for F in faces:
        F.paint(rim(board, 0.05), (226, 224, 216), 0.004)
        a = F.text("Rum", 0.62, 1.42, 0.42, "lobster", (120, 150, 210), d=0.008)
        b = F.text("Boogie", 1.12, 0.92, 0.46, "lobster", (120, 150, 210), d=0.008)
        c = F.text("Cafe", 1.68, 0.44, 0.36, "lobster", (226, 120, 160), d=0.008)
        F.outline(a, "blue", inset=-0.008)
        F.outline(b, "blue", inset=-0.008)
        F.outline(c, "pink", inset=-0.008)
        F.script("Rum", 0.62, 1.42, 0.42, "lobster", "ice", r=0.006)
        F.script("Boogie", 1.12, 0.92, 0.46, "lobster", "ice", r=0.006)
        F.paint(rect(0.12, 0.09, w - 0.12, 0.33), (176, 30, 34), 0.006)
        F.text("RESTAURANT  BLUES CLUB", w / 2, 0.145, 0.13, "archivo-black", (232, 230, 222), width=1.9, d=0.01)
        F.line([(0.12, 0.38), (w - 0.12, 0.38)], "red")
        F.line([(0.12, 0.05), (w - 0.12, 0.05)], "red")
        # A dancer in one line
        for p in ([(0.42, 0.62), (0.62, 0.86), (0.74, 1.12), (0.64, 1.3)], [(0.74, 1.0), (0.95, 1.18), (0.9, 1.34)], [(0.72, 1.08), (0.5, 1.04), (0.38, 1.2)], [(0.62, 0.86), (0.82, 0.72), (0.78, 0.5)]):
            F.line([(x - 0.1, y - 0.05) for x, y in smoothed(p, 2)], "sky", d=0.06)
        F.line(circle(0.55, 1.36, 0.065, 12), "sky", d=0.06, closed=True)
        # Five guitars that stand on the board like the points of a crown
        for k, x in enumerate((0.25, 0.7, 1.15, 1.6, 2.05)):
            t = (0.5 - k / 4) * 40
            body = shapely.union_all([disc(0, 0.16, 0.15), disc(0, 0.36, 0.115), rect(-0.022, 0.4, 0.022, 0.92), rect(-0.045, 0.9, 0.045, 1.06)])
            put = lambda q: affinity.translate(affinity.rotate(q, t, origin=(0, 0)), x, h - 0.28 + 0.12 * (1 - abs(k / 2 - 1)))
            col = [(188, 40, 40), (222, 170, 60), (60, 90, 180), (222, 170, 60), (188, 40, 40)][k]
            F.paint(put(body), col, -0.08, thick=0.08, glow=False)
            F.paint(put(disc(0, 0.24, 0.045, 14)), (24, 22, 22), -0.074, fine=True, glow=False)
            line = put(shapely.union_all([disc(0, 0.16, 0.15), disc(0, 0.36, 0.115)]))
            F.line(np.asarray(line.exterior.simplify(0.003).coords)[:-1], ("red", "gold", "blue", "gold", "red")[k], d=-0.03, prog=CLIMB, phase=k * 16 + 5, closed=True)
            F.line(np.asarray(put(shapely.LineString([(0, 0.46), (0, 1.04)])).coords), "cream", d=-0.03, prog=CLIMB, phase=k * 16 + 5)
    hangers(fr, s, y0, w, h, gap=0.2, arms=(0.06, 0.8), stay=1.6)
    return g


def drum(fr, s, y0, key="rumboogie_drum"):
    g = Sign(key, "rum-boogie-cafe")
    w, h = 1.4, 2.3
    faces = blade(g, fr, s, y0, w, h, gap=0.35, thick=0.4, board=disc(w / 2, h / 2, w / 2, 48, ry=h / 2), color=(22, 22, 26), edge=(60, 62, 66))
    for F in faces:
        for words, y, c, p in (("RUM", 1.42, "red", (190, 36, 32)), ("BOOGIE", 0.98, "red", (190, 36, 32)), ("CAFE", 0.55, "gold", (222, 180, 60))):
            t = F.text(words, w / 2, y, 0.32, "anton", p, width={"RUM": 0.72, "BOOGIE": 1.06, "CAFE": 0.72}[words])
            F.outline(t, c, inset=0.0)
        F.line(circle(w / 2, h / 2, w / 2 - 0.05, 56, ry=h / 2 - 0.05), "violet", closed=True)
        F.line(circle(w / 2, h / 2, w / 2 - 0.09, 56, ry=h / 2 - 0.09), "blue", closed=True)
    hangers(fr, s, y0, w, h, gap=0.35, arms=(0.35, 0.65))
    return g


# South side ------------------------------------------------------------------------------
def bb_king(fr, s, y0, key):
    """The tall one at the corner: crown, two letters, a bent banner, and the outline of a guitar behind them."""
    g = Sign(key, "bb-kings")
    W, h = 2.6, 6.0
    c = W / 2
    pylon = rect(c - 0.5, 1.9, c + 0.5, 5.2)
    R = 3.6
    arc = lambda r, a0, a1, n=20: [(c + r * np.sin(a), 1.62 - R + r * np.cos(a)) for a in np.linspace(a0, a1, n)]
    banner = shapely.Polygon([*arc(R + 0.36, -0.33, 0.33), *arc(R - 0.36, 0.33, -0.33)])
    club = shapely.Polygon([(c - 0.56, 0.25), (c - 0.12, 0.25), (c, 0.05), (c + 0.12, 0.25), (c + 0.56, 0.25), (c + 0.56, 1.5), (c - 0.56, 1.5)])
    points = [(-0.62, 5.2), (0.62, 5.2), (0.70, 5.68), (0.45, 5.56), (0.36, 5.86), (0.16, 5.62), (0.0, 6.0), (-0.16, 5.62), (-0.36, 5.86), (-0.45, 5.56), (-0.70, 5.68)]
    crown = shapely.Polygon([(c + x, y) for x, y in points])
    faces = blade(g, fr, s, y0, W, h, gap=0.0, thick=0.4, board=shapely.union_all([pylon, banner, club, crown]), color=(26, 26, 30), edge=(34, 36, 40))
    for F in faces:
        F.paint(crown, (226, 160, 48), 0.004)
        for x in (-0.42, -0.14, 0.14, 0.42):
            F.paint(rect(c + x - 0.016, 1.95, c + x + 0.016, 5.16), (206, 208, 208), 0.004)
            F.line([(c + x, 2.02), (c + x, 5.12)], "ice", d=0.03, r=0.006)
        for y, k in ((3.82, 0), (2.42, 1)):
            t = F.text("B", c, y, 1.16, "alfa-slab-one", (206, 84, 32), d=0.05, width=0.86)
            F.outline(t, "orange", inset=0.03, d=0.09, prog=SPELL, phase=k * 16 + 3)
            F.outline(t, "red", inset=0.075, d=0.09, prog=SPELL, phase=k * 16 + 3)
        F.paint(rim(banner, 0.045), (226, 224, 216), 0.05, thick=0.05)
        F.paint(banner.buffer(-0.045, join_style="mitre"), (22, 22, 24), 0.048, thick=0.05)
        t = F.text("KING'S", c, 1.62 - R, 0.44, "bowlby-one", (188, 60, 40), d=0.056, arc=(R - 0.22, 90), width=1.75)
        F.outline(t, "red", inset=0.02, d=0.1, prog=SPELL, phase=2 * 16 + 3)
        for e in (-1, 1):
            for k in range(3):
                q = arc(R - 0.2 + 0.2 * k, e * 0.30, e * 0.385, 4)
                F.line(q, "gold", d=0.1)
        for words, y, cap in (("BLUES", 0.74, 0.42), ("CLUB", 0.33, 0.33)):
            t = F.text(words, c, y, cap, "anton", (232, 230, 224), d=0.008, width=0.92)
            F.outline(t, "white", inset=0.02, d=0.05)
        F.line([(c - 0.1, 0.27), (c, 0.1), (c + 0.1, 0.27)], "yellow", closed=True)
        # The crown: rows of lamps and a tube round every point
        lamps = [q for y in (5.28, 5.40, 5.52) for q in [(c + x, y) for x in np.linspace(-0.56, 0.56, 10)] if crown.buffer(-0.04).contains(shapely.Point(q))]
        F.bulbs(lamps, r=0.022, prog=TWINKLE, phase=7)
        F.line([(c + x, y + 0.02) for x, y in points[1:]] + [(c - 0.62, 5.22)], "gold", d=0.05)
        for x, y in points[2::2]:
            F.bulbs([(c + x, y + 0.07)], "gold", r=0.035, prog=STEADY, phase=0)
        # Curves of a guitar's body on both sides, as blue channels with tubes in them
        for e in (-1, 1):
            up = smoothed([(c + e * 0.52, 4.0), (c + e * 0.80, 4.04), (c + e * 0.98, 3.75), (c + e * 0.84, 3.3), (c + e * 0.74, 2.95), (c + e * 0.96, 2.35), (c + e * 1.12, 1.98)], 3)
            down = smoothed([(c + e * 1.02, 1.12), (c + e * 0.9, 0.72), (c + e * 0.56, 0.5)], 3)
            for path in (up, down):
                F.paint(shapely.LineString(path).buffer(0.085, cap_style="flat"), (60, 110, 176), -0.12, thick=0.12)
                for off in (-0.03, 0.03):
                    q = shapely.LineString(path).offset_curve(off)
                    F.line(np.asarray(q.coords), "sky", d=-0.07)
    hangers(fr, s, y0, W, h, gap=0.0, arms=(0.16, 0.74), stay=2.2)
    fr.beam(fr.f, (s, y0 + h * 0.74, 0.0), (s, y0 + h * 0.74, 0.95), 0.09, 0.09, color=(58, 60, 62), mat=PAINT)
    fr.beam(fr.f, (s, y0 + h * 0.16, 0.0), (s, y0 + h * 0.16, 0.8), 0.09, 0.09, color=(58, 60, 62), mat=PAINT)
    return g


def memphis_music(fr, key="memphis_music"):
    s, y0 = spot(fr, key), LIST[key]["y0"]
    g = Sign(key, "memphis-music")
    w, h = 2.5, 2.2
    c, m = w / 2, h / 2
    faces = blade(g, fr, s, y0, w, h, gap=0.25, thick=0.34, board=disc(c, m, w / 2, 60, ry=h / 2), color=(44, 48, 54), edge=(30, 32, 36))
    for F in faces:
        lens = shapely.Polygon([*circle(c, m - 1.02, 1.05, 14, 42, 138), *circle(c, m + 0.38, 1.05, 14, 222, 318)])
        F.paint(lens, (226, 226, 220), 0.006)
        F.text("m u s i c", c, m - 0.385, 0.12, "leckerli-one", (40, 42, 46), d=0.012, width=0.86)
        F.text("Everything Blues, Soul & Rock'n'Roll", c, m - 0.72, 0.075, "archivo-black", (222, 222, 216), d=0.01, width=1.36, fine=True)
        F.script("m u s i c", c, m - 0.385, 0.12, "leckerli-one", "violet", width=0.86, r=0.005)
        letters = [("M", -1.20, -0.14, -0.62, 0.76, "bevan", (90, 140, 220), "blue"), ("e", -0.60, 0.04, -0.22, 0.42, "chango", (200, 48, 42), "red"), ("m", -0.22, -0.10, 0.20, 0.32, "alfa-slab-one", (70, 160, 84), "green"),
                   ("p", 0.20, -0.20, 0.50, 0.56, "bevan", (222, 186, 60), "yellow"), ("h", 0.50, 0.04, 0.84, 0.74, "bevan", (150, 120, 200), "lilac"), ("i", 0.82, -0.04, 0.98, 0.56, "bevan", (70, 120, 200), "sky"), ("s", 0.92, -0.12, 1.22, 0.36, "bowlby-one", (220, 110, 40), "orange")]
        for k, (ch, x0, v0, x1, v1, font, paint, gas) in enumerate(letters):
            t = F.fit(ch, c + x0 + 0.015, m + v0 + 0.1, c + x1 - 0.015, m + v1 + 0.1, font, paint, d=0.03, turn=(k % 3 - 1) * 4)
            F.outline(t, gas, inset=0.012, d=0.07, prog=SPELL, phase=k * 16 + 7)
            if ch in "Mh":
                F.outline(t, "ice" if ch == "M" else "violet", inset=0.045, d=0.07, least=0.25, prog=SPELL, phase=k * 16 + 7)
        F.line(circle(c - 0.41, m + 0.33, 0.075, 14, 0, 300), "red", d=0.075, prog=SPELL, phase=1 * 16 + 7)
        for a0, a1 in ((20, 160), (200, 262), (276, 338)):
            F.line(circle(c, m, w / 2 + 0.03, 44, a0, a1, ry=h / 2 + 0.03), "white", d=-0.05)
    hangers(fr, s, y0, w, h, gap=0.25, arms=(0.42, 0.62))
    return g


def lawler(fr, key="lawler"):
    s, y0 = spot(fr, key), LIST[key]["y0"]
    g = Sign(key, "king-lawlers")
    r = 0.82
    w = 1.8
    c = w / 2
    panel = rect(c - 0.72, 1.62, c + 0.72, 2.72)
    crown = shapely.Polygon([(c - 0.42, 2.72), (c + 0.42, 2.72), (c + 0.62, 3.5), (c + 0.27, 3.12), (c, 3.62), (c - 0.27, 3.12), (c - 0.62, 3.5)])
    faces = blade(g, fr, s, y0, w, 3.6, gap=0.15, thick=0.36, board=shapely.union_all([disc(c, r, r), panel, crown]), color=(24, 24, 28), edge=(30, 60, 130))
    for F in faces:
        F.paint(crown, (230, 200, 40), 0.004)
        F.line(np.asarray(crown.buffer(-0.04).exterior.simplify(0.002).coords)[:-1], "yellow", closed=True)
        F.bulbs([(c - 0.62, 3.53), (c, 3.65), (c + 0.62, 3.53)], "gold", r=0.04, prog=STEADY, phase=0)
        F.paint(rim(panel, 0.05), (40, 100, 190), 0.006)
        edge(F, panel, 0.03, "blue")
        F.text("Jerry", c - 0.2, 2.34, 0.27, "yellowtail", (230, 230, 226), d=0.01, turn=9)
        F.text("Lawler", c + 0.06, 2.0, 0.29, "yellowtail", (230, 230, 226), d=0.01, turn=9)
        F.script("Jerry", c - 0.2, 2.34, 0.27, "yellowtail", "white", turn=9)
        F.script("Lawler", c + 0.06, 2.0, 0.29, "yellowtail", "white", turn=9)
        t = F.text("HALL OF FAME", c, 1.75, 0.13, "archivo-black", (186, 44, 40), width=1.2)
        F.outline(t, "red", inset=0.012, r=0.0045, least=0.12)
        F.line(circle(c, r, r - 0.05, 56), "white", closed=True)
        F.line(circle(c, r, r - 0.09, 56), "ice", closed=True)
        F.paint(disc(c, r, 0.46), (40, 110, 190), 0.006)
        F.line(circle(c, r, 0.47, 40), "sky", closed=True)
        t = F.text("BAR", c, r, 0.2, "archivo-black", (190, 50, 40), arc=(0.53, 90), width=0.52, d=0.01)
        F.outline(t, "red", inset=0.012, r=0.006)
        F.paint(rect(c - 0.74, r - 0.15, c + 0.74, r + 0.15), (24, 24, 28), 0.012)
        t = F.text("RESTAURANT", c, r - 0.11, 0.22, "anton", (232, 130, 60), width=1.38, d=0.018)
        F.outline(t, "orange", inset=0.0)
        F.text("159 BEALE", c, r, 0.15, "archivo-black", (190, 50, 40), arc=(-0.7, 270), width=0.86, d=0.01)
        F.outline(F.text("159 BEALE", c, r, 0.15, "archivo-black", None, arc=(-0.7, 270), width=0.86), "red", inset=0.012, r=0.005)
    hangers(fr, s, y0, w, 3.6, gap=0.15, arms=(0.22, 0.6))
    return g


def schwab(fr, key="schwab"):
    s, y0 = spot(fr, key), LIST[key]["y0"]
    g = Sign(key, "a-schwab")
    w, h = 1.85, 1.12
    c = w / 2
    left = [(0.0, 0.5), (0.10, 0.72), (0.12, 0.92), (0.06, 1.0)]
    bottom = [(c + 0.93 * np.cos(a), 0.5 + 0.5 * np.sin(a)) for a in np.linspace(np.pi, 2 * np.pi, 20)]
    board = shapely.Polygon([*left[::-1], *bottom, *[(w - x, y) for x, y in left], *[(x, 1.0 + 0.06 * np.sin((x - 0.06) / (w - 0.12) * np.pi)) for x in np.linspace(w - 0.06, 0.06, 10)]]).buffer(0)
    faces = blade(g, fr, s, y0 + 0.15, w, h, gap=0.14, thick=0.26, board=board, color=(222, 218, 206), edge=(36, 34, 34))
    for F in faces:
        F.paint(board.buffer(-0.055), (26, 26, 28), 0.004)
        edge(F, board, 0.028, "red")
        edge(F, board, 0.075, "ruby")
        F.text("A. Schwab", c, 0.52, 0.32, "yellowtail", (226, 222, 210), d=0.01, width=1.45)
        F.script("A. Schwab", c, 0.52, 0.32, "yellowtail", "red", width=1.45)
        band = shapely.Polygon([*[(c + x, 0.42 - 0.10 * (1 - (x / 0.76) ** 2)) for x in np.linspace(-0.76, 0.76, 13)], *[(c + x, 0.24 - 0.10 * (1 - (x / 0.70) ** 2)) for x in np.linspace(0.70, -0.70, 13)]])
        F.paint(band.intersection(board.buffer(-0.06)), (226, 222, 210), 0.008)
        F.text("ESTABLISHED 1876", c, 2.775, 0.1, "alegreya-sc", (30, 30, 32), d=0.014, weight=800, arc=(-2.6, 270), width=1.16, fine=True)
    hook(fr, s, y0 + 0.15 + h + 0.12, w + 0.3, drop=0.14)
    return g


def pig(fr, s, key="pig_disc"):
    y0 = LIST[key]["y0"]
    g = Sign(key, "the-pig")
    w = 2.0
    c, cy, r = w / 2, 2.2, 1.0
    faces = blade(g, fr, s, y0, w, 3.2, gap=0.2, thick=0.3, board=disc(c, cy, r).union(rect(0, 0, w, 0.98).buffer(-0.09).buffer(0.09)).union(rect(c - 0.2, 0.9, c + 0.2, 1.4)), color=(30, 28, 30), edge=(34, 32, 34))
    for F in faces:
        F.paint(disc(c, cy, r - 0.1), (172, 66, 58), 0.004)
        F.line(circle(c, cy, r - 0.04, 64), "red", closed=True)
        F.line(circle(c, cy, r - 0.09, 64), "pink", closed=True)
        # P I G as wedges along the upper edge
        for ch, a in (("P", 122), ("I", 91), ("G", 59)):
            t = F.text(ch, c, cy, 0.36, "bowlby-one", (24, 22, 24), arc=(0.42, a), width=0.34 if ch != "I" else 0.17, d=0.01)
            F.outline(t, "white", inset=-0.012)
        # A plain pig's head with dark glasses, drawn for this model
        head = shapely.union_all([disc(c, cy - 0.28, 0.30, 30, ry=0.26), shapely.Polygon([(c - 0.28, cy - 0.16), (c - 0.31, cy + 0.12), (c - 0.12, cy - 0.04)]), shapely.Polygon([(c + 0.28, cy - 0.16), (c + 0.31, cy + 0.12), (c + 0.12, cy - 0.04)])])
        F.paint(head, (224, 170, 166), 0.008)
        F.paint(disc(c, cy - 0.38, 0.13, 20, ry=0.09), (206, 136, 136), 0.014)
        F.paint([disc(c - 0.045, cy - 0.38, 0.024, 10), disc(c + 0.045, cy - 0.38, 0.024, 10)], (70, 30, 34), 0.018, fine=True)
        F.paint([rect(c - 0.25, cy - 0.26, c - 0.03, cy - 0.13).buffer(0.015), rect(c + 0.03, cy - 0.26, c + 0.25, cy - 0.13).buffer(0.015), rect(c - 0.04, cy - 0.17, c + 0.04, cy - 0.145)], (20, 20, 24), 0.018)
        F.line(np.asarray(head.exterior.simplify(0.004).coords)[:-1], "pink", closed=True)
        for e in (-1, 1):
            F.line([(c + e * 0.03, cy - 0.14), (c + e * 0.25, cy - 0.14), (c + e * 0.22, cy - 0.26), (c + e * 0.06, cy - 0.26)], "violet", closed=True)
        F.line(circle(c, cy - 0.38, 0.125, 20, ry=0.085), "rose", closed=True)
        box = rect(0.06, 0.06, w - 0.06, 0.92).buffer(-0.07).buffer(0.07)
        F.paint(box, (170, 44, 42), 0.004)
        edge(F, box, 0.02, "red")
        edge(F, box, 0.06, "pink")
        for words, y, wide in (("PORK WITH", 0.53, 1.36), ("AN ATTITUDE!", 0.18, 1.6)):
            t = F.text(words, c, y, 0.25, "bowlby-one", (226, 222, 214), width=wide, d=0.01)
            F.outline(t, "white", inset=0.018, r=0.006, least=0.16)
    hangers(fr, s, y0, w, 3.2, gap=0.2, arms=(0.42, 0.82))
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
    s, y0 = spot(fr, key), LIST[key]["y0"]
    g = Sign(key, "silky-osullivans", "dusk")
    w, h = 2.8, 1.15
    faces = blade(g, fr, s, y0, w, h, gap=0.1, thick=0.12, color=(224, 212, 168), edge=(60, 70, 60))
    for F in faces:
        F.paint(rect(0, 0.6, w, h), (52, 88, 62), 0.004)
        F.text("SILKY O'SULLIVAN'S", w / 2, 0.72, 0.28, "alegreya-sc", (224, 206, 112), weight=900, width=2.5)
        F.text("WORLD FAMOUS IRISH BAR", w / 2, 0.24, 0.2, "alegreya-sc", (96, 96, 88), weight=800, width=2.4)
        spots(F, (0.5, w - 0.5), h + 0.35, 0.7, 260)
    hangers(fr, s, y0, w, h, gap=0.1, arms=(0.92,))
    return g


def store_letters(fr, s0, s1, y):
    """Painted name of the company store, lit by barn lamps."""
    g = Sign("bbking_store", "bb-kings", "dusk")
    F = flat_sign(g, fr, s0, y - 0.12, s1 - s0, 1.36, out=0.03, thick=0.03, color=(52, 48, 46))
    F.text("B.B. KING'S", (s1 - s0) / 2, 0.76, 0.42, "alfa-slab-one", (220, 210, 184), width=3.4)
    F.text("COMPANY STORE", (s1 - s0) / 2, 0.2, 0.4, "alfa-slab-one", (220, 210, 184), width=4.6)
    for k in range(4):
        kit.gooseneck(fr, s0 + (s1 - s0) * (k + 0.5) / 4, y + 1.35, out=0.7)
        g.tube([fr.world(s0 + (s1 - s0) * (k + 0.5) / 4, y + 1.5, 0.7)], "bulb", 0.04)
    return g
