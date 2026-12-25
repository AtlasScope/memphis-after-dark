"""The signs from B.B. King Boulevard to Fourth Street, the arches over both ends and the figures on the lamp posts."""
import numpy as np
import shapely
from shapely import affinity

from kit import Front, rect
from mesh_format import LAMP, METAL, PAINT, WITH_LAMPS, WOOD
from neon import CHASE, FLICKER, SPELL, STEADY, TWINKLE, Face, Sign, along, circle, smoothed
from signs_west import LIST, STEEL, disc, edge, held, hook, hung, mirror, rim, spot, spots

BLACK = (24, 24, 26)
WHITE = (230, 230, 224)


def shamrock(x, y, r):
    leaves = [disc(x + r * 0.62 * np.cos(np.radians(a)), y + r * 0.62 * np.sin(np.radians(a)), r * 0.47, 22) for a in (90, 210, 330)]
    leaves += [shapely.Polygon([(x, y), (x + r * 0.5 * np.cos(np.radians(a - 40)), y + r * 0.5 * np.sin(np.radians(a - 40))), (x + r * 0.5 * np.cos(np.radians(a + 40)), y + r * 0.5 * np.sin(np.radians(a + 40)))]) for a in (90, 210, 330)]
    stem = shapely.Polygon([(x - 0.05 * r, y), (x + 0.07 * r, y), (x + 0.26 * r, y - 1.12 * r), (x + 0.10 * r, y - 1.16 * r)])
    return shapely.union_all([*leaves, stem])


def silky_front(fr, key="silky_front"):
    """Square box with a shamrock, held far out over the pavement by two pairs of black arms."""
    g = Sign(key, "silky-osullivans")
    w, h = 1.9, 2.55
    c = w / 2
    s, gap, faces = hung(g, fr, key, w, h, thick=0.3, board=shapely.union_all([rect(0, 0.66, w, h), rect(0, 0.33, w, 0.6), rect(0, 0.0, w, 0.27)]), color=(232, 232, 222), edge=(40, 92, 60))
    for F in faces:
        box = rect(0, 0.66, w, h)
        F.paint(rim(box, 0.06), (36, 110, 66), 0.004)
        edge(F, box, 0.03, "green", r=0.009)
        leaf = shamrock(c, 1.86, 0.62)
        F.paint(leaf, (31, 140, 70), 0.006)
        F.outline(leaf, "green", inset=0.02, d=0.05, r=0.0085)
        a = F.text("Silky", c, 1.9, 0.4, "lobster", (229, 200, 53), d=0.014)
        b = F.text("O'Sullivan's", c, 1.5, 0.32, "lobster", (229, 200, 53), d=0.014, width=1.62)
        F.outline(a, "yellow", inset=-0.006, r=0.0085)
        F.outline(b, "yellow", inset=-0.006, r=0.0085)
        F.text("SOUTHERN FUN", c, 1.02, 0.16, "alegreya-sc", (30, 100, 58), weight=800, width=1.42)
        F.text("183 Beale", c, 0.8, 0.13, "yellowtail", (30, 100, 58))
        F.paint([rect(0.02, 0.35, w - 0.02, 0.58), rect(0.02, 0.02, w - 0.02, 0.25)], (236, 226, 204), 0.004)
        t = F.text("FOOD - MUSIC - FUN", c, 0.385, 0.165, "archivo-black", (176, 40, 40), width=1.72, d=0.01)
        F.outline(t, "red", inset=0.0, r=0.005, least=0.2)
        F.text("LIVE ENTERTAINMENT", c, 0.07, 0.13, "archivo-black", (176, 40, 40), width=1.66, d=0.01)
    F = faces[0]
    for x in (0.4, w - 0.4):
        for y0, y1 in ((0.27, 0.33), (0.6, 0.66)):
            F.f.tube([F.local(x, y0, -0.15), F.local(x, y1, -0.15)], 0.03, sides=5, caps=False, color=STEEL, mat=PAINT)
    r = LIST[key]
    for k in (0.36, 0.9):
        y = r["y0"] + (r["y1"] - r["y0"]) * k
        for e in (-0.11, 0.11):
            fr.beam(fr.m, (s + e, y, 0.0), (s + e, y, gap + 0.06), 0.08, 0.08, color=STEEL, mat=PAINT)
        fr.box(fr.f, s - 0.24, s + 0.24, y - 0.16, y + 0.16, 0.0, 0.025, color=STEEL, mat=PAINT)
    for e in (-1, 1):
        fr.rod(fr.f, [(s, r["y1"] - 0.1, gap + 0.4), (s + e * min(1.6, fr.length / 3), r["y1"] + 0.9, 0.02)], 0.008, sides=3, color=(96, 98, 98), mat=METAL)
    return g


