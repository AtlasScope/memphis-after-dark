"""The signs from B.B. King Boulevard to Fourth Street, the arches over both ends and the figures on the lamp posts."""
import numpy as np
import shapely
from shapely import affinity

from kit import IRON, Front, arched, rect
from mesh_format import CONCRETE, LAMP, METAL, PAINT, WITH_LAMPS, WOOD
from neon import BREATHE, CHASE, FLICKER, SPELL, STEADY, SWAP, TWINKLE, Face, Sign, along, blade, circle, flat_sign, hangers, smoothed
from signs_west import CREAM, LIST, disc, edge, hook, rim, spot, spots

BLACK = (24, 24, 26)
WHITE = (230, 230, 224)


def shamrock(x, y, r):
    leaves = [disc(x + r * 0.62 * np.cos(np.radians(a)), y + r * 0.62 * np.sin(np.radians(a)), r * 0.47, 22) for a in (90, 210, 330)]
    leaves += [shapely.Polygon([(x, y), (x + r * 0.5 * np.cos(np.radians(a - 40)), y + r * 0.5 * np.sin(np.radians(a - 40))), (x + r * 0.5 * np.cos(np.radians(a + 40)), y + r * 0.5 * np.sin(np.radians(a + 40)))]) for a in (90, 210, 330)]
    stem = shapely.Polygon([(x - 0.05 * r, y), (x + 0.07 * r, y), (x + 0.26 * r, y - 1.12 * r), (x + 0.10 * r, y - 1.16 * r)])
    return shapely.union_all([*leaves, stem])


def silky_front(fr, key="silky_front"):
    s, y0 = spot(fr, key), LIST[key]["y0"]
    g = Sign(key, "silky-osullivans")
    w, h = 2.0, 3.0
    c = w / 2
    faces = blade(g, fr, s, y0, w, h, gap=0.2, thick=0.3, color=(226, 228, 216), edge=(46, 96, 64))
    for F in faces:
        F.paint(rim(rect(0, 0.52, w, h), 0.07), (40, 108, 66), 0.004)
        leaf = shamrock(c, 2.02, 0.82)
        F.paint(leaf, (30, 132, 66), 0.006)
        F.outline(leaf, "green", inset=0.02, d=0.05)
        F.outline(leaf, "green", inset=0.075, d=0.05, least=0.5)
        a = F.text("Silky", c, 2.1, 0.42, "lobster", (236, 200, 66), d=0.014)
        b = F.text("O'Sullivan's", c, 1.66, 0.34, "lobster", (236, 200, 66), d=0.014, width=1.68)
        F.outline(a, "yellow", inset=-0.006)
        F.outline(b, "yellow", inset=-0.006)
        F.text("SOUTHERN FUN", c, 0.84, 0.17, "alegreya-sc", (34, 104, 62), weight=800, width=1.45)
        F.text("183 Beale", c, 0.62, 0.13, "yellowtail", (34, 104, 62))
        F.paint(rect(0.03, 0.05, w - 0.03, 0.46), (184, 36, 40), 0.004)
        F.text("FOOD \u00b7 MUSIC \u00b7 FUN", c, 0.16, 0.19, "anton", WHITE, width=1.75, d=0.01)
        edge(F, rect(0.03, 0.05, w - 0.03, 0.46), 0.03, "red")
    hangers(fr, s, y0, w, h, gap=0.2, arms=(0.3, 0.92), stay=1.8)
    return g