def alfreds(fr, key="alfreds"):
    """A microphone three and a half metres tall with the name across it."""
    g = Sign(key, "alfreds")
    w, h = 3.0, 3.55
    c, r = w / 2, 0.72
    mic = shapely.union_all([rect(c - r, 0.3 + r, c + r, h - r), disc(c, h - r, r, 44), disc(c, 0.3 + r, r, 44)])
    bar = rect(0, 1.42, w, 2.2)
    yoke = disc(c, 0.3 + r, r + 0.19, 44).difference(disc(c, 0.3 + r, r + 0.06, 44)).intersection(rect(0, -1, w, 1.2)).union(rect(c - 0.14, 0.0, c + 0.14, 0.2))
    s, gap, faces = hung(g, fr, key, w, h, thick=0.36, board=mic.union(bar), color=(206, 208, 206), edge=(60, 62, 66))
    for F in faces:
        F.paint(yoke, BLACK, -0.1, thick=0.1)
        F.line(circle(c, 0.3 + r, r + 0.12, 30, 196, 344), "peri", d=-0.05)
        dots = [disc(c + 0.3 * (k - (3 if j % 2 else 2) / 2), 0.52 + 0.21 * j, 0.07, 14) for j in range(15) for k in range(4 if j % 2 else 3)]
        holes = [q for q in dots if mic.buffer(-0.07).contains(q) and not q.intersects(rect(0, 1.02, w, 2.6))]
        F.paint(holes, (34, 36, 42), 0.004)
        F.line(np.asarray(mic.buffer(-0.035).exterior.simplify(0.002).coords)[:-1], "peri", d=0.03, closed=True, r=0.0105)
        for y, words, paint, gas in ((2.23, "LIVE MUSIC", (44, 128, 92), "yellow"), (1.05, "GREAT FOOD", (56, 100, 150), "mint")):
            F.paint(rect(c - r, y, c + r, y + 0.33).intersection(mic), paint, 0.006)
            F.text(words, c, y + 0.07, 0.19, "anton", WHITE, width=1.18, d=0.01, fine=True)
            F.script(words, c, y + 0.07, 0.19, "league-gothic", gas, width=1.18, r=0.0065)
        F.paint(bar, (170, 48, 42), 0.03, thick=0.03)
        F.text("ALFRED'S", c + 0.035, 1.52, 0.55, "archivo-black", (20, 18, 20), width=2.68, d=0.034)
        t = F.text("ALFRED'S", c, 1.555, 0.55, "archivo-black", WHITE, width=2.68, d=0.04)
        F.outline(t, "red", inset=-0.012, d=0.085, r=0.0095)
        edge(F, bar, 0.03, "red", d=0.075, r=0.0095)
    held(fr, key, s, gap, (0.42, 0.6), stay=2.0)
    return g


def dyers(fr, key="dyers"):
    """Five discs that light one after the other on a red fin."""
    g = Sign(key, "dyers")
    w, h = 1.4, 5.1
    c = 0.62
    fin = shapely.Polygon([(0.16, 0.7), (0.30, 1.2), (0.36, 2.2), (0.60, 3.9), (1.00, h - 0.08), (1.08, 3.4), (1.0, 0.7)])
    plate = rect(0.0, 0.34, w, 0.84)
    plate = rect(0.0, 0.34, w - 0.25, 0.84).union(disc(w - 0.25, 0.59, 0.25, 26))
    ys = [1.17 + 0.62 * k for k in range(5)]
    discs = [disc(c + 0.04 * k, y, 0.315 - 0.008 * k, 34) for k, y in enumerate(ys)]
    s, gap, faces = hung(g, fr, key, w, h, thick=0.22, board=shapely.union_all([fin, plate, *discs]), color=(186, 46, 42), edge=(120, 34, 32))
    faces[1].share = None
    for F in faces:
        m = mirror(F, w)
        for k, (y, ch) in enumerate(zip(ys, "SREYD")):
            x, r = F.u(c + 0.04 * k), 0.315 - 0.008 * k
            F.paint(disc(x, y, r, 34), WHITE, 0.03, thick=0.06)
            F.paint(disc(x, y, r - 0.028, 34), BLACK, 0.034)
            t = F.text(ch, x, y - 0.165, 0.33, "alfa-slab-one", WHITE, d=0.05)
            F.outline(t, "red", inset=-0.004, d=0.09, prog=SPELL, phase=(4 - k) * 16 + 7, r=0.0085)
        F.text("'", F.u(c - 0.2), ys[0] + 0.0, 0.33, "alfa-slab-one", WHITE, d=0.05, fine=True)
        # One green tube round the whole fin, crossing itself in a loop over the tip
        ring = smoothed([(0.12, 0.88), (0.25, 1.2), (0.30, 2.2), (0.54, 3.9), (0.9, h - 0.12), (1.04, h + 0.1), (1.16, h + 0.02), (1.08, h - 0.2), (1.13, 3.4), (1.08, 2.0), (1.06, 0.88)], 2)
        F.line([(F.u(x), y) for x, y in ring], "green", d=0.0, r=0.0105)
        F.paint(m(plate), (214, 210, 204), 0.03, thick=0.03)
        for words, y in (("BURGERS", 0.63), ("SINCE 1912", 0.42)):
            F.text(words, F.u(0.58), y, 0.125, "bebas-neue", (170, 40, 40), width=1.0, d=0.034, fine=True)
            F.script(words, F.u(0.58), y, 0.125, "bebas-neue", "red", width=1.0, r=0.006, d=0.07)
        for k in range(3):
            y0 = 0.40 + 0.075 * k
            F.line([(F.u(x), y) for x, y in smoothed([(1.1, y0), (1.3 + 0.03 * k, y0 + 0.02), (1.44, 0.59), (1.3 + 0.03 * k, 0.98 - y0 + 0.18), (1.1, 0.78 - 0.02 * k)], 2)], "ice", d=0.05, r=0.006)
        F.line([(F.u(x), y) for x, y in smoothed([(0.42, 0.3), (0.62, 0.05), (0.68, 0.0), (0.74, 0.05), (0.94, 0.3)], 1)], "green", d=0.0, r=0.009)
    held(fr, key, s, gap, (0.12, 0.72), stay=1.8)
    return g