def alfreds(fr, s, key="alfreds"):
    """A microphone three metres tall with the name across it; hangs beside the first window of the grey half."""
    y0 = LIST[key]["y0"]
    g = Sign(key, "alfreds")
    w, h = 2.6, 3.55
    c, r = w / 2, 0.62
    mic = shapely.union_all([rect(c - r, 0.3 + r, c + r, h - r), disc(c, h - r, r, 44), disc(c, 0.3 + r, r, 44)])
    bar = rect(0, 1.42, w, 2.18)
    yoke = disc(c, 0.3 + r, r + 0.17, 44).difference(disc(c, 0.3 + r, r + 0.06, 44)).intersection(rect(0, -1, w, 1.2)).union(rect(c - 0.12, 0.0, c + 0.12, 0.2))
    faces = blade(g, fr, s, y0, w, h, gap=0.1, thick=0.34, board=mic.union(bar), color=(214, 216, 214), edge=(60, 62, 66))
    for F in faces:
        F.paint(yoke, BLACK, -0.1, thick=0.1)
        dots = [disc(c + 0.27 * (k - (3 if j % 2 else 2) / 2 * 1.0) * 1.0, 0.52 + 0.21 * j, 0.062, 14) for j in range(15) for k in range(4 if j % 2 else 3)]
        holes = [q for q in dots if mic.buffer(-0.07).contains(q) and not q.intersects(rect(0, 1.02, w, 2.55))]
        F.paint(holes, (40, 42, 46), 0.004)
        F.line(np.asarray(mic.buffer(-0.035).exterior.simplify(0.002).coords)[:-1], "sky", d=0.03, closed=True)
        for y, words, paint, gas, wide in ((2.2, "LIVE MUSIC", (34, 116, 74), "lime", 0.98), (1.08, "GREAT FOOD", (52, 98, 170), "aqua", 0.98)):
            F.paint(rect(c - r, y, c + r, y + 0.32).intersection(mic), paint, 0.006)
            F.text(words, c, y + 0.075, 0.17, "anton", WHITE, width=wide, d=0.01, fine=True)
            F.script(words, c, y + 0.075, 0.17, "league-gothic", gas, width=wide, r=0.0055)
        F.paint(bar, (180, 42, 38), 0.03, thick=0.03)
        F.text("ALFRED'S", c + 0.03, 1.53, 0.53, "archivo-black", (20, 20, 22), width=2.3, d=0.034)
        t = F.text("ALFRED'S", c, 1.56, 0.53, "archivo-black", WHITE, width=2.3, d=0.04)
        F.outline(t, "red", inset=0.02, d=0.085, spell=False)
        F.outline(t, "orange", inset=0.06, d=0.085, least=0.35)
        edge(F, bar, 0.03, "red", d=0.075)
    hangers(fr, s, y0, w, h, gap=0.1, arms=(0.42, 0.6), stay=2.0)
    return g


def dyers(fr, key="dyers"):
    """Five discs that light one after the other on a red fin."""
    s, y0 = spot(fr, key), LIST[key]["y0"]
    g = Sign(key, "dyers")
    w, h = 1.4, 5.1
    c = 0.62
    fin = shapely.Polygon([(0.16, 0.7), (0.34, 1.2), (0.42, 2.2), (0.75, 3.9), (1.08, h), (1.06, 3.4), (0.98, 0.7)])
    plate = rect(0.0, 0.36, w, 0.82).buffer(-0.09).buffer(0.09)
    ys = [1.17 + 0.62 * k for k in range(5)]
    discs = [disc(c + 0.03 * k, y, 0.315 - 0.008 * k, 34) for k, y in enumerate(ys)]
    faces = blade(g, fr, s, y0, w, h, gap=0.3, thick=0.2, board=shapely.union_all([fin, plate, *discs]), color=(186, 52, 46), edge=(120, 34, 32))
    faces[1].share = None
    for F in faces:
        m = lambda q: q if F.wall_left else affinity.scale(q, -1, 1, origin=(w / 2, 0))
        for k, (y, ch) in enumerate(zip(ys, "S'REYD".replace("'", ""))):
            x, r = F.u(c + 0.03 * k), 0.315 - 0.008 * k
            F.paint(disc(x, y, r, 34), WHITE, 0.03, thick=0.06)
            F.paint(disc(x, y, r - 0.02, 34), BLACK, 0.034)
            t = F.text(ch, x, y - 0.165, 0.33, "alfa-slab-one", WHITE, d=0.05)
            F.outline(t, "red", inset=0.015, d=0.09, prog=SPELL, phase=(4 - k) * 16 + 7)
            F.line(circle(x, y, r - 0.012, 40), "white", d=0.07, prog=SPELL, phase=(4 - k) * 16 + 7, closed=True)
        F.text("'", F.u(c - 0.21), ys[0] + 0.0, 0.33, "alfa-slab-one", WHITE, d=0.05, fine=True)
        F.line([(F.u(x), y) for x, y in ((1.0, 0.9), (1.09, 3.4), (1.10, h + 0.1), (0.72, 3.9))], "yellow")
        F.line([(F.u(x), y) for x, y in ((0.2, 0.86), (0.30, 1.2), (0.38, 2.2), (0.70, 3.86))], "green")
        F.paint(m(plate), (206, 200, 200), 0.03, thick=0.03)
        for y in (0.41, 0.59, 0.77):
            F.line([(0.08, y), (w - 0.08, y)], "rose", d=0.05, r=0.006)
        for words, y in (("BURGERS", 0.635), ("SINCE 1912", 0.445)):
            F.text(words, w / 2, y, 0.115, "bebas-neue", (170, 40, 40), width=1.1, d=0.034, fine=True)
            F.script(words, w / 2, y, 0.115, "bebas-neue", "red", width=1.1, r=0.0055, d=0.07)
        for k in range(3):
            F.line([(F.u(x), y) for x, y in smoothed([(w - 0.08, 0.40 + 0.05 * k), (w + 0.05 + 0.03 * k, 0.45 + 0.03 * k), (w + 0.05 + 0.03 * k, 0.70 - 0.03 * k), (w - 0.08, 0.78 - 0.05 * k)], 2)], "sky", d=0.04)
        F.line([(F.u(x), y) for x, y in smoothed([(0.5, 0.32), (0.64, 0.05), (0.7, 0.0), (0.76, 0.05), (0.9, 0.32)], 1)], "green", d=0.0)
    hangers(fr, s, y0, w, h, gap=0.3, arms=(0.12, 0.72), stay=1.8)
    return g