def goblet(x, y, k=1.0):
    bowl = shapely.Polygon([*[(x + 0.17 * k * np.cos(a), y + 0.34 * k + 0.24 * k * np.sin(a)) for a in np.linspace(np.pi, 2 * np.pi, 14)], (x + 0.15 * k, y + 0.46 * k), (x - 0.15 * k, y + 0.46 * k)])
    return bowl, shapely.union_all([rect(x - 0.018 * k, y - 0.04 * k, x + 0.018 * k, y + 0.12 * k), rect(x - 0.09 * k, y - 0.06 * k, x + 0.09 * k, y - 0.03 * k)])


def wet_willies(fr, key="wetwillies"):
    """Round board on the corner towards Rufus Thomas Boulevard, read by people walking up from the arena."""
    g = Sign(key, "wet-willies")
    w, h = 2.7, 2.2
    c, cy, r = w / 2, 1.1, 1.08
    bar = shapely.union_all([rect(0.0, 1.16, w * 0.52, 1.66), rect(w * 0.48, 1.26, w, 1.76)])
    s, gap, faces = hung(g, fr, key, w, h, thick=0.4, board=disc(c, cy, r, 60).union(bar), color=(230, 232, 226), edge=(22, 22, 24))
    for F in faces:
        F.panel(disc(c, cy, r - 0.2, 50).difference(bar.buffer(0.03)), (236, 242, 255), 0.035, d=0.012)
        F.paint(rim(disc(c, cy, r, 60), 0.035), BLACK, 0.004)
        for q in (0.06, 0.12):
            for a0, a1 in ((36, 144), (186, 354)):
                F.line(circle(c, cy, r - q, 60, a0, a1), "green", r=0.0085)
        F.text("A BAR \u2022 A PARTY", c, cy, 0.15, "anton", (176, 60, 64), d=0.03, arc=(r - 0.34, 90), width=1.2, glow=False)
        F.text("AN INSTITUTION", c, cy, 0.13, "anton", (176, 60, 64), d=0.03, arc=(-(r - 0.16), 270), width=1.3, glow=False)
        F.paint(bar, (226, 230, 230), 0.04, thick=0.04)
        t = [*F.text("WET", 0.60, 1.25, 0.33, "limelight", (46, 116, 190), d=0.05, width=0.92), *F.text("WILLIE'S", 1.84, 1.35, 0.33, "limelight", (46, 116, 190), d=0.05, width=1.46)]
        F.outline(t, "ice", inset=-0.014, d=0.09)
        edge(F, bar, 0.025, "cream", d=0.08, r=0.0085)
        for x, col, gas in ((c - 0.60, (52, 118, 196), "blue"), (c - 0.21, (196, 50, 70), "ruby"), (c + 0.21, (226, 196, 34), "yellow"), (c + 0.60, (50, 156, 96), "green")):
            y = 0.60 if abs(x - c) > 0.4 else 0.46
            bowl, foot = goblet(x, y, 1.0)
            F.paint(bowl, col, 0.03, glow=False)
            F.paint(foot, (150, 156, 160), 0.03, glow=False)
            F.outline(bowl, gas, inset=0.0, d=0.07, r=0.0085)
            F.line([(x, y + 0.11), (x, y - 0.04)], gas, d=0.07)
    held(fr, key, s, gap, (0.5, 0.78), stay=2.0)
    return g


def tin_roof(fr, key="tinroof_vertical"):
    g = Sign(key, "tin-roof")
    w, h = 1.4, 4.4
    c = 0.62
    board = shapely.Polygon([(0.12, 0.55), (1.12, 0.55), (1.12, 3.55), *[(c + 0.5 * np.cos(a), 3.55 + 0.42 * np.sin(a)) for a in np.linspace(0, np.pi, 14)], (0.12, 3.55)])
    s, gap, faces = hung(g, fr, key, w, h, thick=0.24, board=board, color=(90, 20, 36), edge=(60, 18, 30))
    faces[1].share = None
    for F in faces:
        q = [(F.u(x), y) for x, y in along(np.asarray(board.buffer(-0.05).exterior.coords)[:-1], 0.13, True)]
        F.bulbs(q, "violet", r=0.026, prog=CHASE, n=4)
        x = F.u(c)
        for words, y, wide in (("Tin", 2.55, 0.62), ("Roof", 1.95, 0.8)):
            F.text(words, x, y, 0.5, "yellowtail", WHITE, d=0.01, width=wide)
            F.script(words, x, y, 0.5, "yellowtail", "clear", width=wide, r=0.009)
        o = disc(x, 1.38, 0.42, 36, ry=0.3)
        F.paint(o, (62, 118, 210), 0.006)
        F.line(np.asarray(o.exterior.coords)[:-1], "blue", closed=True)
        for words, y, wide in (("A LIVE", 1.46, 0.42), ("MUSIC", 1.31, 0.5), ("JOINT", 1.16, 0.42)):
            F.text(words, x, y, 0.12, "archivo-black", WHITE, d=0.012, width=wide)
        # A plain face under a white cap
        F.paint(disc(x, 3.42, 0.2, 24, ry=0.23), (226, 176, 140), 0.01)
        F.paint(shapely.union_all([disc(x, 3.56, 0.22, 20, ry=0.12), rect(x - 0.3, 3.5, x + 0.1, 3.55)]), WHITE, 0.016)
        F.line(circle(x, 3.42, 0.205, 26, 150, 390, ry=0.235), "cream")
        F.line(smoothed([(x - 0.3, 3.5), (x + 0.22, 3.52), (x + 0.2, 3.66), (x, 3.7), (x - 0.2, 3.66), (x - 0.22, 3.54)], 1), "clear")
        # The guitar neck that hangs down and curls outwards
        path = smoothed([(F.u(0.85), 0.62), (F.u(0.82), 0.3), (F.u(0.98), 0.05), (F.u(1.35), -0.02)], 3)
        neck = shapely.LineString(path)
        F.paint(neck.buffer(0.075, cap_style="flat"), BLACK, -0.06, thick=0.08, glow=False)
        for off in (-0.04, 0.0, 0.04):
            F.line(np.asarray(neck.offset_curve(off).coords), "clear", d=-0.03, r=0.004)
        F.line(np.asarray(neck.offset_curve(-0.1).coords), "red", d=-0.03)
    held(fr, key, s, gap, (0.2, 0.75), stay=1.6)
    return g


def peoples(fr, key="peoples"):
    g = Sign(key, "peoples")
    w, h = 2.4, 1.3
    s, gap, faces = hung(g, fr, key, w, h, thick=0.24, board=rect(0, 0, w, h).buffer(-0.1).buffer(0.1), color=(22, 24, 30), edge=(40, 42, 48))
    for F in faces:
        t = F.text("PE  PLE'S", w / 2 - 0.08, 0.6, 0.40, "anton", (170, 36, 40), width=1.72, turn=4)
        F.outline(t, "ruby", inset=0.0, r=0.0095)
        x, y = 0.73, 0.55
        hat = shapely.union_all([disc(x, y + 0.24, 0.23, 20, ry=0.06), shapely.Polygon([(x - 0.13, y + 0.24), (x + 0.13, y + 0.24), (x + 0.17, y + 0.58), (x - 0.17, y + 0.58)])])
        F.paint(hat, (50, 104, 190), 0.012)
        F.outline(hat, "sky", inset=0.0, r=0.0095)
        F.line([(x - 0.135, y + 0.34), (x + 0.135, y + 0.34)], "sky")
        F.line(circle(x, y + 0.1, 0.14, 18, 200, 340), "sky", r=0.0085)
        # A cue across the board, the hand and the ball at its foot
        for o in (0.0, 0.045):
            F.line([(0.34, 0.17 - o), (w - 0.18, 0.98 - o)], "amber", r=0.0095)
        F.paint(disc(0.3, 0.2, 0.13, 18, ry=0.1), (206, 224, 216), 0.012)
        F.line(circle(0.3, 0.2, 0.12, 18, ry=0.09), "aqua", closed=True)
        F.line(smoothed([(0.4, 0.3), (0.56, 0.32), (0.6, 0.22), (0.44, 0.16)], 1), "aqua")
        F.text("on Beale St.", w - 0.68, 0.27, 0.2, "yellowtail", (170, 36, 40), d=0.01, turn=6)
        F.script("on Beale St.", w - 0.68, 0.27, 0.2, "yellowtail", "ruby", turn=6, r=0.007)
    held(fr, key, s, gap, (0.3, 0.75), guys=False)
    return g