def goblet(x, y, k=1.0):
    bowl = shapely.Polygon([*[(x + 0.17 * k * np.cos(a), y + 0.34 * k + 0.24 * k * np.sin(a)) for a in np.linspace(np.pi, 2 * np.pi, 14)], (x + 0.15 * k, y + 0.46 * k), (x - 0.15 * k, y + 0.46 * k)])
    return bowl, shapely.union_all([rect(x - 0.018 * k, y - 0.04 * k, x + 0.018 * k, y + 0.12 * k), rect(x - 0.09 * k, y - 0.06 * k, x + 0.09 * k, y - 0.03 * k)])


def wet_willies(fr, s, key="wetwillies"):
    """Round board on the corner towards Rufus Thomas Boulevard, read by people walking up from the arena."""
    y0 = LIST[key]["y0"]
    g = Sign(key, "wet-willies")
    w, h = 3.0, 2.7
    c, cy, r = w / 2, 1.33, 1.24
    bar = affinity.rotate(rect(0.0, 1.42, w, 2.14).buffer(-0.1).buffer(0.1), 4, origin=(c, 1.8))
    faces = blade(g, fr, s, y0, w, h, gap=0.12, thick=0.4, board=disc(c, cy, r, 60).union(bar), color=(228, 228, 222), edge=(26, 26, 28))
    for F in faces:
        F.panel(disc(c, cy, r - 0.14, 50).difference(bar.buffer(0.03)), (236, 240, 255), 0.07, d=0.012)
        F.paint(rim(disc(c, cy, r, 60), 0.05), BLACK, 0.004)
        F.line(circle(c, cy, r - 0.03, 60, 25, 155), "green")
        F.line(circle(c, cy, r - 0.03, 60, 205, 335), "green")
        F.text("A BAR \u2022 A PARTY", c, cy, 0.17, "anton", (196, 40, 40), d=0.03, arc=(r - 0.27, 90), width=1.5, glow=False)
        F.text("AN INSTITUTION", c, cy, 0.17, "anton", (196, 40, 40), d=0.03, arc=(-(r - 0.09), 270), width=1.6, glow=False)
        F.paint(bar, (38, 96, 160), 0.04, thick=0.04)
        F.paint(rim(bar, 0.035), WHITE, 0.044)
        t = F.text("WET WILLIE'S", c - 0.02, 1.62, 0.42, "limelight", (232, 236, 236), d=0.05, width=2.55, turn=4)
        t = [affinity.translate(q, 0, 0) for q in t]
        F.outline(t, "ice", inset=-0.008, d=0.09)
        edge(F, bar, 0.02, "blue", d=0.08)
        for x, col, gas in ((c - 0.72, (52, 104, 196), "blue"), (c - 0.25, (196, 40, 74), "ruby"), (c + 0.25, (228, 190, 40), "yellow"), (c + 0.72, (46, 156, 88), "green")):
            y = 0.80 if abs(x - c) > 0.4 else 0.62
            bowl, foot = goblet(x, y, 1.12)
            F.paint(bowl, col, 0.03, glow=False)
            F.paint(foot, (150, 156, 160), 0.03, glow=False)
            F.outline(bowl, gas, inset=0.0, d=0.07)
            F.line([(x, y + 0.12), (x, y - 0.04)], gas, d=0.07)
    hangers(fr, s, y0, w, h, gap=0.12, arms=(0.5, 0.78), stay=2.2)
    return g