def withers(fr, key="withers"):
    g = Sign(key, "withers", "dusk")
    w, h = 0.7, 3.2
    board = shapely.Polygon([(0, 0.35), (w, 0.35), (w, 2.85), *[(w / 2 + w / 2 * np.cos(a), 2.85 + 0.32 * np.sin(a)) for a in np.linspace(0, np.pi, 12)], (0, 2.85)])
    s, gap, faces = hung(g, fr, key, w, h, thick=0.2, board=board, color=(24, 24, 28), edge=(50, 50, 54))
    for F in faces:
        for k, ch in enumerate("MUSEUM"):
            F.text(ch, w / 2, 2.5 - 0.39 * k, 0.28, "limelight", (238, 232, 216), d=0.01)
        for x in (0.07, w - 0.07):
            F.bulbs(along([(x, 0.42), (x, 2.85)], 0.13), "cream", r=0.02, prog=STEADY, phase=0)
        F.paint(rect(0.02, 0.0, w - 0.02, 0.3), WHITE, -0.05, thick=0.05)
        F.text("WITHERS", w / 2, 0.16, 0.085, "archivo-black", BLACK, d=-0.044, width=0.54, fine=True)
        F.text("COLLECTION", w / 2, 0.05, 0.065, "archivo-black", BLACK, d=-0.044, width=0.54, fine=True)
    held(fr, key, s, gap, (0.25, 0.85), guys=False)
    return g


def eel(fr, key="eel"):
    """A flat lozenge that points up into the street."""
    g = Sign(key, "eel-etc")
    w, h = 2.4, 1.3
    c = (w / 2, h / 2)
    tilt = 17
    lozenge = affinity.rotate(disc(*c, 1.2, 44, ry=0.33), tilt, origin=c)
    s, gap, faces = hung(g, fr, key, w, h, thick=0.14, board=lozenge, color=(82, 92, 102), edge=(60, 66, 72))
    faces[1].share = None
    for F in faces:
        a = tilt if F.wall_left else -tilt
        put = lambda x, y: tuple(affinity.rotate(shapely.Point(c[0] + x, c[1] + y), a, origin=c).coords[0])
        F.text("eel etc.", *put(-0.12, 0.0), 0.27, "yellowtail", (168, 208, 236), d=0.008, turn=a)
        F.text("FASHIONS", *put(0.12, -0.21), 0.14, "archivo-black", (196, 50, 46), d=0.008, width=1.0, turn=a)
        spots(F, (w / 2,), h + 0.2, 0.6, 240)
    held(fr, key, s, gap, (0.35, 0.6), guys=False)
    return g


def police(fr, key="police"):
    """Black fin before the storefront station, letters edged in turquoise."""
    g = Sign(key, "police", "night")
    w, h = 1.0, 5.85
    s, gap, faces = hung(g, fr, key, w, h, thick=0.24, color=(18, 20, 24), edge=(28, 30, 34))
    for F in faces:
        for k, ch in enumerate("POLICE"):
            t = F.text(ch, w / 2, h - 0.86 - 0.82 * k, 0.62, "rokkitt", (70, 190, 206), d=0.02, weight=800, width=0.6 if ch != "I" else 0.26)
            F.outline(t, "aqua", inset=0.012, d=0.05, r=0.0085)
        F.text("EDU", w / 2, 0.22, 0.2, "archivo-black", WHITE, d=0.01)
    held(fr, key, s, gap, (0.12, 0.5, 0.88), guys=False)
    return g


def handy_club(fr, key="handy_club"):
    """Rust-red box on the brick pier, its number on the narrow end."""
    g = Sign(key, "club-handy")
    w, h, thick = 2.4, 1.2, 0.34
    s, gap, faces = hung(g, fr, key, w, h, thick=thick, color=(106, 28, 24), edge=(78, 24, 22))
    for F in faces:
        F.text("CLUB HANDY", w / 2, 0.62, 0.38, "league-gothic", (150, 60, 40), width=2.06)
        F.script("CLUB HANDY", w / 2, 0.62, 0.38, "league-gothic", "red", width=2.06, r=0.0095)
        F.text("200 BEALE", w / 2, 0.16, 0.28, "league-gothic", (150, 60, 40), width=1.3)
        F.script("200 BEALE", w / 2, 0.16, 0.28, "league-gothic", "red", width=1.3, prog=FLICKER, phase=9, r=0.0085)
    r = LIST[key]
    E = Face(g, fr, fr.world(s - thick / 2, r["y0"], gap + r["w"]), fr.right, fr.face, thick, r["y1"] - r["y0"])
    E.board = rect(0, 0, thick, E.h)
    for k, ch in enumerate("200"):
        E.script(ch, thick / 2, E.h * 0.68 - 0.36 * k, 0.27, "league-gothic", "red", width=0.15, d=0.04)
    held(fr, key, s, gap, (0.2, 0.8), guys=False)
    return g