def tin_roof(fr, key="tinroof_vertical"):
    s, y0 = spot(fr, key), LIST[key]["y0"]
    g = Sign(key, "tin-roof")
    w, h = 1.4, 4.4
    c = 0.62
    board = shapely.Polygon([(0.12, 0.55), (1.12, 0.55), (1.12, 3.55), *[(c + 0.5 * np.cos(a), 3.55 + 0.42 * np.sin(a)) for a in np.linspace(0, np.pi, 14)], (0.12, 3.55)])
    faces = blade(g, fr, s, y0, w, h, gap=0.12, thick=0.24, board=board, color=(84, 22, 38), edge=(60, 18, 30))
    faces[1].share = None
    for F in faces:
        q = [(F.u(x), y) for x, y in along(np.asarray(board.buffer(-0.05).exterior.coords)[:-1], 0.13, True)]
        F.bulbs(q, "violet", r=0.026, prog=CHASE, n=4)
        x = F.u(c)
        for words, y, wide in (("Tin", 2.55, 0.62), ("Roof", 1.95, 0.8)):
            F.text(words, x, y, 0.5, "yellowtail", WHITE, d=0.01, width=wide)
            F.script(words, x, y, 0.5, "yellowtail", "white", width=wide)
        o = disc(x, 1.38, 0.42, 36, ry=0.3)
        F.paint(o, (46, 96, 178), 0.006)
        F.line(np.asarray(o.exterior.coords)[:-1], "sky", closed=True)
        for words, y, wide in (("A LIVE", 1.46, 0.42), ("MUSIC", 1.31, 0.5), ("JOINT", 1.16, 0.42)):
            F.text(words, x, y, 0.12, "archivo-black", WHITE, d=0.012, width=wide)
        # A plain face under a white cap
        F.paint(disc(x, 3.42, 0.2, 24, ry=0.23), (226, 176, 140), 0.01)
        F.paint(shapely.union_all([disc(x, 3.56, 0.22, 20, ry=0.12), rect(x - 0.3, 3.5, x + 0.1, 3.55)]), WHITE, 0.016)
        F.line(circle(x, 3.42, 0.205, 26, 150, 390, ry=0.235), "cream")
        F.line(smoothed([(x - 0.3, 3.5), (x + 0.22, 3.52), (x + 0.2, 3.66), (x, 3.7), (x - 0.2, 3.66), (x - 0.22, 3.54)], 1), "white")
        # The guitar neck that hangs down and curls outwards
        path = smoothed([(F.u(0.85), 0.62), (F.u(0.82), 0.3), (F.u(0.98), 0.05), (F.u(1.35), -0.02)], 3)
        neck = shapely.LineString(path)
        F.paint(neck.buffer(0.075, cap_style="flat"), BLACK, -0.06, thick=0.08, glow=False)
        for off in (-0.04, 0.0, 0.04):
            F.line(np.asarray(neck.offset_curve(off).coords), "white", d=-0.03, r=0.004)
        F.line(np.asarray(neck.offset_curve(-0.1).coords), "red", d=-0.03)
    hangers(fr, s, y0, w, h, gap=0.12, arms=(0.2, 0.75), stay=1.6)
    return g


def peoples(fr, key="peoples"):
    s, y0 = spot(fr, key), LIST[key]["y0"]
    g = Sign(key, "peoples")
    w, h = 2.1, 1.05
    faces = blade(g, fr, s, y0, w, h, gap=0.12, thick=0.24, board=rect(0, 0, w, h).buffer(-0.08).buffer(0.08), color=(22, 24, 30), edge=(40, 42, 48))
    for F in faces:
        t = F.text("PE  PLE'S", w / 2 - 0.1, 0.44, 0.34, "anton", (190, 40, 38), width=1.45, turn=4)
        F.outline(t, "red", inset=0.0)
        x = 0.62
        hat = shapely.union_all([disc(x, 0.62, 0.2, 20, ry=0.05), shapely.Polygon([(x - 0.12, 0.62), (x + 0.12, 0.62), (x + 0.15, 0.92), (x - 0.15, 0.92)])])
        F.paint(hat, (56, 110, 190), 0.012)
        F.outline(hat, "sky", inset=0.0)
        F.line([(x - 0.125, 0.7), (x + 0.125, 0.7)], "sky")
        F.line(circle(x, 0.5, 0.13, 18, 200, 340), "red")
        F.line([(0.22, 0.14), (w - 0.16, 0.8)], "gold")
        F.line([(0.24, 0.10), (w - 0.16, 0.77)], "yellow")
        cube = affinity.rotate(rect(0.1, 0.1, 0.27, 0.27), 20)
        F.paint(cube, (190, 226, 206), 0.012)
        F.outline(cube, "aqua", inset=0.0)
        F.text("on Beale St.", w - 0.62, 0.2, 0.17, "yellowtail", (200, 60, 50), d=0.01, turn=6)
        F.script("on Beale St.", w - 0.62, 0.2, 0.17, "yellowtail", "red", turn=6, r=0.006)
    hangers(fr, s, y0, w, h, gap=0.12, arms=(0.5,))
    return g


def withers(fr, key="withers"):
    s, y0 = spot(fr, key), LIST[key]["y0"]
    g = Sign(key, "withers", "dusk")
    w, h = 0.7, 3.2
    board = shapely.Polygon([(0, 0.35), (w, 0.35), (w, 2.85), *[(w / 2 + w / 2 * np.cos(a), 2.85 + 0.32 * np.sin(a)) for a in np.linspace(0, np.pi, 12)], (0, 2.85)])
    faces = blade(g, fr, s, y0, w, h, gap=0.2, thick=0.2, board=board, color=(24, 24, 28), edge=(50, 50, 54))
    for F in faces:
        for k, ch in enumerate("MUSEUM"):
            F.text(ch, w / 2, 2.5 - 0.39 * k, 0.28, "limelight", (238, 232, 216), d=0.01)
        for x in (0.07, w - 0.07):
            F.bulbs(along([(x, 0.42), (x, 2.85)], 0.13), "cream", r=0.02, prog=STEADY, phase=0)
        F.paint(rect(0.02, 0.0, w - 0.02, 0.3), WHITE, -0.05, thick=0.05)
        F.text("WITHERS", w / 2, 0.16, 0.085, "archivo-black", BLACK, d=-0.044, width=0.54, fine=True)
        F.text("COLLECTION", w / 2, 0.05, 0.065, "archivo-black", BLACK, d=-0.044, width=0.54, fine=True)
    hangers(fr, s, y0, w, h, gap=0.2, arms=(0.25, 0.85), guys=False)
    return g


def eel(fr, key="eel"):
    s, y0 = spot(fr, key), LIST[key]["y0"]
    g = Sign(key, "eel-etc")
    w, h = 2.3, 0.95
    lozenge = affinity.rotate(disc(w / 2, h / 2, w / 2, 40, ry=0.3), 7, origin=(w / 2, h / 2))
    faces = blade(g, fr, s, y0, w, h, gap=0.12, thick=0.14, board=lozenge, color=(82, 92, 102), edge=(60, 66, 72))
    for F in faces:
        F.text("eel etc.", w / 2 - 0.1, 0.48, 0.24, "yellowtail", (168, 208, 236), d=0.008, turn=7)
        F.text("FASHIONS", w / 2 + 0.12, 0.27, 0.13, "archivo-black", (196, 50, 46), d=0.008, width=0.9, turn=7)
        spots(F, (w / 2,), h + 0.3, 0.6, 240)
    hangers(fr, s, y0, w, h, gap=0.12, arms=(0.5,), guys=False)
    return g


def police(fr, s, key="police"):
    y0 = LIST[key]["y0"]
    g = Sign(key, "police", "night")
    w, h = 0.8, 4.3
    faces = blade(g, fr, s, y0, w, h, gap=0.15, thick=0.22, color=(20, 22, 26), edge=(28, 30, 34))
    for F in faces:
        for k, ch in enumerate("POLICE"):
            t = F.text(ch, w / 2, h - 0.68 - 0.6 * k, 0.46, "rokkitt", (90, 200, 214), d=0.02, weight=800)
            F.outline(t, "aqua", inset=0.012, d=0.05)
        F.text("EDU", w / 2, 0.16, 0.16, "archivo-black", WHITE, d=0.01)
    hangers(fr, s, y0, w, h, gap=0.15, arms=(0.15, 0.85), guys=False)
    return g