def insomnia(fr, key="insomnia"):
    """Lit plastic letters, not neon: violet faces in a pale rim."""
    g = Sign(key, "insomnia-cookies")
    r = LIST[key]
    w, h = 2.3, 0.8
    s = spot(fr, key, w / 2 + 0.1)
    F = Face(g, fr, fr.world(s - w / 2, r["y0"], 0.0), fr.right, fr.face, w, h)
    F.board = None
    g.floor = fr.y
    moon = disc(0.36, 0.4, 0.33, 34)
    F.paint(moon, (60, 40, 130), 0.05, thick=0.05)
    crescent = disc(0.36, 0.4, 0.25, 30).difference(disc(0.47, 0.46, 0.21, 26))
    F.paint(rim(moon, 0.045), WHITE, 0.055)
    F.paint(crescent, WHITE, 0.055)
    F.panel(crescent, (226, 226, 255), 0.09, d=0.07)
    F.panel(rim(moon, 0.045), (190, 186, 255), 0.08, d=0.07)
    for words, y in (("insomnia", 0.44), ("cookies", 0.08)):
        t = shapely.union_all(F.text(words, 0.82, y, 0.31, "righteous", (206, 200, 236), align="left", d=0.05, thick=0.05, width=1.44 if words == "insomnia" else 1.22))
        F.panel(t.difference(t.buffer(-0.012)), (220, 224, 255), 0.12, d=0.066)
        F.panel(t.buffer(-0.012), (128, 74, 255), 0.05, d=0.066)
    return g


def gift_shop(fr, key="beale_st_gifts"):
    """Round board with a wide bar on the end of the brick fin, notes of glass round its top."""
    g = Sign(key, "handy-park-gifts")
    w, h = 2.1, 2.0
    c, cy, r = w / 2, 0.92, 0.84
    bar = rect(0.0, 0.62, w, 1.3).buffer(-0.08).buffer(0.08)
    s, gap, faces = hung(g, fr, key, w, h, thick=0.26, board=disc(c, cy, r, 56).union(bar), color=(78, 124, 178), edge=(40, 70, 116))
    for F in faces:
        F.paint(disc(c, cy, 0.6, 48).difference(rect(0, -1, w, 1.2)), (214, 88, 48), 0.006)
        for x in (-0.3, -0.1, 0.1, 0.3):
            F.paint([disc(c + x, 1.36, 0.035, 12), rect(c + x + 0.022, 1.36, c + x + 0.034, 1.48)], WHITE, 0.01, fine=True)
        F.text("HOME OF THE BLUES", c, cy, 0.13, "limelight", (232, 230, 222), d=0.01, arc=(0.65, 90), width=1.4)
        F.paint(bar, (102, 154, 200), 0.03, thick=0.03)
        t = F.text("BEALE ST.", c, 0.72, 0.48, "bevan", (234, 232, 226), d=0.036, width=1.82)
        F.outline(t, "salmon", inset=-0.006, d=0.075, r=0.007)
        F.text("GIFTS", c, 0.27, 0.22, "limelight", (232, 230, 222), d=0.01, width=0.76)
        F.outline(F.text("GIFTS", c, 0.27, 0.22, "limelight", None, width=0.76), "salmon", inset=-0.006, r=0.006)
        edge(F, bar, 0.0, "salmon", d=0.05)
        F.line(circle(c, cy, r + 0.02, 50, 206, 334), "salmon", d=0.0)
        F.line(circle(c, cy, r + 0.02, 50, 26, 154), "salmon", d=0.0)
        for k, a in enumerate((150, 126, 102, 78, 54, 30)):
            x, y = c + (r + 0.15) * np.cos(np.radians(a)), cy + (r + 0.13) * np.sin(np.radians(a))
            F.line([(x - 0.03, y - 0.05), (x - 0.03, y + 0.07), (x + 0.05, y + 0.05)], "clear", d=0.0, prog=TWINKLE, phase=k * 16 + 5, r=0.006)
            F.line(circle(x - 0.055, y - 0.05, 0.026, 8), "clear", d=0.0, prog=TWINKLE, phase=k * 16 + 5, closed=True, r=0.006)
    held(fr, key, s, gap, (0.35, 0.6), guys=False)
    return g