def handy_club(fr, s, key="handy_club"):
    y0 = LIST[key]["y0"]
    g = Sign(key, "club-handy")
    w, h = 2.4, 1.15
    F = flat_sign(g, fr, s - w / 2, y0, w, h, out=0.3, thick=0.28, color=(92, 44, 30), edge=(60, 34, 26))
    F.text("CLUB HANDY", w / 2, 0.62, 0.32, "league-gothic", (150, 70, 44), width=2.05)
    F.script("CLUB HANDY", w / 2, 0.62, 0.32, "league-gothic", "red", width=2.05)
    F.text("200 BEALE", w / 2 + 0.2, 0.2, 0.24, "league-gothic", (150, 70, 44), width=1.35)
    F.script("200 BEALE", w / 2 + 0.2, 0.2, 0.24, "league-gothic", "red", width=1.35, prog=FLICKER, phase=9)
    return g


def insomnia(fr, s, key="insomnia"):
    """Lit plastic letters, not neon."""
    y0 = LIST[key]["y0"]
    g = Sign(key, "insomnia-cookies")
    w, h = 2.2, 0.8
    F = Face(g, fr, fr.world(s - w / 2, y0, 0.0), fr.right, fr.face, w, h)
    F.board = None
    g.floor = fr.y
    moon = disc(0.36, 0.4, 0.32, 34)
    F.paint(moon, (60, 40, 130), 0.05, thick=0.05)
    crescent = disc(0.36, 0.4, 0.25, 30).difference(disc(0.47, 0.46, 0.21, 26))
    F.paint(rim(moon, 0.045), WHITE, 0.055)
    F.paint(crescent, WHITE, 0.055)
    F.panel(crescent, (236, 236, 255), 0.5, d=0.07)
    F.panel(rim(moon, 0.045), (210, 200, 255), 0.4, d=0.07)
    for words, y in (("insomnia", 0.44), ("cookies", 0.1)):
        t = F.text(words, 0.8, y, 0.3, "righteous", (236, 236, 244), align="left", d=0.05, thick=0.05, width=1.36 if words == "insomnia" else 1.14)
        F.panel(shapely.union_all(t), (226, 220, 255), 0.5, d=0.065)
    return g


def home_of_the_blues(fr, s, y0=2.7):
    """Round gift shop sign at the corner of the west kiosk, from photographs of 2019 to 2023; not in the sign list."""
    g = Sign("gift_shop", "handy-park-gifts", "dusk")
    w, h = 2.3, 1.95
    c, cy, r = w / 2, 0.97, 0.88
    bar = rect(0.0, 0.62, w, 1.36).buffer(-0.08).buffer(0.08)
    F = flat_sign(g, fr, s - w / 2, y0, w, h, out=0.42, thick=0.24, board=disc(c, cy, r, 56).union(bar), color=(58, 104, 170), edge=(36, 62, 110))
    F.paint(disc(c, cy, 0.62, 48).difference(rect(0, -1, w, 1.2)), (206, 78, 44), 0.006)
    t = F.text("HOME OF THE BLUES", c, cy, 0.13, "limelight", (232, 230, 222), d=0.01, arc=(0.68, 90), width=1.42)
    F.outline(t, "ice", inset=0.0, r=0.0045, least=0.14)
    F.paint(bar, (98, 146, 200), 0.03, thick=0.03)
    t = F.text("BEALE ST.", c, 0.73, 0.5, "bevan", (234, 232, 226), d=0.036, width=2.0)
    F.outline(t, "white", inset=0.02, d=0.075)
    F.text("GIFTS", c, 0.3, 0.2, "limelight", (232, 230, 222), d=0.01, width=0.72)
    F.script("GIFTS", c, 0.3, 0.2, "limelight", "white", width=0.72)
    edge(F, bar, -0.05, "red", d=0.02)
    F.line(circle(c, cy, r + 0.05, 50, 205, 335), "red", d=0.0)
    F.line(circle(c, cy, r + 0.05, 50, 25, 155), "white", d=0.0)
    for k, a in enumerate((148, 118, 90, 62, 32)):
        x, y = c + (r + 0.16) * np.cos(np.radians(a)), cy + (r + 0.16) * np.sin(np.radians(a))
        F.line([(x - 0.05, y - 0.06), (x + 0.07, y - 0.03), (x + 0.03, y + 0.09), (x - 0.07, y + 0.05)], ("white", "sky")[k % 2], d=0.0, prog=TWINKLE, phase=k * 16 + 5, closed=True)
    return g


def docks(fr, s, key="docks"):
    """A small wooden plaque on a scroll, seen by the light of the lantern beside it."""
    y0 = LIST[key]["y0"]
    g = Sign(key, "docks-off-5th", "dusk")
    w, h = 1.15, 0.78
    faces = blade(g, fr, s, y0, w, h, gap=0.12, thick=0.06, board=disc(w / 2, h / 2, w / 2, 36, ry=h / 2), color=(196, 176, 136), edge=(120, 96, 64), mat=WOOD)
    for F in faces:
        F.paint(rim(F.board, 0.03), (60, 48, 36), 0.004)
        F.text("DOCKS", w / 2, 0.40, 0.2, "alfa-slab-one", (30, 28, 28), width=0.78)
        F.text("OFF 5TH", w / 2, 0.17, 0.15, "alfa-slab-one", (30, 28, 28), width=0.6)
    hook(fr, s, y0 + h + 0.1, w + 0.15, drop=0.1)
    c = fr.at(s - 0.75, y0 + 0.5, 0.22)
    fr.f.box(c, (0.2, 0.34, 0.2), yaw=fr.yaw, color=(255, 206, 140), mat=LAMP, light=0.6, prog=WITH_LAMPS)
    fr.f.box(c + [0, 0.2, 0], (0.26, 0.05, 0.26), yaw=fr.yaw, color=BLACK, mat=PAINT)
    g.tube([c + [fr.block.origin[0], 0, -fr.block.origin[1]] + fr.face * 0.12], "bulb", 0.05, STEADY)
    return g


# The arches over the street -----------------------------------------------------------------
def arch_sign(block, key, a, c, y, outside):
    """Lattice arch between two posts, 45 ft wide. a, c: posts from left to right for people outside the district."""
    fr = Front(block, a, c, y)
    b, f = block.m, block.f
    L, black = fr.length, (26, 27, 30)
    R, crown = 22.75, 8.62
    top = lambda s: crown - R + np.sqrt(R * R - (s - L / 2) ** 2)
    kw = {"color": black, "mat": PAINT}
    for s in (0.0, L):
        fr.box(b, s - 0.12, s + 0.12, -0.4, 7.72, -0.12, 0.12, skip=("-y",), **kw)
        fr.box(f, s - 0.24, s + 0.24, 0.0, 0.05, -0.24, 0.24, **kw)
        fr.box(f, s - 0.14, s + 0.14, 7.72, 7.78, -0.14, 0.14, **kw)
    n = 18
    xs = np.linspace(0.12, L - 0.12, n + 1)
    for o in (-0.2, 0.2):
        for d in (0.0, 0.92):
            for p, q in zip(xs[:-1], xs[1:]):
                fr.beam(b, (p, top(p) - d, o), (q, top(q) - d, o), 0.07, 0.07, **kw)
        for k in range(n):
            p, q = (xs[k], xs[k + 1]) if k % 2 == 0 else (xs[k + 1], xs[k])
            fr.beam(f, (p, top(p) - 0.92, o), (q, top(q), o), 0.045, 0.045, **kw)
    for p in xs[::3]:
        for d in (0.0, 0.92):
            fr.beam(f, (p, top(p) - d, -0.2), (p, top(p) - d, 0.2), 0.045, 0.045, **kw)
    signs = []
    back = Front(block, c, a, y)
    for front, words, low, name in ((fr, "BEALE STREET", "MEMPHIS", key), (back, "HOME OF THE BLUES", "BEALE STREET", key + "_in")):
        g = Sign(name, "arch", "night", lift=0.6)
        w0 = 12.6
        F = Face(g, front, front.world((L - w0) / 2, 6.0, 0.36), front.right, front.face, w0, 2.8)
        g.floor = y
        base = crown - 0.98 - 6.0
        cap = 1.0 if words == "BEALE STREET" else 0.86
        wide = 11.4 if words == "BEALE STREET" else 11.6
        arc = {"arc": (R - 0.95, 90)}
        t = F.text(words, w0 / 2, base - (R - 0.95), cap, "archivo-black", None, width=wide, **arc)
        shell = shapely.union_all([q.buffer(0.075, join_style="round", quad_segs=3) for q in t])
        F.board = shell
        F.paint(shell, (224, 230, 232), 0.0, thick=0.2, edge=(210, 216, 220))
        F.paint(shapely.union_all(t), (64, 158, 214), 0.012)
        F.panel(shapely.union_all(t).buffer(-0.012), (70, 176, 240), 0.10, d=0.02)
        F.outline(t, "ice", inset=-0.012, d=0.06)
        F.outline(t, "aqua", inset=0.075, d=0.05, least=0.8)
        half = 2.55 if low == "MEMPHIS" else 2.9
        arc = [(w0 / 2 + x, top(L / 2 + x) - 6.0 - 1.0) for x in np.linspace(half, -half, 13)]
        plate = shapely.Polygon([(w0 / 2 - half, arc[-1][1] - 0.86), (w0 / 2 + half, arc[-1][1] - 0.86), *arc])
        F.paint(plate, (30, 32, 36), 0.02, thick=0.24)
        F.text(low, w0 / 2, arc[-1][1] - 0.60, 0.44, "josefin-sans", (238, 238, 232), weight=700, width=3.7 if low == "MEMPHIS" else 4.6, d=0.026)
        F.board = shapely.union_all([shell, plate.buffer(0)])
        for e in (-1, 1):
            F.bulbs([(w0 / 2 + e * (half - 0.22), arc[-1][1] - 0.4)], "bulb", r=0.07, prog=STEADY, phase=0)
        signs.append(g)
    return signs