def docks(fr, key="docks"):
    """A small wooden plaque on a scroll, seen by the light of the square lantern above it."""
    g = Sign(key, "docks-off-5th", "dusk")
    w, h = 1.2, 0.8
    s, gap, faces = hung(g, fr, key, w, h, thick=0.06, board=disc(w / 2, h / 2, w / 2, 36, ry=h / 2), color=(196, 176, 136), edge=(120, 96, 64), mat=WOOD)
    r = LIST[key]
    y = r["y1"] + 0.12
    for F in faces:
        F.paint(rim(F.board, 0.03), (60, 48, 36), 0.004)
        F.text("DOCKS", w / 2, 0.40, 0.21, "alfa-slab-one", (30, 28, 28), width=0.82)
        F.text("OFF 5TH", w / 2, 0.17, 0.155, "alfa-slab-one", (30, 28, 28), width=0.62)
    hook(fr, s, y, gap + r["w"] + 0.05, drop=0.12, at=(0.3, 0.8))
    c = fr.at(s, y + 0.42, 0.24)
    fr.f.box(c, (0.24, 0.36, 0.24), yaw=fr.yaw, color=(255, 206, 140), mat=LAMP, light=0.6, prog=WITH_LAMPS)
    for q, a in ((0.21, 0.3), (-0.2, 0.28)):
        fr.f.box(c + [0, q, 0], (a, 0.05, a), yaw=fr.yaw, color=BLACK, mat=PAINT)
    p = c + [fr.block.origin[0], 0, -fr.block.origin[1]]
    g.tube([p + fr.face * 0.14], "bulb", 0.05, STEADY)
    for F in faces:
        q = F.at(w / 2, h + 0.35, 0.35)
        aim = F.at(w / 2, h * 0.4, 0.0) - q
        g.lamp(q, 90, "bulb", face=aim / np.linalg.norm(aim))
    return g


# The arches over the street -----------------------------------------------------------------
def arch_sign(block, key, a, c, y):
    """Lattice arch between two posts. a, c: posts from left to right for people outside the district.

    Posts 6.3 m high, truss 0.6 m deep that rises 0.8 m towards the middle, letters 0.9 m high in front of it, a black
    board with the smaller line below them.
    """
    fr = Front(block, a, c, y)
    b, f = block.m, block.f
    L, black = fr.length, (26, 27, 30)
    rise = lambda s: 0.8 * (1 - ((s - L / 2) / (L / 2)) ** 2)
    top = lambda s: 5.9 + rise(s)
    kw = {"color": black, "mat": PAINT}
    for s in (0.0, L):
        fr.box(b, s - 0.15, s + 0.15, -0.4, 6.3, -0.15, 0.15, skip=("-y",), **kw)
        fr.box(f, s - 0.27, s + 0.27, 0.0, 0.06, -0.27, 0.27, **kw)
        fr.box(f, s - 0.18, s + 0.18, 6.3, 6.36, -0.18, 0.18, **kw)
    n = 20 if L > 12 else 16
    xs = np.linspace(0.15, L - 0.15, n + 1)
    for o in (-0.2, 0.2):
        for d in (0.0, 0.6):
            for p, q in zip(xs[:-1], xs[1:]):
                fr.beam(b, (p, top(p) - d, o), (q, top(q) - d, o), 0.07, 0.07, **kw)
        for k in range(n):
            p, q = (xs[k], xs[k + 1]) if k % 2 == 0 else (xs[k + 1], xs[k])
            fr.beam(f, (p, top(p) - 0.6, o), (q, top(q), o), 0.045, 0.045, **kw)
    for p in xs[::2]:
        for d in (0.0, 0.6):
            fr.beam(f, (p, top(p) - d, -0.2), (p, top(p) - d, 0.2), 0.045, 0.045, **kw)
    signs = []
    back = Front(block, c, a, y)
    span = L - 1.9
    R = ((span / 2) ** 2 + 0.8 ** 2) / 1.6  # letters run from 6.4 m at their ends to 7.2 m in the middle
    deg = lambda x: 90 - np.degrees(x / R)
    for front, low, name in ((fr, "MEMPHIS", key), (back, "BEALE STREET", key + "_in")):
        g = Sign(name, "arch", "night", lift=0.7)
        g.floor = y
        y0 = 5.2
        F = Face(g, front, front.world((L - span) / 2, y0, 0.36), front.right, front.face, span, 2.1)
        m, base = span / 2, 6.3 - y0
        put = lambda words, x, cap, wide, dy=0.0: F.text(words, m, base + dy - R, cap, "archivo-black", None, width=wide, arc=(R + 0.0, deg(x)))
        if low == "MEMPHIS":
            t = put("BEALE STREET", 0.0, 0.9, span - 0.2)
        else:
            a_, b_ = span * 0.36, span * 0.37
            t = [*put("HOME", -span / 2 + a_ / 2 + 0.1, 0.9, a_), *put("OF", -0.35, 0.36, 0.72, 0.5), *put("THE", -0.35, 0.36, 0.95, 0.04), *put("BLUES", span / 2 - b_ / 2 - 0.1, 0.9, b_)]
        shell = shapely.union_all([q.buffer(0.06, join_style="round", quad_segs=3) for q in t])
        F.board = shell
        F.paint(shell, (206, 214, 220), 0.0, thick=0.2, edge=(190, 198, 206), back=(24, 25, 28))
        faces = shapely.union_all(t)
        F.paint(faces, (52, 132, 204), 0.012)
        F.panel(faces.buffer(-0.012), (38, 96, 255), 0.030, d=0.02)
        F.outline(t, "ice", inset=0.012, d=0.06, r=0.009)
        F.outline(t, "sky", inset=0.062, d=0.06, least=0.5, r=0.008)
        plate = rect(m - 2.15, 5.5 - y0, m + 2.15, 6.2 - y0)
        F.paint(plate, (28, 30, 34), 0.02, thick=0.24, back=(24, 25, 28))
        F.text(low, m, 5.66 - y0, 0.38, "josefin-sans", (238, 238, 232), weight=700, width=2.7 if low == "MEMPHIS" else 3.3, d=0.026)
        F.board = shapely.union_all([shell, plate])
        for e in (-1, 1):
            F.bulbs([(m + e * 1.93, 5.85 - y0)], "bulb", r=0.07, prog=STEADY, phase=0)
        signs.append(g)
    return signs