def post_figure(block, key, p, y, along_, kind):
    """A guitar or a guitar player bent from rope light, as wide as a lamp post's arm."""
    g = Sign(key, "street", "night", lift=0.4)
    a = np.asarray(p, float)
    t = np.asarray(along_, float)
    fr = Front(block, a, a + t, y)
    F = Face(g, fr, fr.world(0.18, 4.2, 0.0), fr.right, fr.face, 0.9, 2.2)
    F.board = None
    g.floor = y
    line = lambda pts, closed=False: F.line(smoothed(pts, 2, closed), "bulb", r=0.011, d=0.0, closed=closed)
    if kind == "guitar":
        body = [(0.45, 0.0), (0.12, 0.08), (0.04, 0.38), (0.2, 0.62), (0.16, 0.86), (0.33, 1.0), (0.57, 1.0), (0.74, 0.86), (0.7, 0.62), (0.86, 0.38), (0.78, 0.08)]
        line(body, True)
        F.line(circle(0.45, 0.62, 0.11, 16), "bulb", r=0.011, d=0.0, closed=True)
        for x in (0.41, 0.49):
            F.line([(x, 0.74), (x, 1.82)], "bulb", r=0.011, d=0.0)
        F.line([(0.38, 1.84), (0.36, 2.16), (0.54, 2.16), (0.52, 1.84)], "bulb", r=0.011, d=0.0, closed=True)
    else:
        F.line(circle(0.42, 2.02, 0.12, 16), "bulb", r=0.011, d=0.0, closed=True)
        F.line([(0.24, 2.08), (0.62, 2.1)], "bulb", r=0.011, d=0.0)
        line([(0.42, 1.88), (0.34, 1.4), (0.4, 1.02), (0.22, 0.5), (0.26, 0.02), (0.1, 0.0)])
        line([(0.4, 1.02), (0.58, 0.55), (0.52, 0.04), (0.68, 0.0)])
        line([(0.4, 1.78), (0.16, 1.45), (0.4, 1.22)])
        line([(0.42, 1.76), (0.66, 1.5), (0.86, 1.62)])
        line([(0.2, 1.16), (0.36, 1.02), (0.5, 1.16), (0.44, 1.34), (0.28, 1.36)], True)
        F.line([(0.46, 1.28), (0.94, 1.68)], "bulb", r=0.011, d=0.0)
    fr.beam(fr.f, (0.0, 4.3, 0), (0.62, 4.3, 0), 0.03, 0.03, color=(60, 84, 70), mat=PAINT)
    fr.beam(fr.f, (0.0, 6.2, 0), (0.55, 6.2, 0), 0.03, 0.03, color=(60, 84, 70), mat=PAINT)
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