def post_figure(block, key, p, y, along_, kind):
    """A guitar or a guitar player bent from rope light, as tall as a man, under the arm of a lamp post."""
    g = Sign(key, "street", "night", lift=0.4)
    a = np.asarray(p, float)
    t = np.asarray(along_, float)
    fr = Front(block, a, a + t, y)
    r = LIST["lamppost_guitars"]
    F = Face(g, fr, fr.world(0.18, r["y0"], 0.0), fr.right, fr.face, 0.9, 2.2, k=(r["w"] / 0.9, (r["y1"] - r["y0"]) / 2.2))
    F.board = None
    g.floor = y
    line = lambda pts, closed=False: F.line(smoothed(pts, 2, closed), "cream", r=0.011, d=0.0, closed=closed)
    if kind == "guitar":
        body = [(0.45, 0.0), (0.12, 0.08), (0.04, 0.38), (0.2, 0.62), (0.16, 0.86), (0.33, 1.0), (0.57, 1.0), (0.74, 0.86), (0.7, 0.62), (0.86, 0.38), (0.78, 0.08)]
        line(body, True)
        F.line(circle(0.45, 0.62, 0.11, 16), "cream", r=0.011, d=0.0, closed=True)
        for x in (0.41, 0.49):
            F.line([(x, 0.74), (x, 1.82)], "cream", r=0.011, d=0.0)
        F.line([(0.38, 1.84), (0.36, 2.16), (0.54, 2.16), (0.52, 1.84)], "cream", r=0.011, d=0.0, closed=True)
    else:
        F.line(circle(0.42, 2.02, 0.12, 16), "cream", r=0.011, d=0.0, closed=True)
        F.line([(0.24, 2.08), (0.62, 2.1)], "cream", r=0.011, d=0.0)
        line([(0.42, 1.88), (0.34, 1.4), (0.4, 1.02), (0.22, 0.5), (0.26, 0.02), (0.1, 0.0)])
        line([(0.4, 1.02), (0.58, 0.55), (0.52, 0.04), (0.68, 0.0)])
        line([(0.4, 1.78), (0.16, 1.45), (0.4, 1.22)])
        line([(0.42, 1.76), (0.66, 1.5), (0.86, 1.62)])
        line([(0.2, 1.16), (0.36, 1.02), (0.5, 1.16), (0.44, 1.34), (0.28, 1.36)], True)
        F.line([(0.46, 1.28), (0.94, 1.68)], "cream", r=0.011, d=0.0)
    for h in (r["y0"] + 0.1, r["y1"] - 0.08):
        fr.beam(fr.f, (0.0, h, 0), (0.58, h, 0), 0.03, 0.03, color=(60, 84, 70), mat=PAINT)
    return g


# Tubes in windows ---------------------------------------------------------------------------
def window_neon(fr, key, place, s, y, items, out, mode="open"):
    """Small neons behind the glass: items (kind, words, x, y, cap, font, gas...) around the point s, y on the wall."""
    g = Sign(key, place, mode)
    F = Face(g, fr, fr.world(s, y, out), fr.right, fr.face, 1.0, 1.0)
    F.board = None
    g.floor = fr.y
    for kind, *q in items:
        if kind == "script":
            words, x, v, cap, font, gas, *more = q
            F.script(words, x, v, cap, font, gas, r=0.005, d=0.0, **(more[0] if more else {}))
        elif kind == "outline":
            words, x, v, cap, font, gas, *more = q
            t = F.text(words, x, v, cap, font, None, **(more[0] if more else {}))
            F.outline(t, gas, inset=0.0, r=0.005, d=0.0)
        elif kind == "oval":
            x, v, rx, ry, gas = q
            F.line(circle(x, v, rx, 36, ry=ry), gas, r=0.005, d=0.0, closed=True)
        elif kind == "box":
            x0, v0, x1, v1, gas = q
            F.line(np.asarray(rect(x0, v0, x1, v1).buffer(-0.03).buffer(0.03).exterior.coords)[:-1], gas, r=0.005, d=0.0, closed=True)
        elif kind == "line":
            pts, gas, *closed = q
            F.line(pts, gas, r=0.005, d=0.0, closed=bool(closed))
    return g
