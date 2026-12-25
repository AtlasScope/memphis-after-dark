"""South side of Beale Street from B.B. King Boulevard to Fourth Street.

Fronts look north, so a wall's own coordinate s runs from its east end to its west end, as one sees it from the street.
"""
import numpy as np
import shapely
from shapely import affinity

import arch
import signs_east as se
from kit import *
from kit import BLACK, IRON, SITE
from mesh_format import BRICK, CONCRETE, GLASS, LAMP, LATTICE, MATTE, METAL, PAINT, RUBBER, STONE, WAREHOUSE, WITH_LAMPS, WOOD
from neon import Sign, flat_sign, smoothed
from south import disc_, table

CREAM, TEAL = (206, 200, 182), (40, 98, 92)


def alfreds(bl):
    """Two old houses joined: cream brick with four windows a floor on the east, grey-brown with three on the west."""
    S = SITE["alfreds"]
    mass(bl, "alfreds", S["roof"], 13.6, CREAM, coping=(176, 170, 154), back=(150, 120, 104), skip={S["front"], 3})
    painted_wall(bl)
    rooftop(bl, "alfreds", S["roof"], 71)
    fr = Front.of(bl, "alfreds")
    b, f, L = bl.m, bl.f, fr.length
    m = L * 0.565
    grey, white, red = (156, 144, 126), (222, 218, 206), (140, 34, 38)
    kw = {"rise": 0.26, "frame": (214, 210, 200), "sill": 0.07, "trim": white, "hood": "seg"}
    east, west = [1.45, 4.05, 6.6, 9.1], [m + 1.55, m + 4.0, m + 6.45]
    up = row(fr, [*east, *west], 5.0, 1.08, 2.45, **kw) + row(fr, [*east, *west], 9.0, 1.08, 2.2, **kw)
    doors = [(0.45, m - 0.3), (m + 0.55, L - 0.5)]
    # The two halves are painted differently: one wall, cut in two
    for s0, s1, color, span in ((0.0, m, CREAM, doors[0]), (m, L, grey, doors[1])):
        part = fr.part(s0, s1)
        shift = lambda g: affinity.translate(g, -s0, 0)
        mine = [shift(h) for h in up if s0 <= h.centroid.x < s1]
        part.shops(13.6, mine, [(span[0] - s0, span[1] - s0)], 3.35, color, worn=0.5)
    # Iron grilles under the cornice, lozenges on the west half
    for x in east:
        hole = arched(x, 1.0, 11.95, 12.32, 0.18)
        fr.sheet(b, hole, 0.012, color=(74, 70, 62), mat=LATTICE)
        fr.sheet(f, hole.buffer(0.07).difference(hole), 0.03, thick=0.03, color=CREAM, mat=STONE)
    for x in west:
        fr.sheet(f, rect(x - 0.5, 11.85, x + 0.5, 12.2).difference(rect(x - 0.44, 11.9, x + 0.44, 12.15)), 0.03, thick=0.03, color=grey, mat=STONE)
        for d in (-0.27, 0.0, 0.27):
            fr.sheet(f, shapely.Polygon([(x + d - 0.13, 12.03), (x + d, 11.92), (x + d + 0.13, 12.03), (x + d, 12.14)]), 0.025, thick=0.02, color=(180, 170, 150), mat=STONE)
    pale = (198, 190, 170)
    fr.band(12.45, 0.08, 0.05, color=pale, mat=STONE)
    fr.dentils(12.62, 0.13, 0.09, 0.11, 0.24, color=pale, mat=BRICK)
    fr.moulding(b, [(0, 0), (0.12, 0.02), (0.14, 0.12), (0.3, 0.2), (0.3, 0.32), (0, 0.36)], 12.78, color=pale, mat=STONE)
    for x in (0.28, 4.0, 7.9, m - 0.05, L - 0.3):
        fr.box(b, x - 0.24, x + 0.24, 13.1, 13.95, -0.32, 0.1, color=pale, mat=BRICK, skip=())
    for x, y in ((2.75, 8.1), (5.3, 8.15), (7.85, 8.1)):  # star-shaped anchor plates of the tie rods
        a = np.linspace(0, 2 * np.pi, 11)[:-1] + np.pi / 2
        fr.sheet(f, shapely.Polygon([(x + (0.2 if k % 2 == 0 else 0.085) * np.cos(t), y + (0.2 if k % 2 == 0 else 0.085) * np.sin(t)) for k, t in enumerate(a)]), 0.03, thick=0.02, color=(188, 182, 166), mat=METAL)
    fr.band(4.32, 0.22, 0.12, m, L, color=red, mat=PAINT)
    # The long green awning over both
    awning(fr, 0.1, L - 0.05, 4.3, out=1.75, drop=1.15, colors=(TEAL,), stripe=2.6, valance=0.34, scallop=False)
    fr.part(0, L, 1.75).text(f, L * 0.5, 2.88, "WORLD FAMOUS ALFRED'S ON BEALE STREET", 0.2, "alfa-slab-one", out=0.006, depth=0.004, color=(232, 232, 226), mat=PAINT)
    club, dark = "alfreds", (74, 24, 28)
    shopfront(fr, *doors[0], 3.35, [("W", 2.2), ("P", 0.5), ("D", 1.9), ("P", 0.4), ("W", 2.2), ("P", 0.4), ("W", 1.9)], club, "bar", dark, panel=CREAM, glass=(0.6, 2.75), transom=False, door_color=(130, 30, 34), recess=0.22, deep=0.6)
    shopfront(fr, *doors[1], 3.35, [("P", 0.8), ("FF", 1.7), ("P", 0.8), ("W", 1.7), ("P", 0.9), ("W", 1.5)], club, "bar", red, panel=(142, 138, 126), glass=(0.95, 2.75), transom=False, door_color=(92, 62, 42), recess=0.2)
    for x in (doors[1][0] + 0.42, doors[1][0] + 3.0):  # menu cases beside the door
        fr.box(f, x - 0.33, x + 0.33, 0.9, 2.45, -0.2, -0.08, color=(26, 26, 30), mat=PAINT)
        fr.box(f, x - 0.25, x + 0.25, 1.0, 2.35, -0.08, -0.07, color=(214, 206, 190), mat=PAINT)
    fr.text(f, doors[1][0] + 1.75, 2.52, "197", 0.2, "bevan", out=-0.18, depth=0.02, color=(236, 220, 180), mat=PAINT)
    speaker(fr, m + 0.35, 3.9)
    for x in (4.0, m - 0.1, L - 0.8):  # floodlights over the parapet
        fr.rod(f, [(x, 13.9, -0.15), (x, 14.3, 1.1)], 0.02, color=BLACK, mat=PAINT)
        f.box(fr.at(x, 14.25, 1.15), (0.55, 0.1, 0.4), yaw=fr.yaw, color=(56, 58, 58), mat=PAINT)
    se.alfreds(fr)
    se.window_neon(fr, "alfreds_beer", club, 1.6, 1.55, [("box", -0.34, -0.05, 0.34, 0.75, "red"), ("script", "Cold", 0, 0.42, 0.2, "yellowtail", "white"), ("script", "Beer", 0, 0.1, 0.22, "yellowtail", "blue")], -0.25)
    se.window_neon(fr, "alfreds_live", club, m + 5.1, 1.6, [("script", "Live Music", 0, 0.42, 0.18, "yellowtail", "red"), ("script", "Tonight", 0, 0.1, 0.2, "yellowtail", "sky"), ("oval", 0, 0.32, 0.62, 0.42, "gold")], -0.23)
    bl.place("alfreds", "Alfred's on Beale", "Restaurant and dance floor at 197 Beale behind two joined brick fronts of the 19th century; the house behind the fronts is newer.", top=13.6)


def painted_wall(bl):
    """The long side of Alfred's over its terrace: arched windows, an old painted advertisement, coloured floodlights."""
    S = SITE["alfreds"]
    w = Front.of(bl, "alfreds", 3)
    b, f = bl.m, bl.f
    white, pale = (222, 218, 206), (198, 190, 170)
    kw = {"rise": 0.26, "frame": (214, 210, 200), "sill": 0.07, "trim": white, "hood": "seg"}
    xs = [5.95 + 2.88 * k for k in range(7)]
    up = row(w, xs, 5.3, 1.05, 2.2, **kw) + row(w, xs, 9.0, 1.05, 2.2, **kw)
    w.weather(13.6, up, CREAM, 0.6)
    w.wall(-SUNK, 13.6, up, 0.2, color=CREAM, mat=BRICK)
    for x in (*xs, 3.0):
        w.sheet(f, rect(x - 0.42, 11.86, x + 0.42, 12.12), 0.012, color=(74, 70, 62), mat=LATTICE)
    w.band(12.45, 0.08, 0.05, color=pale, mat=STONE)
    w.dentils(12.62, 0.13, 0.09, 0.11, 0.24, color=pale, mat=BRICK)
    w.moulding(b, [(0, 0), (0.12, 0.02), (0.14, 0.12), (0.3, 0.2), (0.3, 0.32), (0, 0.36)], 12.78, color=pale, mat=STONE)
    # The painted sign of a drinks company, in plain letters: its field and its words, not its artwork
    x0, x1, y0, y1 = 0.75, 4.55, 5.35, 12.3
    orange, chalk = (208, 88, 44), (232, 222, 206)
    w.sheet(f, rect(x0, y0, x1, y1), 0.006, color=chalk, mat=BRICK)
    w.sheet(f, rect(x0 + 0.08, y0 + 0.08, x1 - 0.08, y1 - 0.08), 0.010, color=orange, mat=BRICK)
    m = (x0 + x1) / 2
    for words, y, cap, wide in (("Have a", 11.25, 0.5, 2.3), ("Coke", 10.15, 0.78, 2.7), ("DRINK", 6.72, 0.2, 0.75)):
        t, n = text_shape(words, "alfa-slab-one", cap)
        w.sheet(f, shapely.union_all([affinity.translate(affinity.scale(g, wide / n, 1.0, origin=(0, 0)), m, y) for g in t]), 0.014, color=chalk, mat=BRICK)
    t, n = text_shape("Coca-Cola", "yellowtail", 0.62)
    w.sheet(f, shapely.union_all([affinity.translate(affinity.scale(g, 3.1 / n, 1.0, origin=(0, 0)), m, 5.82) for g in t]), 0.014, color=chalk, mat=BRICK)
    bottle = [(-0.24, 0.0), (0.24, 0.0), (0.27, 0.35), (0.22, 0.8), (0.27, 1.25), (0.13, 1.75), (0.1, 2.1), (-0.1, 2.1), (-0.13, 1.75), (-0.27, 1.25), (-0.22, 0.8), (-0.27, 0.35)]
    glass = affinity.translate(affinity.rotate(shapely.Polygon(bottle).buffer(0.05), -24, origin=(0, 1)), m + 0.1, 7.45)
    w.sheet(f, glass, 0.014, color=(206, 216, 200), mat=BRICK)
    w.sheet(f, glass.buffer(-0.07).intersection(rect(x0, y0, x1, 9.2)), 0.018, color=(96, 44, 30), mat=BRICK)
    # Lamps on the deck wash the wall in party colours; each stands for its beam, so its light sits along the way up
    g = Sign("alfreds_wash", "alfreds", "dusk")
    up_, wall = np.array([0.0, 1.0, 0.0]), -w.face
    for s, gas in ((2.6, "amber"), (7.4, "magenta"), (11.7, "pink"), (16.0, "amber"), (20.3, "magenta"), (24.0, "pink")):
        for h, lm in ((5.2, 420), (7.0, 720), (9.0, 560), (11.0, 320)):
            g.lamp(w.world(s, h, 1.25), lm, gas, wall + up_ * 0.25)
        c = w.at(s, 4.25, 0.9)
        f.box(c, (0.34, 0.16, 0.26), yaw=w.yaw, color=(30, 30, 32), mat=PAINT)
        f.box(c + [0, 0.085, 0], (0.28, 0.012, 0.2), yaw=w.yaw, color=(255, 150, 160), mat=LAMP, light=1.6, prog=WITH_LAMPS)
    g.floor = S["pavement"] + 4.0


def alfreds_patio(bl):
    """A yard behind stuccoed arches with a deck on top, next to the traffic lights of B.B. King Boulevard."""
    S = SITE["alfreds_patio"]
    y, deck = S["pavement"], 4.05
    bl.ground(y)
    b, f = bl.m, bl.f
    stucco, red, black = (142, 136, 122), (146, 44, 44), (28, 28, 30)
    p = arch.ccw(bl.rel(S["ring"]))
    b.prism(shapely.Polygon(arch.grow(p, -0.1)), y + deck - 0.22, y + deck, color=(112, 92, 72), mat=WOOD, bottom=True)
    beale, side, back = (Front.of(bl, "alfreds_patio", k) for k in (2, 3, 0))
    arches = {
        id(beale): [(0.35, 3.45, "gate"), (4.0, beale.length - 0.75, "bar")],
        id(side): [(0.75 + 4.82 * k, 4.95 + 4.82 * k, "gate" if k == 3 else "bar") for k in range(5)],
        id(back): [],
    }
    for fr in (beale, side, back):
        L = fr.length
        holes = [arched((s0 + s1) / 2, s1 - s0, 0.0 if kind == "gate" else 1.0, 2.95, 0.6, 14) for s0, s1, kind in arches[id(fr)]]
        fr.wall(-SUNK, deck + 0.1, holes, 0.32, color=stucco, mat=MATTE)
        fr.box(b, 0, L, deck + 0.02, deck + 0.16, -0.32, 0.07, color=red, mat=PAINT, skip=())
        solid = rect(0, 0, L, 3.6).difference(shapely.union_all(holes)) if holes else rect(0, 0, L, 3.6)
        trim = [h.buffer(0.13, join_style="mitre").intersection(rect(0, 2.35, L, 4)) for h in holes] + [rect(0, 2.28, L, 2.41), rect(0, 0.94, L, 1.07)]
        fr.sheet(f, shapely.union_all(trim).intersection(solid), 0.035, thick=0.035, color=red, mat=PAINT)
        for (s0, s1, kind), h in zip(arches[id(fr)], holes):
            if kind == "gate":
                arch.railing(f, [(*fr.plan(s0, -0.16), y), (*fr.plan(s1, -0.16), y)], h=1.6, color=BLACK, step=0.12)
            else:
                fr.box(b, s0, s1, 0.96, 1.02, -0.4, 0.1, color=(96, 70, 50), mat=WOOD)
            Rooms.add(fr, s0, s1, 0.0 if kind == "gate" else 1.02, 2.95, -0.34, "alfreds", "bar", open_=1.0)
            fr.sheet(b, rect(s0 - 0.2, 0.0, s1 + 0.2, 3.1), -0.42, color=(22, 20, 18), mat=MATTE)
    # Front on Beale: the awning of the street counter, a cash machine, neon in the gate, blue letters on the rail
    B = beale.length
    awning(beale, 3.8, B - 0.1, 3.45, out=1.05, drop=0.6, colors=((26, 84, 68),), stripe=2.0, valance=0.32, scallop=False)
    beale.part(0, B, 1.05).text(f, (3.8 + B) / 2, 2.62, "Drinks On The Go", 0.17, "libre-franklin", weight=700, out=0.006, depth=0.004, color=(236, 234, 226), mat=PAINT)
    beale.box(b, B - 0.62, B - 0.08, 0.35, 1.75, 0, 0.24, color=(150, 156, 160), mat=PAINT)
    beale.box(f, B - 0.52, B - 0.18, 1.2, 1.5, 0.24, 0.245, color=(120, 170, 230), mat=LAMP, light=0.12, prog=WITH_LAMPS)
    se.window_neon(beale, "alfreds_cover", "alfreds", 1.9, 1.9, [("outline", "NO", 0, 0.24, 0.2, "league-gothic", "green"), ("outline", "COVER", 0, -0.06, 0.24, "league-gothic", "red")], -0.05)
    g = Sign("alfreds_patio", "alfreds")
    F = flat_sign(g, beale, 0.3, deck - 0.32, 3.35, 0.66, out=0.15, thick=0.05, color=(74, 104, 128), edge=(196, 200, 204))
    F.paint(shapely.box(0, 0, 3.35, 0.66).difference(shapely.box(0.03, 0.03, 3.32, 0.63)), (206, 210, 212), 0.004, fine=True)
    t = F.text("PATIO BAR", 1.675, 0.14, 0.38, "jost", (96, 150, 190), width=2.95)
    F.outline(t, "sky", inset=0.012)
    # The deck: rail, globe lamps, poles with strings of bulbs, a sail, two tents and a thatched bar
    top = Front(bl, S["ring"][3], S["ring"][0], y + deck)
    T = top.length
    inner = [np.asarray(q) for q in (beale.plan(0.05, -0.16), beale.plan(B - 0.16, -0.16), side.plan(T - 0.1, -0.16), back.plan(back.length - 0.1, -0.16))]
    arch.railing(f, [(*q, y + deck + 0.12) for q in inner], h=1.0, color=black, step=0.13)
    party = Sign("alfreds_globes", "alfreds", "dusk")
    globes = [beale.plan(0.35, -0.2), beale.plan(B - 0.2, -0.2), *[side.plan(s, -0.2) for s in (6.2, 12.4, 18.6, T - 0.3)]]
    for q in globes:
        c = np.array([q[0], y + deck + 0.1, -q[1]])
        f.lathe([(0.07, 0.0), (0.045, 0.1), (0.04, 1.5), (0.09, 1.56), (0.09, 1.66)], center=c, sides=8, color=black, mat=PAINT)
        f.lathe([(0.08, 1.66), (0.16, 1.76), (0.18, 1.9), (0.13, 2.06), (0.05, 2.14)], center=c, sides=10, color=(226, 206, 255), mat=LAMP, light=0.9, prog=WITH_LAMPS)
        f.lathe([(0.06, 2.13), (0.03, 2.2), (0.0, 2.28)], center=c, sides=6, color=black, mat=PAINT)
        party.lamp(c + [bl.origin[0], 1.9, -bl.origin[1]], 700, "violet")
    party.floor = y + deck
    strings = Sign("alfreds_strings", "alfreds", "dusk")
    house = Front.of(bl, "alfreds", 3)
    poles = [1.2, 7.6, 14.0, 20.4]
    hooks = [2.0, 8.2, 14.8, 21.2]
    for k, s in enumerate(poles):
        q = top.at(s, 0.1, -0.35)
        b.tube([q, q + [0, 3.3, 0]], 0.04, sides=6, color=black, mat=PAINT)
        ends = [house.at(hooks[k], 7.7, 0.05)] + ([house.at(hooks[k + 1], 7.7, 0.05), top.at(poles[k + 1], 3.35, -0.35)] if k + 1 < len(poles) else [])
        for e in ends:
            a = q + [0, 3.25, 0]
            d = float(np.linalg.norm(e - a))
            u = np.linspace(0, 1, 9)[:, None]
            line = a + (e - a) * u - np.array([0, 0.045 * d, 0]) * 4 * u * (1 - u)
            f.tube(line, 0.006, sides=3, caps=False, color=black, mat=RUBBER)
            for v in along_(line, 0.62):
                strings.tube([v + [bl.origin[0], -0.06, -bl.origin[1]]], "bulb", 0.028)
    strings.floor = y + deck
    cloth = (226, 225, 220)
    v = [top.at(0.3, 2.9, -0.5), top.at(6.2, 2.3, -0.6), house.at(3.4, 7.3, 0.1)]
    b.flat(v, [(0, 1, 2), (2, 1, 0)], color=cloth)
    for s, out, w in ((9.4, -2.15, 3.3), (17.2, -1.95, 3.1)):
        tent(b, f, top, s, out, w, cloth)
    tiki(bl, top, house, 11.2)
    for s, o in ((1.6, -1.3), (3.6, -2.6), (4.9, -1.2), (6.9, -3.2), (9.0, -1.4), (10.4, -2.6), (13.6, -1.2), (16.4, -1.3), (18.2, -2.4), (21.0, -1.3), (22.9, -2.2)):
        table(f, top, s, o, (44, 44, 46))
    bl.place("alfreds_patio", "Alfred's patio", "Yard behind stuccoed arches with a deck and an outdoor bar at the corner of B.B. King Boulevard.", top=4.6)


def along_(line, step):
    """Evenly spaced points on a line in space."""
    d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1))]
    n = max(2, int(d[-1] / step))
    s = (np.arange(n) + 0.5) / n * d[-1]
    return np.stack([np.interp(s, d, line[:, k]) for k in range(3)], 1)


def tent(b, f, fr, s, out, w, cloth):
    """White pyramid tent on four legs."""
    q = [(s - w / 2, out + w / 2), (s + w / 2, out + w / 2), (s + w / 2, out - w / 2), (s - w / 2, out - w / 2)]
    peak = fr.at(s, 3.75, out)
    for k in range(4):
        (s0, o0), (s1, o1) = q[k], q[(k + 1) % 4]
        a, c = fr.at(s0, 2.35, o0), fr.at(s1, 2.35, o1)
        m = (a + c) / 2
        in_ = m + (peak - m) * 0.45 - np.array([0, 0.28, 0])  # the cloth sags between the ridges
        for t in ([a, c, in_], [a, in_, peak], [c, peak, in_]):
            n = np.cross(t[1] - t[0], t[2] - t[0])
            t = t if n[1] > 0 else t[::-1]
            b.flat(t, [(0, 1, 2)], color=cloth)
            b.flat(t[::-1], [(0, 1, 2)], color=tuple(int(v * 0.8) for v in cloth), ao=0.6)
        drop = np.array([0, 0.3, 0])
        b.flat([a - drop, c - drop, c, a], [(0, 1, 2, 3), (3, 2, 1, 0)], color=cloth)
        fr.rod(f, [(s0, 0.0, o0), (s0, 2.35, o0)], 0.03, color=(214, 214, 210), mat=PAINT)


def tiki(bl, fr, house, s):
    """Straw-roofed bar against the wall, with two small neons."""
    b, f = bl.m, bl.f
    bar = Front(bl, house.plan(s - 2.1, 1.7) + bl.origin, house.plan(s + 2.1, 1.7) + bl.origin, fr.y)
    L, straw, bamboo = bar.length, (138, 116, 80), (150, 118, 72)
    bar.box(b, 0, L, 0, 1.02, -0.25, 0, color=bamboo, mat=WOOD, skip=())
    bar.box(b, -0.1, L + 0.1, 1.02, 1.08, -0.45, 0.2, color=(92, 60, 38), mat=WOOD, skip=())
    for x in np.arange(0.06, L, 0.12):
        bar.rod(f, [(x, 0.02, 0.02), (x, 1.0, 0.02)], 0.035, sides=5, color=bamboo, mat=WOOD)
    for x in (0.0, L):
        bar.rod(b, [(x, 0, 0), (x, 2.45, 0)], 0.055, sides=6, color=(112, 84, 54), mat=WOOD)
    e = 0.55
    low = [bar.at(-e, 2.2, e), bar.at(L + e, 2.2, e), bar.at(L + e, 2.2, -1.65), bar.at(-e, 2.2, -1.65)]
    ridge = [bar.at(0.9, 3.25, -0.6), bar.at(L - 0.9, 3.25, -0.6)]
    for t in ([low[0], low[1], ridge[1], ridge[0]], [low[1], low[2], ridge[1]], [low[2], low[3], ridge[0], ridge[1]], [low[3], low[0], ridge[0]]):
        n = np.cross(t[1] - t[0], t[2] - t[0])
        t = t if n[1] > 0 else t[::-1]
        b.flat(t, [tuple(range(len(t)))], color=straw, mat=WOOD)
        b.flat(t[::-1], [tuple(range(len(t)))], color=(74, 60, 42), ao=0.5)
    rng = np.random.default_rng(5)
    for x in np.arange(-e, L + e, 0.09):  # ragged edge
        d = rng.uniform(0.12, 0.34)
        bar.sheet(f, shapely.Polygon([(x, 2.24), (x + 0.1, 2.24), (x + 0.07, 2.2 - d), (x + 0.03, 2.2 - d * 0.9)]), e + 0.01, both=True, color=tuple(int(v * rng.uniform(0.7, 1.1)) for v in straw))
    palm = [("line", [(0.0, -0.3), (0.05, 0.0), (0.02, 0.26)], "amber")]
    for a in (200, 160, 110, 65, 20, -20):
        r = np.radians(a)
        tip = (0.02 + 0.3 * np.cos(r), 0.26 + 0.22 * np.sin(r))
        palm.append(("line", smoothed([(0.02, 0.26), (0.02 + 0.2 * np.cos(r), 0.32 + 0.2 * np.sin(r)), tip], 2).tolist(), "green"))
    se.window_neon(bar, "alfreds_palm", "alfreds", L * 0.62, 1.62, palm, -0.5, "dusk")
    se.window_neon(bar, "alfreds_open", "alfreds", L * 0.28, 1.6, [("box", -0.24, -0.2, 0.24, 0.24, "pink"), ("outline", "BAR", 0, -0.08, 0.2, "league-gothic", "violet")], -0.5, "dusk")


def n203(bl):
    S = SITE["n203"]
    wall = (152, 78, 60)
    mass(bl, "n203", S["roof"], 12.65, wall, coping=(120, 70, 58), skip={0, 4}, back=(150, 96, 80))
    rooftop(bl, "n203", S["roof"], 73, 0.8)
    b = bl.m
    fr = Front.of(bl, "n203")
    side = Front.of(bl, "n203", 4)
    for g in (fr, side):
        L = g.length
        n = 2 if g is side else 3
        xs = (np.arange(n) + 0.5) * (L - 0.7) / n + 0.35
        strip = {"frame": (72, 60, 54), "sill": 0.0, "depth": 0.45, "trim": (178, 120, 100)}
        up = [h for y0, h1 in ((4.35, 2.35), (8.15, 2.5)) for h in row(g, xs, y0, 0.62, h1, **strip)]
        up += [rect(x - 0.11, 11.35, x + 0.11, 11.6) for x in xs]
        g.shops(12.65, up, [(0.4, L - 0.4)], 3.0, wall, mat=MATTE, depth=0.45, behind={"color": (26, 22, 20), "mat": MATTE})
        g.band(3.45, 0.12, 0.05, color=wall, mat=MATTE)
        g.box(b, 0, L, 12.5, 12.72, 0, 0.08, color=(128, 72, 58), mat=METAL)
        shopfront(g, 0.4, L - 0.4, 3.0, [("O", 1.0)], "dyers", "bar", (60, 56, 52), panel=(96, 98, 94), glass=(1.05, 2.8), transom=False, recess=0.1)
        # Black awning over the first floor
        awning(g, 0.05, L - 0.05, 7.95, out=1.35, drop=0.85, colors=((34, 34, 38),), stripe=2.0, valance=0.36, scallop=False)
    bl.place("n203", "203 Beale", "Narrow stuccoed front with window slits, between Alfred's and Dyer's.", top=12.65)


def dyers(bl):
    S = SITE["dyers"]
    green, cream = (34, 54, 50), (212, 202, 174)
    mass(bl, "dyers", S["roof"], 12.5, green, coping=(150, 140, 120), back=(140, 96, 80))
    rooftop(bl, "dyers", S["roof"], 74, 1.2)
    fr = Front.of(bl, "dyers")
    b, f, L = bl.m, bl.f, fr.length
    xs = 1.02 + (L - 2.04) / 3 * np.arange(4)
    up = []
    for y0, h in ((4.95, 2.35), (8.35, 2.35)):
        up += row(fr, xs, y0, 0.98, h, rise=0.34, frame=cream, sill=0.08, trim=cream)
        # Arched hoods that run into each other as one cream band
        y1, r = y0 + h - 0.34, 0.49
        ring = [disc_(x, y1, r + 0.24, 0.34 + 0.27).intersection(rect(0, y1 - 0.02, L, y1 + 2)) for x in xs]
        ears = rect(0.0, y1 - 0.32, L, y1 + 0.02).difference(shapely.union_all([rect(x - 0.62, 0, x + 0.62, 20) for x in xs]))
        hood = shapely.union_all([*ring, ears, *[rect(x + d * 0.62 - 0.12, y1 - 0.32, x + d * 0.62 + 0.12, y1 + 0.02) for x in xs for d in (-1, 1)]]).difference(shapely.union_all([arched(x, 0.98, y0, y0 + h, 0.34) for x in xs]))
        fr.sheet(b, hood.intersection(rect(0, 0, L, 20)), 0.11, thick=0.11, color=cream, mat=STONE)
        for x in xs:
            fr.sheet(f, shapely.Polygon([(x - 0.09, y0 + h + 0.02), (x + 0.09, y0 + h + 0.02), (x + 0.14, y0 + h + 0.34), (x - 0.14, y0 + h + 0.34)]), 0.17, thick=0.1, color=cream, mat=STONE)
        for x in (xs[:-1] + xs[1:]) / 2:  # panels between the windows
            fr.box(f, x - 0.24, x + 0.24, y0 + 0.05, y1 - 0.45, 0, 0.035, color=green, mat=PAINT)
    up += [rect(x - 0.36, 11.15, x + 0.36, 11.75) for x in xs]
    fr.shops(12.5, up, [(0.25, L - 0.25)], 3.5, green, behind={"color": (18, 20, 20), "mat": MATTE}, worn=0.3)
    fr.band(8.05, 0.16, 0.1, color=cream, mat=STONE)
    # Bracketed cornice with a small pediment in the middle
    fr.band(10.98, 0.1, 0.08, color=cream, mat=PAINT)
    for x in np.linspace(0.16, L - 0.16, 5):
        fr.sheet(b, rect(x - 0.14, 11.05, x + 0.14, 12.1), 0.12, thick=0.12, color=cream, mat=PAINT)
        fr.moulding(b, [(0.12, 0), (0.2, 0.12), (0.22, 0.42), (0.5, 0.72), (0.5, 0.85), (0.0, 0.9)], 11.2, x - 0.11, x + 0.11, color=cream, mat=PAINT)
    fr.moulding(b, [(0, 0), (0.18, 0.0), (0.2, 0.12), (0.62, 0.2), (0.68, 0.42), (0, 0.5)], 12.0, -0.05, L + 0.05, color=cream, mat=PAINT)
    fr.dentils(11.86, 0.12, 0.12, 0.1, 0.22, color=cream, mat=PAINT)
    m = L / 2
    tri = shapely.Polygon([(m - 1.35, 12.45), (m + 1.35, 12.45), (m, 13.25)])
    fr.sheet(b, tri, 0.5, both=True, thick=0.6, color=cream, mat=PAINT)
    fr.sheet(f, tri.buffer(-0.17), 0.505, color=(182, 172, 146), mat=PAINT)
    fr.sheet(f, disc_(m, 12.72, 0.13), 0.53, thick=0.03, color=cream, mat=PAINT)
    for s, e in ((m - 1.42, m + 0.02), (m + 1.42, m - 0.02)):
        fr.beam(b, (s, 12.47, 0.36), (e, 13.32, 0.36), 0.6, 0.1, color=cream, mat=PAINT)
    # Striped awning, pale green posts
    awning(fr, 0.1, L - 0.1, 4.4, out=1.9, drop=1.35, colors=((30, 28, 30), (226, 220, 212)), stripe=0.21, valance=0.32, scallop=False)
    awning(fr, 0.09, L - 0.09, 4.39, out=1.89, drop=1.35, colors=((190, 84, 80), (190, 84, 80)), stripe=0.7, valance=0.31, scallop=False, b=f)
    fr.part(0, L, 1.9).text(f, m, 2.83, "DYER'S BURGERS", 0.17, "alfa-slab-one", out=0.012, depth=0.004, color=(232, 228, 218), mat=PAINT)
    pale = (150, 178, 158)
    shopfront(fr, 0.25, L - 0.25, 3.5, [("C", 0.22), ("W", 1.5), ("C", 0.22), ("W", 1.3), ("C", 0.22), ("DD", 1.9), ("C", 0.22), ("W", 1.5), ("C", 0.22)], "dyers", "diner", (28, 32, 34), glass=(0.6, 2.7), column="square", col_color=pale, accent=pale, door_color=(120, 32, 34), deep=0.9)
    se.dyers(fr)
    x = xs[0] + 0.1
    se.window_neon(fr, "dyers_round", "dyers", x + 0.2, 1.75, [("oval", 0, 0, 0.42, 0.42, "white"), ("oval", 0, 0, 0.37, 0.37, "red"), ("script", "Dyer's", 0, -0.09, 0.24, "yellowtail", "white"), ("script", "BURGERS", 0, -0.27, 0.08, "league-gothic", "red")], -0.24)
    bl.place("dyers", "Dyer's Burgers", "Fries its burgers in grease that, the house says, has been strained and kept since Doc Dyer opened a cafe on North Cleveland Street in 1912.", top=12.5)


CREST = shapely.union_all([rect(-0.72, 0.0, 0.72, 0.11), rect(-0.66, 0.11, 0.66, 0.19), shapely.Polygon([(-0.5, 0.19), (0.5, 0.19), (0.36, 0.3), (0.2, 0.34), (0.1, 0.52), (-0.1, 0.52), (-0.2, 0.34), (-0.36, 0.3)])])


def wet_willies(bl):
    """The white corner house of 1870s brick over a cast-iron ground floor."""
    S = SITE["wet_willies"]
    wall, trim, iron, teal, red = (198, 200, 208), (206, 200, 182), (28, 30, 32), (36, 78, 92), (150, 38, 42)
    mass(bl, "wet_willies", S["roof"], 12.6, wall, coping=(110, 90, 84), skip={3, 2}, back=(170, 160, 156))
    rooftop(bl, "wet_willies", S["roof"], 75, 1.4)
    b, f = bl.m, bl.f
    fr, east = Front.of(bl, "wet_willies"), Front.of(bl, "wet_willies", 2)
    L, E = fr.length, east.length
    club = "wet-willies"
    # Seven windows a floor to Beale; to the arena seven more in groups
    north = [0.95, 2.75, 4.95, 6.75, 8.95, 11.15, 12.95]
    north = [L * x / 14.2 for x in north]
    side = [E - x for x in (3.1, 6.6, 9.3, 11.7, 13.9, 16.9, 20.0)]
    for g, xs in ((fr, north), (east, side)):
        kw = {"frame": trim, "sill": 0.08, "trim": trim, "level": 0.004}
        up = row(g, xs, 4.95, 0.92, 2.05, **kw) + row(g, xs, 8.2, 0.92, 1.95, **kw)
        if g is fr:
            g.shops(12.6, up, [(0.12, L - 0.12)], 4.15, wall, worn=0.8)
        else:
            corner = (E - 4.1, E - 0.15)
            back = [(1.1, 2.1), (2.6, 3.5)]
            g.shops(12.6, up, [corner, *back], [4.15, 3.0, 3.0], wall, worn=0.9)
        for x in xs:
            for y1 in (7.0, 10.15):
                g.sheet(b, affinity.translate(CREST, x, y1 + 0.02), 0.1, thick=0.1, color=trim, mat=STONE)
                g.sheet(f, affinity.translate(disc_(0, 0.36, 0.09), x, y1 + 0.02), 0.13, thick=0.04, color=trim, mat=STONE)
        # Shallow relief: piers with round-headed panels between them, medallions above
        W = g.length
        edges = [0.0, *[(a + c) / 2 for a, c in zip(xs[1::2], xs[2::2])], W] if g is fr else [0.0, E - 18.4, E - 15.4, E - 10.5, E - 5.0, W]
        edges = sorted(edges)
        relief = rect(0, 4.7, W, 11.5)
        for a, c in zip(edges, edges[1:]):
            inner = c - a - 0.6
            relief = relief.difference(arched((a + c) / 2, inner, 4.6, 11.15, min(0.55, inner * 0.3), 10))
            g.sheet(f, disc_((a + c) / 2 if g is fr else a + 0.1 + (c - a) / 2, 11.75, 0.17).difference(disc_((a + c) / 2 if g is fr else a + 0.1 + (c - a) / 2, 11.75, 0.1)), 0.06, thick=0.06, color=wall, mat=STONE)
        g.sheet(b, relief, 0.07, thick=0.07, color=wall, mat=BRICK)
        g.band(11.5, 0.12, 0.12, color=wall, mat=BRICK)
        g.dentils(12.05, 0.14, 0.1, 0.1, 0.24, color=wall, mat=BRICK)
        g.band(12.2, 0.4, 0.12, color=wall, mat=BRICK)
        # Moulding with a row of teeth above the ground floor
        a, c = (0.0, W) if g is fr else (0.0, W)
        g.band(4.42, 0.1, 0.14, a, c, color=wall, mat=STONE)
        g.dentils(4.28, 0.14, 0.12, 0.09, 0.18, a, c, color=(224, 224, 226), mat=STONE)
        g.band(4.2, 0.08, 0.1, a, c, color=wall, mat=STONE)
    # Cast iron: black posts, teal panels, red doors
    iron_kw = {"color": iron, "mat": PAINT}
    fr.box(b, 0, L, 3.55, 4.2, 0, 0.16, **iron_kw)
    fr.moulding(b, [(0.16, 0), (0.24, 0.05), (0.26, 0.16), (0, 0.2)], 4.08, 0, L, **iron_kw)
    shopfront(fr, 0.12, L - 0.12, 3.6, [("C", 0.34), ("F", 1.15), ("C", 0.34), ("W", 2.1), ("C", 0.34), ("W", 2.0), ("C", 0.34), ("FF", 1.5), ("C", 0.34), ("W", 2.0), ("C", 0.34), ("W", 2.0), ("C", 0.34)], club, "bar", teal, glass=(0.75, 2.75), column="square", col_color=iron, accent=iron, door_color=red, frame=(22, 46, 56))
    east.box(b, E - 4.2, E, 3.55, 4.2, 0, 0.16, **iron_kw)
    shopfront(east, E - 4.1, E - 0.15, 3.6, [("C", 0.34), ("W", 1.5), ("C", 0.34), ("FF", 1.5), ("C", 0.34)], club, "bar", teal, glass=(0.75, 2.75), column="square", col_color=iron, accent=iron, door_color=red, frame=(22, 46, 56))
    for s0, s1 in ((1.1, 2.1), (2.6, 3.5)):
        east.sheet(b, rect(s0, -0.3, s1, 3.0), -0.2, color=(210, 202, 186), mat=PAINT)
        east.box(f, s0 + 0.1, s1 - 0.1, 0.1, 2.3, -0.2, -0.16, color=(60, 56, 54), mat=PAINT)
    # A mural in the colours of the one that is there, drawn anew
    x0, x1, y0, y1 = E - 11.6, E - 4.7, 0.55, 3.85
    panel = rect(x0, y0, x1, y1)
    east.sheet(b, panel, 0.02, color=(34, 92, 140), mat=PAINT)
    w = x1 - x0
    sun = disc_(x0 + w * 0.36, y0 + 1.0, 0.95)
    east.sheet(f, panel.intersection(shapely.union_all([shapely.Polygon([(x0 + w * 0.36, y0 + 1.0), (x0 + w * 0.36 + 9 * np.cos(t - 0.09), y0 + 1.0 + 9 * np.sin(t - 0.09)), (x0 + w * 0.36 + 9 * np.cos(t + 0.09), y0 + 1.0 + 9 * np.sin(t + 0.09))]) for t in np.linspace(0.25, 2.9, 8)])), 0.024, color=(44, 122, 168), mat=PAINT)
    east.sheet(f, sun, 0.028, color=(232, 168, 60), mat=PAINT)
    east.sheet(f, panel.intersection(shapely.Polygon([(x0 + w * 0.5, y0), (x0 + w * 0.72, y0 + 2.1), (x0 + w * 0.94, y0)])), 0.032, color=(214, 104, 50), mat=PAINT)
    east.sheet(f, panel.intersection(shapely.Polygon([(x0 + w * 0.72, y0), (x0 + w * 0.72, y0 + 2.1), (x0 + w * 0.94, y0)])), 0.034, color=(178, 74, 44), mat=PAINT)
    t = np.linspace(x0, x1, 40)
    for k, c in enumerate(((236, 226, 200), (30, 60, 112), (90, 170, 190))):
        wave = [(x, y0 + 0.62 - 0.2 * k + 0.12 * np.sin(x * 2.1 + k)) for x in t]
        east.sheet(f, panel.intersection(shapely.Polygon([*wave, (x1, y0), (x0, y0)])), 0.036 + 0.003 * k, color=c, mat=PAINT)
    for k in range(5):
        x, y = x0 + w * (0.62 + 0.07 * k), y0 + 2.45 + 0.35 * np.sin(k * 1.4)
        east.sheet(f, shapely.union_all([affinity.rotate(disc_(x, y, 0.13, 0.09), 20), rect(x + 0.09, y, x + 0.12, y + 0.42)]), 0.04, color=(240, 232, 212), mat=PAINT)
    for g, xs in ((fr, (3.0, 7.0, 11.0)), (east, (E - 7.0, E - 15.0))):
        for x in xs:
            g.rod(f, [(x, 12.6, -0.15), (x, 12.95, 1.0)], 0.02, color=BLACK, mat=PAINT)
            f.box(g.at(x, 12.9, 1.05), (0.55, 0.1, 0.4), yaw=g.yaw, color=(56, 58, 58), mat=PAINT)
    speaker(fr, 0.5, 5.2, 0.5, 0.95)
    se.wet_willies(east)
    for x, key in ((3.0, "ww_a"), (L - 1.4, "ww_b")):
        se.window_neon(fr, key, club, x, 1.75, [("outline", "WET", 0, 0.3, 0.26, "limelight", "red"), ("outline", "WILLIE'S", 0, 0.0, 0.24, "limelight", "red")], -0.22)
    bl.place("wet_willies", "Wet Willie's", "Frozen-drink bar at the corner of Rufus Thomas Boulevard, behind one of the best kept cast-iron fronts of the street.", top=12.6)


def tin_roof(bl):
    S = SITE["tin_roof"]
    wall, red, stone = (110, 74, 62), (84, 34, 34), (150, 140, 126)
    top = 9.9
    mass(bl, "tin_roof", S["roof"], top, wall, coping=(120, 100, 90), back=(132, 92, 76), skip={0, 9, 8})
    rooftop(bl, "tin_roof", S["roof"], 76, 1.6)
    fr, side = Front.of(bl, "tin_roof"), Front.of(bl, "tin_roof", 9)
    b, f, L = bl.m, bl.f, fr.length
    xs = 1.5 + (L - 3.0) / 4 * np.arange(5)
    up = row(fr, xs, 4.75, 1.95, 2.35, pair=2, frame=red, sill=0.08, trim=stone, hood="flat")
    spans = [(0.45, L / 3 - 0.2), (L / 3 + 0.2, L * 2 / 3 - 0.2), (L * 2 / 3 + 0.2, L - 0.45)]
    fr.shops(top, up, spans, 3.45, wall)
    club, dark = "tin-roof", (58, 30, 30)
    shopfront(fr, *spans[0], 3.45, [("O", 1.0), ("O", 1.0)], club, "stage", dark, glass=(1.05, 2.75), transom=True, recess=0.25)
    shopfront(fr, *spans[1], 3.45, [("W", 0.9), ("DD", 1.8), ("W", 0.9)], club, "bar", dark, glass=(0.7, 2.75), transom=True, recess=0.25)
    shopfront(fr, *spans[2], 3.45, [("O", 1.0), ("O", 1.0)], club, "bar", dark, glass=(1.05, 2.75), transom=True, recess=0.25)
    fr.band(4.05, 0.18, 0.09, color=stone, mat=STONE)
    # A deep cornice runs round the corner
    for g in (fr, Front.of(bl, "tin_roof", 1), Front.of(bl, "tin_roof", 2)):
        g.moulding(b, [(0, 0), (0.1, 0.04), (0.14, 0.24), (0.34, 0.34), (0.62, 0.42), (0.7, 0.5), (0.7, 0.72), (0, 0.8)], 8.95, color=(96, 54, 50), mat=PAINT)
        g.dentils(8.98, 0.22, 0.22, 0.12, 0.36, color=(96, 54, 50), mat=PAINT)
        g.band(8.2, 0.12, 0.05, color=wall, mat=BRICK)
    for s in (0.22, L / 3, L * 2 / 3, L - 0.22):
        fr.box(b, s - 0.22, s + 0.22, -1.0, 7.9, 0, 0.07, color=wall, mat=BRICK)
    # Counters with stools under the open windows
    for s0, s1 in (spans[0], spans[2]):
        for x in np.linspace(s0 + 0.5, s1 - 0.5, 5):
            f.lathe([(0.17, 0), (0.03, 0.03), (0.03, 0.68), (0.17, 0.7), (0.17, 0.76), (0, 0.76)], center=fr.at(x, 0, 0.42), sides=8, color=(150, 152, 154), mat=METAL)
    side.wall(-SUNK, top, [], 0.2, color=wall, mat=BRICK)
    short = Front.of(bl, "tin_roof", 8)
    short.wall(-SUNK, top, [], 0.2, color=wall, mat=BRICK)
    for x in (2.6, L - 2.6):
        speaker(fr, x, 4.3)
    se.tin_roof(fr)
    se.window_neon(fr, "tin_open", club, L * 0.5 - 1.75, 1.6, [("outline", "OPEN", 0, 0.0, 0.2, "archivo-black", "red"), ("oval", 0, 0.1, 0.5, 0.25, "blue")], -0.29)
    bl.place("tin_roof", "Tin Roof", "Live-music bar of a chain from Nashville at 315 Beale, with a guitar neck for a sign.", top=9.9)


def tin_roof_yard(bl):
    """Low building with an open roof terrace under a white tent."""
    S = SITE["tin_roof_yard"]
    y = S["pavement"]
    wall = (122, 82, 68)
    mass(bl, "tin_roof_yard", 3.9, 4.7, wall, coping=(120, 100, 90), roof_color=(110, 96, 84))
    fr = Front.of(bl, "tin_roof_yard")
    b, f, L = bl.m, bl.f, fr.length
    spans = [(0.5, 5.0), (5.5, 10.0)]
    niche = rect(L - 3.6, 0.35, L - 0.5, 3.6)
    fr.shops(4.7, [niche], spans, 3.15, wall, behind={"color": (28, 30, 40), "mat": MATTE}, depth=0.25)
    shopfront(fr, *spans[0], 3.15, [("O", 1.0), ("O", 1.0)], "tin-roof", "bar", (58, 30, 30), glass=(1.05, 2.8), transom=False)
    shopfront(fr, *spans[1], 3.15, [("W", 1.2), ("FF", 1.6), ("W", 1.2)], "tin-roof", "bar", (58, 30, 30), glass=(0.8, 2.8), transom=False)
    fr.band(3.5, 0.12, 0.06, color=(150, 140, 126), mat=STONE)
    fr.dentils(4.2, 0.12, 0.07, 0.11, 0.3, color=wall, mat=BRICK)
    # Wings to stand between, on a dark ground: a plain drawing in place of the painted one
    m = L - 2.05
    for side in (-1, 1):
        for k in range(7):
            a = np.radians(68 - 15 * k)
            r = 1.32 - 0.09 * k
            tip = (m + side * (0.2 + r * np.cos(a)), 2.15 + r * np.sin(a) * 0.92)
            root = (m + side * 0.2, 2.3 - 0.12 * k)
            d = np.array([-(tip[1] - root[1]), tip[0] - root[0]])
            d = d / np.hypot(*d) * (0.1 - 0.006 * k)
            mid = np.array([(root[0] * 0.45 + tip[0] * 0.55), (root[1] * 0.45 + tip[1] * 0.55)])
            leaf = shapely.Polygon([root, tuple(mid + d), tip, tuple(mid - d)]).buffer(0)
            fr.sheet(f, leaf.intersection(niche), -0.235, color=((232, 196, 96), (226, 226, 230), (120, 180, 214))[k % 3], mat=PAINT)
    fr.text(f, m, 0.62, "MEMPHIS", 0.44, "anton", out=-0.235, depth=0.01, color=(214, 212, 204), mat=PAINT)
    # The tent
    p = arch.grow(arch.ccw(bl.rel(S["ring"])), -0.9)
    c = p.mean(0)
    mid = [(p[0] + p[1]) / 2 * 0.72 + c * 0.28, (p[2] + p[3]) / 2 * 0.72 + c * 0.28]
    for i in range(4):
        q0, q1 = p[i], p[(i + 1) % 4]
        tops = {0: (mid[0], mid[0]), 1: (mid[0], mid[1]), 2: (mid[1], mid[1]), 3: (mid[1], mid[0])}[i]
        v = [arch.up(q0, y + 6.35), arch.up(q1, y + 6.35), arch.up(tops[1], y + 7.4), arch.up(tops[0], y + 7.4)]
        b.flat(v, [(0, 1, 2, 3), (3, 2, 1, 0)], color=(226, 226, 222))
    for q in p:
        b.tube([(q[0], y + 3.9, -q[1]), (q[0], y + 6.4, -q[1])], 0.045, sides=6, color=(200, 202, 204), mat=METAL)
    g = Sign("tin_strings", "tin-roof")
    o = bl.origin
    for t in np.linspace(0.05, 0.95, 14):
        for u, v in ((p[0], p[1]), (p[1], p[2]), (p[3], p[0])):
            q = u + (v - u) * t
            g.tube([(q[0] + o[0], y + 6.3, -(q[1] + o[1]))], "bulb", 0.028)
    g.floor = y + 3.9
    bl.place("tin_roof_yard", "Tin Roof terrace", "Low bar with a roof terrace under a tent, on the ground of a house that is gone.", top=4.7)


def peoples(bl):
    S = SITE["peoples"]
    wall, white, blue = (160, 84, 58), (214, 210, 200), (44, 84, 156)
    mass(bl, "peoples", S["roof"], S["top"], wall, coping=white, back=(150, 100, 82))
    rooftop(bl, "peoples", S["roof"], 77, 1.3)
    fr = Front.of(bl, "peoples")
    b, f, L = bl.m, bl.f, fr.length
    top = S["top"]
    n = 6
    xs = 1.55 + (L - 3.1) / (n - 1) * np.arange(n)
    up = row(fr, xs, 5.0, 1.2, 2.25, frame=(206, 214, 226), sill=0.09, trim=white, hood="flat")
    fr.shops(top, up, [(0.35, L / 2 - 0.2), (L / 2 + 0.2, L - 0.35)], 3.75, wall)
    fr.moulding(b, [(0, 0), (0.1, 0.04), (0.14, 0.2), (0.34, 0.34), (0.38, 0.5), (0, 0.56)], top - 0.62, color=white, mat=PAINT)
    fr.dentils(top - 0.72, 0.12, 0.12, 0.1, 0.24, color=white, mat=PAINT)
    fr.band(8.0, 0.1, 0.05, color=white, mat=STONE)
    club = "peoples"
    kw = {"glass": (0.7, 2.75), "door_color": (34, 66, 130), "frame": (52, 98, 176), "panel": (40, 76, 146)}
    shopfront(fr, 0.35, L / 2 - 0.2, 3.75, [("W", 1.9), ("W", 1.9), ("DD", 1.8), ("W", 1.9)], club, "bar", blue, **kw)
    shopfront(fr, L / 2 + 0.2, L - 0.35, 3.75, [("W", 1.9), ("F", 1.1), ("W", 1.9), ("W", 1.9)], club, "bar", blue, **kw)
    fr.box(b, 0.2, L - 0.2, 3.75, 4.25, 0, 0.14, color=blue, mat=PAINT)
    fr.moulding(f, [(0.14, 0), (0.24, 0.05), (0.26, 0.14), (0, 0.18)], 4.2, 0.15, L - 0.15, color=(60, 108, 188), mat=PAINT)
    fr.text(f, L * 0.3, 3.88, "BILLIARDS", 0.24, "bevan", out=0.14, depth=0.02, color=(236, 230, 212), mat=PAINT)
    fr.text(f, L * 0.72, 3.88, "PEOPLE'S ON BEALE", 0.24, "bevan", out=0.14, depth=0.02, color=(236, 230, 212), mat=PAINT)
    for s in (0.2, L / 2, L - 0.2):
        fr.box(b, s - 0.2, s + 0.2, -1.0, top - 0.75, 0, 0.09, color=wall, mat=BRICK)
    downpipe(fr, L - 0.12, 0.2, top - 0.6, (96, 96, 94))
    se.peoples(fr)
    se.window_neon(fr, "peoples_pool", club, 1.9, 1.6, [("outline", "POOL", 0, 0.16, 0.26, "archivo-black", "aqua"), ("line", [(-0.5, 0.05), (0.5, 0.05)], "red")], -0.22)
    se.window_neon(fr, "peoples_beer", club, L - 1.5, 1.6, [("script", "Beer", 0, 0.1, 0.32, "yellowtail", "gold"), ("oval", 0, 0.22, 0.5, 0.36, "red")], -0.22)
    bl.place("peoples", "People's on Beale", "Pool tables and a stage at 323 Beale, named after an older billiard hall of the street. The house went up when the street was rebuilt in the 1980s.", top=top)


def old_daisy(bl):
    """The Daisy of 1917: a half dome open to the street, like the bell of a horn."""
    S = SITE["old_daisy"]
    y, cream, maroon = S["pavement"], (228, 216, 186), (100, 20, 26)
    mass(bl, "old_daisy", 7.2, 7.4, (150, 104, 86), coping=(150, 146, 138), back=(142, 96, 78))
    rooftop(bl, "old_daisy", 7.2, 78, 0.8)
    fr = Front.of(bl, "old_daisy")
    b, f, L = bl.m, bl.f, fr.length
    m, r, spring = L / 2, 2.87, 2.72
    towers = (1.35, L - 1.35)
    # Outline: two round-headed towers and a flat gable between them
    a = np.linspace(0, np.pi, 17)
    gable = shapely.Polygon([(1.9, 0), (L - 1.9, 0), (L - 1.9, 7.75), *[(m + (m - 1.9) * np.cos(t), 7.75 + 1.15 * np.sin(t)) for t in np.linspace(0, np.pi, 25)][1:-1], (1.9, 7.75)])
    shape = shapely.union_all([gable, *[shapely.Polygon([(x - 1.3, -1.5), (x + 1.3, -1.5), (x + 1.3, 7.9), *[(x + 1.3 * np.cos(t), 7.9 + 1.0 * np.sin(t)) for t in a][1:-1], (x - 1.3, 7.9)]) for x in towers], rect(0, -1.5, L, 6.0)])
    mouth = shapely.Polygon([(m - r, -1.6), (m + r, -1.6), (m + r, spring), *[(m + r * np.cos(t), spring + r * np.sin(t)) for t in np.linspace(0, np.pi, 31)][1:-1], (m - r, spring)])
    slits = [rect(x - 0.3, 4.55, x + 0.3, 6.35) for x in towers]
    cut = shape.difference(shapely.union_all([mouth, *slits]))
    fr.sheet(b, cut, 0.0, both=True, thick=0.45, color=cream, mat=MATTE)
    LIT_wall(fr, [mouth, *slits], cream, 0.0, 9.0)
    ink = lambda g, out=0.025, thick=0.025, c=maroon, bb=None, mat=PAINT: fr.sheet(bb or b, g.intersection(cut), out, thick=thick, color=c, mat=mat)
    arcs = lambda x, yy, r0, r1, t0=0.0, t1=np.pi, n=28, k=1.0: shapely.Polygon([*[(x + r1 * np.cos(t), yy + k * r1 * np.sin(t)) for t in np.linspace(t0, t1, n)], *[(x + r0 * np.cos(t), yy + k * r0 * np.sin(t)) for t in np.linspace(t1, t0, n)]])
    line = lambda pts, w: shapely.LineString(pts).buffer(w / 2, cap_style="flat", join_style="mitre")
    # The arch: moulded edge, a ring for the bulbs, a maroon line round it
    ink(arcs(m, spring, r, r + 0.14, n=36), 0.07, 0.07)
    ink(arcs(m, spring, 3.66, 3.78, n=36), 0.03, 0.03)
    ink(arcs(m, spring, r + 0.2, 3.6, n=36), 0.02, 0.02, (232, 222, 196))
    # Gable with a band of lozenges
    top = lambda d: [(m + (m - 1.9) * np.cos(t), 7.75 - d + 1.15 * np.sin(t)) for t in np.linspace(0.13, np.pi - 0.13, 25)]
    ink(line(top(0.10), 0.09), 0.05, 0.05)
    ink(line(top(0.42), 0.05), 0.03, 0.03)
    for px, py in np.array(top(0.26))[1:-1]:
        ink(shapely.Polygon([(px - 0.12, py), (px, py - 0.09), (px + 0.12, py), (px, py + 0.09)]), 0.03, 0.02, bb=f)
    for g in shapely.union_all(text_shape("DAISY", "righteous", 0.27, spacing=0.12)[0]).geoms:
        fr.sheet(f, affinity.translate(g, m, 7.32), 0.04, thick=0.04, color=maroon, mat=PAINT)
    for d in (-1, 1):  # hanging triangles beside the arch
        ink(shapely.Polygon([(m + d * 3.0, 7.25), (m + d * 3.45, 7.35), (m + d * 3.3, 6.55)]).difference(shapely.Polygon([(m + d * 3.09, 7.2), (m + d * 3.36, 7.26), (m + d * 3.27, 6.78)])), 0.025, 0.02, bb=f)
    for x in towers:
        frame = lambda d, w: line([(x - 1.3 + d, 2.95), (x - 1.3 + d, 7.9), *[(x - (1.3 - d) * np.cos(t), 7.9 + (1.0 - d * 0.8) * np.sin(t)) for t in a][1:-1], (x + 1.3 - d, 7.9), (x + 1.3 - d, 2.95)], w)
        ink(frame(0.12, 0.08), 0.04, 0.04)
        ink(frame(0.32, 0.05), 0.025, 0.025)
        ink(line([(x - 0.42, 3.05), (x - 0.42, 6.45), *[(x - 0.42 * np.cos(t), 6.45 + 0.42 * np.sin(t)) for t in a][1:-1], (x + 0.42, 6.45), (x + 0.42, 3.05)], 0.07), 0.05, 0.05)
        ring = disc_(x, 7.85, 0.42)
        ink(ring.difference(disc_(x, 7.85, 0.34)), 0.03, 0.03)
        loz = lambda s, yy: shapely.Polygon([(x - s, yy), (x, yy - s * 1.15), (x + s, yy), (x, yy + s * 1.15)])
        ink(loz(0.24, 7.85).difference(loz(0.15, 7.85)), 0.03, 0.03)
        ink(loz(0.24, 3.75).difference(loz(0.13, 3.75)), 0.03, 0.03)
        for d in (-0.22, 0.0, 0.22):
            ink(rect(x + d - 0.02, 6.98, x + d + 0.02, 7.42), 0.025, 0.02, bb=f)
            ink(disc_(x + d, 6.95, 0.045), 0.03, 0.02, bb=f)
        # Narrow leaded windows
        fr.sheet(b, rect(x - 0.3, 4.55, x + 0.3, 6.35), -0.25, color=(40, 36, 40), mat=GLASS)
        fr.sheet(f, rect(x - 0.3, 4.55, x + 0.3, 6.35), -0.22, color=(120, 90, 70), mat=LATTICE)
        # Base with a maroon entablature that arches over the poster case
        fr.box(b, x - 1.32, x + 1.32, 2.42, 2.95, 0, 0.16, color=maroon, mat=PAINT)
        fr.sheet(b, disc_(x, 2.95, 0.62, 0.36).intersection(rect(0, 2.95, L, 4)), 0.16, thick=0.16, color=maroon, mat=PAINT)
        fr.moulding(b, [(0.16, 0), (0.3, 0.05), (0.3, 0.12), (0, 0.16)], 2.8, x - 1.36, x + 1.36, color=(118, 26, 32), mat=PAINT)
        for d in (-0.88, 0.88):
            fr.sheet(f, disc_(x + d, 2.66, 0.13).difference(disc_(x + d, 2.66, 0.06)), 0.19, thick=0.03, color=(196, 160, 96), mat=PAINT)
            fr.box(f, x + d - 0.1, x + d + 0.1, 2.05, 2.25, 0, 0.03, color=maroon, mat=PAINT)
        fr.box(b, x - 0.46, x + 0.46, 0.75, 2.05, 0, 0.06, color=maroon, mat=PAINT)
        fr.box(f, x - 0.36, x + 0.36, 0.85, 1.95, 0.06, 0.066, color=(206, 200, 186), mat=PAINT)
        fr.box(f, x - 0.27, x + 0.27, 1.1, 1.75, 0.066, 0.072, color=((120, 60, 50), (60, 80, 110))[int(x > m)], mat=PAINT)
        fr.box(b, x - 1.33, x + 1.33, -0.6, 0.38, 0, 0.09, color=maroon, mat=PAINT)
        fr.box(f, x - 1.33, x + 1.33, 0.5, 0.58, 0, 0.05, color=maroon, mat=PAINT)
    # Crest at the crown of the arch
    crest = shapely.union_all([disc_(m, spring + 3.32, 0.34, 0.2), *[affinity.rotate(disc_(m + d * 0.42, spring + 3.3, 0.3, 0.09), d * -22) for d in (-1, 1)]])
    fr.sheet(f, crest, 0.12, thick=0.1, color=(176, 142, 78), mat=PAINT)
    swag = shapely.LineString([(m + 0.5 * np.cos(t), spring + 2.78 + 0.34 * np.sin(t)) for t in np.linspace(np.pi, 2 * np.pi, 12)]).buffer(0.07)
    fr.sheet(f, swag, 0.14, thick=0.08, color=(214, 200, 164), mat=PAINT)
    # The bell: ribs of red plaster that run together at the back
    nu, nv = 24, 7
    depth = 2.5
    g = lambda i, j, o=0.0: fr.at(m + (r - o) * np.cos(np.pi * i / nu) * np.cos(np.pi / 2 * j / nv), spring - 0.02 + (r - o) * np.sin(np.pi * i / nu) * np.cos(np.pi / 2 * j / nv), -0.05 - depth * np.sin(np.pi / 2 * j / nv))
    red = (118, 18, 24)
    for i in range(nu):
        for j in range(nv):
            v = [g(i, j), g(i + 1, j), g(i + 1, j + 1), g(i, j + 1)]
            b.flat(v, [(0, 1, 2, 3)] if j < nv - 1 else [(0, 1, 2)], color=tuple(int(c * (1.0 if i % 2 else 0.86)) for c in red), mat=PAINT, ao=1.0 - 0.45 * j / nv)
        if i % 2 == 0:
            f.tube([g(i, j, 0.03) for j in range(nv)], 0.02, sides=4, color=(150, 34, 34), mat=PAINT)
    f.tube([g(i, 5, 0.04) for i in range(nu + 1)], 0.03, sides=4, color=(190, 146, 66), mat=METAL)
    for i in range(1, nu, 2):
        f.lathe([(0.0, -0.1), (0.06, 0.0), (0.0, 0.1)], center=g(i, 5.4, 0.05), sides=6, color=(196, 152, 70), mat=METAL)
    # Lobby below: angled walls with doors, the ticket booth in the middle
    fr.box(b, m - r, m + r, 2.42, 2.76, -0.5, 0.02, color=maroon, mat=PAINT, skip=())
    back = -3.4
    b.flat([fr.at(m - r, 2.45, back), fr.at(m + r, 2.45, back), fr.at(m + r, 2.45, -0.4), fr.at(m - r, 2.45, -0.4)], [(0, 1, 2, 3)], color=(214, 200, 168), ao=0.8)
    b.flat([fr.at(m - r, 0.02, 0.0), fr.at(m + r, 0.02, 0.0), fr.at(m + r, 0.06, back), fr.at(m - r, 0.06, back)], [(0, 1, 2, 3)], color=(150, 144, 132), mat=CONCRETE)
    for d in (-1, 1):
        p0, p1 = fr.plan(m + d * r, -0.1) + bl.origin, fr.plan(m + d * 1.15, back) + bl.origin
        w = Front(bl, p0 if d < 0 else p1, p1 if d < 0 else p0, y)
        W = w.length
        dx = W * (0.62 if d < 0 else 0.38)
        w.sheet(b, rect(0, -0.5, W, 2.45), 0.0, color=(222, 206, 168), mat=MATTE)
        w.box(b, dx - 0.52, dx + 0.52, 0.05, 2.12, 0, 0.05, color=(206, 190, 150), mat=PAINT)
        w.box(f, dx - 0.4, dx + 0.4, 0.95, 1.98, 0.05, 0.06, color=(60, 50, 44), mat=GLASS)
        w.box(f, 0, W, 0.0, 0.22, 0, 0.03, color=maroon, mat=PAINT)
        q = W * (0.22 if d < 0 else 0.78)
        w.box(f, q - 0.28, q + 0.28, 0.85, 2.0, 0, 0.05, color=maroon, mat=PAINT)
        w.box(f, q - 0.21, q + 0.21, 0.93, 1.92, 0.05, 0.055, color=(212, 206, 190), mat=PAINT)
    fr.sheet(b, rect(m - 1.15, -0.5, m + 1.15, 2.45), back, color=(206, 188, 148), mat=MATTE)
    hexa = lambda rr: [np.array(fr.plan(m + rr * np.cos(t), -1.35 + rr * np.sin(t))) for t in np.radians([30, 90, 150, 210, 270, 330])]
    b.prism(shapely.Polygon(hexa(0.62)), y - 0.3, y + 1.0, color=maroon, mat=PAINT)
    b.prism(shapely.Polygon(hexa(0.56)), y + 1.0, y + 2.0, color=(26, 24, 26), mat=GLASS)
    b.prism(shapely.Polygon(hexa(0.7)), y + 2.0, y + 2.5, color=maroon, mat=PAINT, bottom=True)
    h = hexa(0.63)
    for k in range(6):
        u, v = h[k], h[(k + 1) % 6]
        w = Front(bl, *((u, v) if shapely.LinearRing(h).is_ccw else (v, u)) + np.array([bl.origin] * 2), y)
        w.box(f, 0.09, w.length - 0.09, 0.16, 0.86, 0, 0.012, color=(222, 212, 186), mat=PAINT)
        w.box(f, -0.03, 0.03, 1.0, 2.0, -0.05, 0.02, color=(170, 130, 70), mat=METAL)
    fr.text(f, m, 2.12, "329", 0.2, "cinzel", out=-1.35 + 0.72, depth=0.02, color=(226, 200, 130), mat=PAINT)
    lantern_ = fr.at(m, 4.2, -0.95)
    b.tube([lantern_ + [0, 1.35, 0], lantern_ + [0, 0.3, 0]], 0.012, sides=4, color=IRON, mat=METAL)
    b.lathe([(0.0, -0.3), (0.1, -0.24), (0.14, 0.18), (0.05, 0.3), (0, 0.32)], center=lantern_, sides=6, color=(255, 208, 140), mat=LAMP, light=0.5, prog=WITH_LAMPS)
    for x in (0.03, L - 0.03):
        downpipe(fr, x, 0.1, 7.6, (104, 102, 98), out=0.2)
    # Twenty-three bulbs on the ring
    g_ = Sign("old_daisy", "old-daisy", "dusk")
    g_.floor = y
    for t in np.linspace(np.radians(8), np.radians(172), 23):
        q = (m + 3.4 * np.cos(t), spring + 3.4 * np.sin(t))
        g_.tube([fr.world(*q, 0.09)], "bulb", 0.05)
        f.lathe([(0.1, 0.0), (0.07, 0.03), (0.0, 0.03)], center=fr.at(q[0], q[1], 0.02), sides=8, color=(196, 160, 96), mat=METAL)
    g_.lamp(fr.world(m, 4.0, -0.9), 700, "bulb")
    bl.place("old_daisy", "Historic Daisy Theatre", "Film and vaudeville house for Black Memphians, built in about 1917, with a half dome over its entrance. Closed since a fire in June 2025; its repair was approved in July 2026.", top=8.9)


def LIT_wall(fr, holes, color, y0, y1, brick=False):
    from kit import LIT

    LIT.append((fr, holes, color, brick, y0, y1))


def withers(bl):
    """Low brown brick front with a steel pergola on the roof: the museum on the west, Eel Etc. on the east."""
    S = SITE["withers"]
    wall, stone, bronze = (120, 92, 78), (176, 172, 162), (48, 38, 32)
    mass(bl, "withers", S["roof"] - 0.15, 5.35, wall, coping=stone)
    rooftop(bl, "withers", S["roof"] - 0.15, 79, 1.2)
    fr = Front.of(bl, "withers")
    b, f, L = bl.m, bl.f, fr.length
    kinds = [("D", 2.0), ("W", 4.0), ("D", 2.2), ("W", 3.6), ("D", 2.0), ("W", 1.8)]
    pier = 0.42
    k = (L - pier * (len(kinds) + 1)) / sum(w for _, w in kinds)
    s, spans = pier, []
    for q, w in kinds:
        spans.append((q, s, s + w * k))
        s += w * k + pier
    fr.shops(5.35, [], [(a, c) for _, a, c in spans], 3.85, wall)
    for q, a, c in spans:
        shop = c < 7.4
        place, look = ("eel-etc", "shop") if shop else ("withers", "museum")
        plan = [("FF", 1.0)] if q == "D" else [("W", 1.0)] * max(1, int(round((c - a) / 1.3)))
        shopfront(fr, a, c, 3.85, plan, place, look, bronze, glass=(0.55, 2.75), recess=0.3, plinth=(110, 84, 72))
    for e in [0.0, *[c for _, _, c in spans]]:
        fr.box(b, e, e + pier, -1.0, 4.35, 0, 0.1, color=wall, mat=BRICK)
        fr.box(f, e - 0.03, e + pier + 0.03, 0, 0.3, 0, 0.13, color=wall, mat=BRICK)
    fr.band(4.35, 0.08, 0.13, color=wall, mat=BRICK)
    fr.band(4.95, 0.3, 0.08, color=stone, mat=STONE)
    for x in np.arange(0.2, L, 0.6):
        fr.box(f, x - 0.006, x + 0.006, 4.95, 5.25, 0.08, 0.083, color=(110, 106, 98), mat=STONE)
    # Steel ribs in a long flat arc behind the parapet
    steel = (150, 156, 158)
    t = np.linspace(0, 1, 13)
    arc = lambda out, up: [fr.at(0.3 + (L - 0.6) * q, 5.3 + up + 1.9 * np.sin(np.pi * (0.12 + 0.76 * q)), -out) for q in t]
    for out, up in ((1.2, 0.0), (2.4, 0.25), (3.6, 0.35)):
        f.tube(arc(out, up), 0.05, sides=5, color=steel, mat=METAL)
    lo, hi = arc(1.0, 0.02), arc(3.8, 0.38)
    for i in range(len(t) - 1):
        for u in (0.25, 0.75):
            p, q = lo[i] + (lo[i + 1] - lo[i]) * u, hi[i] + (hi[i + 1] - hi[i]) * u
            f.beam(p, q, 0.04, 0.1, color=steel, mat=METAL)
    for q in (0.04, 0.35, 0.65, 0.96):
        x = 0.3 + (L - 0.6) * q
        h = 5.3 + 1.9 * np.sin(np.pi * (0.12 + 0.76 * q))
        f.tube([fr.at(x, 4.8, -2.4), fr.at(x, h + 0.2, -2.4)], 0.05, sides=5, color=steel, mat=METAL)
    # Eel Etc.: navy scalloped cloth
    navy = (38, 48, 84)
    awning(fr, 0.05, 7.1, 4.3, out=1.5, drop=1.25, colors=(navy, (42, 53, 92)), stripe=0.42, valance=0.24)
    n = np.cross(fr.at(1, 4.3 - 1.25, 1.5) - fr.at(0, 4.3 - 1.25, 1.5), fr.at(0, 4.3, 0) - fr.at(0, 4.3 - 1.25, 1.5))
    n /= np.linalg.norm(n)
    up = fr.at(0, 4.3, 0) - fr.at(0, 3.05, 1.5)
    up /= np.linalg.norm(up)
    for words, h, cap, font, color in (("EEL ETC.", 1.0, 0.5, "source-serif-4", (234, 234, 230)), ("Fashions", 0.5, 0.34, "yellowtail", (196, 48, 52)), ("EST. 1983", 0.16, 0.2, "archivo-black", (226, 226, 222))):
        base = fr.at(3.6, 3.05, 1.5) + up * h + n * 0.012
        f.text(words, base, fr.right, up, cap, font=font, weight=800 if font == "source-serif-4" else None, align="center", color=color, mat=PAINT, depth=0.003)
    se.eel(fr)
    a, c = spans[1][1:]
    se.window_neon(fr, "eel_window", "eel-etc", (a + c) / 2, 1.55, [("script", "eel", -0.1, 0.45, 0.42, "sacramento", "ice"), ("script", "etc", 0.1, 0.0, 0.42, "sacramento", "ice")], -0.33)
    se.withers(fr)
    bl.place("withers", "Withers Collection Museum", "Last studio of the photographer Ernest C. Withers, who recorded the civil rights years; his archive has been shown here since 2011.", top=5.35)
    bl.place("eel", "Eel Etc. Fashions", "Eel-skin leather and clothes at 333 Beale, a family shop since 1983.", ring=[fr.plan(0, 0.2), fr.plan(7.2, 0.2), fr.plan(7.2, -8), fr.plan(0, -8)], top=5.3)


def low_row(bl):
    """335 to 345: a yard under a pergola and two plain brick fronts with green awnings, empty since the tap room left."""
    wall, green, stone = (122, 90, 76), (38, 74, 60), (150, 140, 128)
    b, f = bl.m, bl.f
    S = SITE["n335"]
    y = S["pavement"]
    mass(bl, "n335", 4.0, 4.3, wall, skip={1})
    fr = Front.of(bl, "n335")
    L = fr.length
    back = fr.part(0, L, -2.6)
    back.wall(-SUNK, 4.3, [rect(0.6, 0.9, L - 0.6, 3.0)], 0.2, behind={"color": (24, 24, 26), "mat": MATTE}, color=wall, mat=BRICK)
    lights_ = pane(b, (L - 1.2) / 4, 2.1, (40, 40, 42), bar=0.05, level=0.0, blinds=0.0)
    p, q = back.plan(0.6, -0.12), back.plan(L - 0.6, -0.12)
    b.wall((p[0], -p[1]), (q[0], -q[1]), y + 0.9, y + 3.0, part=lights_, cols=4, rows=1, color=(40, 40, 42), mat=PAINT)
    b.flat([fr.at(0, 0.02, 0), fr.at(L, 0.02, 0), fr.at(L, 0.02, -2.6), fr.at(0, 0.02, -2.6)], [(0, 1, 2, 3)], color=(140, 132, 120), mat=CONCRETE)
    dark = {"color": (46, 42, 40), "mat": PAINT}
    for x in (0.15, L / 2, L - 0.15):
        b.tube([fr.at(x, -0.3, -0.15), fr.at(x, 3.6, -0.15)], 0.07, sides=6, **dark)
    fr.beam(b, (0, 3.65, -0.15), (L, 3.65, -0.15), 0.12, 0.2, **dark)
    for x in np.arange(0.2, L, 0.55):
        fr.beam(f, (x, 3.8, 0.15), (x, 3.8, -2.7), 0.05, 0.14, **dark)
    arch.railing(f, [(*fr.plan(0.1, -0.05), y), (*fr.plan(L * 0.6, -0.05), y)], h=1.05, color=BLACK, step=0.13)
    for key, top, plan in (("n341", 5.7, 3), ("n345", 5.35, 3)):
        S = SITE[key]
        mass(bl, key, S["roof"], top, wall, back=(140, 104, 86))
        rooftop(bl, key, S["roof"], 80 + plan + len(key) + int(top * 10), 1.0)
        fr = Front.of(bl, key)
        L = fr.length
        w = (L - 0.4 * (plan + 1)) / plan
        spans = [(0.4 + k * (w + 0.4), 0.4 + k * (w + 0.4) + w) for k in range(plan)]
        fr.shops(top, [], spans, 3.5, wall)
        for k, (a, c) in enumerate(spans):
            shopfront(fr, a, c, 3.5, [("W", 1.0), ("W", 1.0)] if k != 1 else [("W", 0.7), ("D", 1.5), ("W", 0.7)], "street", "dark", (44, 52, 48), glass=(0.6, 2.7), recess=0.25)
        for e in [0.0, *[c for _, c in spans]]:
            fr.box(b, e, e + 0.4, -1.0, 4.2, 0, 0.08, color=wall, mat=BRICK)
        fr.band(4.2, 0.12, 0.12, color=wall, mat=BRICK)
        fr.dentils(top - 0.75, 0.14, 0.08, 0.12, 0.34, color=wall, mat=BRICK)
        fr.band(top - 0.6, 0.16, 0.1, color=wall, mat=BRICK)
        fr.box(b, 0, L, top - 0.14, top + 0.02, -0.02, 0.1, color=stone, mat=STONE)
        if key == "n341":
            fr.box(b, L / 2 - 1.4, L / 2 + 1.4, top, top + 0.45, -0.3, 0.05, color=wall, mat=BRICK, skip=())
            fr.box(b, L / 2 - 1.5, L / 2 + 1.5, top + 0.45, top + 0.55, -0.34, 0.1, color=stone, mat=STONE, skip=())
        awning(fr, 0.3, L - 0.3, 3.75, out=1.2, drop=0.85, colors=(green,), stripe=2.0, valance=0.26, scallop=False)
        bl.place(key, "341 Beale" if key == "n341" else "345 Beale", "Brick shop from the rebuilding of the street in the 1980s; a brewery's tap room was the last tenant.", top=top)
    bl.place("n335", "335 Beale", "A paved yard under a dark pergola between two shops.", top=4.3)


def gillis(bl):
    """One very tall storey on the corner of Fourth Street, with a glass half dome over the door."""
    S = SITE["gillis"]
    wall, stone, white, cream = (124, 92, 80), (142, 146, 146), (214, 212, 204), (204, 196, 170)
    mass(bl, "gillis", S["roof"], S["top"], wall, coping=(120, 120, 116), skip={0, 11, 10}, back=(140, 100, 84))
    rooftop(bl, "gillis", S["roof"], 85, 1.4)
    b, f = bl.m, bl.f
    top = S["top"]
    fr, cut, fourth = Front.of(bl, "gillis"), Front.of(bl, "gillis", 11), Front.of(bl, "gillis", 10)
    L, C, F = fr.length, cut.length, fourth.length
    m = L * 0.5
    dark = {"use": WAREHOUSE, "level": 0.003, "frame": white, "sill": 0.1, "trim": white}

    def glazed(g, xs, y0, w, h):
        return row(g, xs, y0, w, h, lights=(1, 1), depth=0.28, **dark)

    fan = arched(m, 2.8, 4.75, 6.15, 1.4, 18)
    low = glazed(fr, [m + d for d in (-3.15, -1.05, 1.05, 3.15)], 0.95, 1.3, 2.75)
    fr.wall(-SUNK, top, [fan, *low], 0.28, color=wall, mat=BRICK)
    fr.weather(top, [fan, *low], wall, 0.6)
    fr.sheet(b, fan, -0.26, color=(56, 62, 72), mat=GLASS)
    ring = lambda r0, r1: shapely.Polygon([*[(m + r1 * np.cos(t), 4.75 + r1 * np.sin(t)) for t in np.linspace(0, np.pi, 24)], *[(m + r0 * np.cos(t), 4.75 + r0 * np.sin(t)) for t in np.linspace(np.pi, 0, 24)]])
    for r0, r1, o in ((1.28, 1.4, -0.16), (0.86, 0.9, -0.22), (0.42, 0.46, -0.22)):
        fr.sheet(b if r1 == 1.4 else f, ring(r0, r1), o, thick=0.08, color=white, mat=PAINT)
    for t in np.radians([30, 60, 90, 120, 150]):
        fr.beam(f, (m + 0.44 * np.cos(t), 4.75 + 0.44 * np.sin(t), -0.22), (m + 1.32 * np.cos(t), 4.75 + 1.32 * np.sin(t), -0.22), 0.04, 0.04, color=white, mat=PAINT)
    fr.box(b, m - 1.42, m + 1.42, 4.62, 4.78, -0.26, 0.04, color=white, mat=PAINT)
    # The brick frame round the four windows and the arch over the fan stand a hand's breadth forward
    outer = rect(m - 4.25, -1.0, m + 4.25, 4.55)
    fr.sheet(b, outer.difference(shapely.union_all([rect(m - 4.0, 0.7, m + 4.0, 3.95)])).difference(shapely.union_all(low)), 0.1, thick=0.1, color=wall, mat=BRICK)
    fr.sheet(b, ring(1.42, 1.78), 0.08, thick=0.08, color=(110, 80, 70), mat=BRICK)
    for g, xs in ((fourth, [2.2 + (F - 4.4) / 6 * k for k in range(7)]),):
        holes = glazed(g, xs, 0.95, 1.5, 2.75)
        g.wall(-SUNK, top, holes, 0.28, color=wall, mat=BRICK)
        g.weather(top, holes, wall, 0.5)
        for x in xs:
            g.sheet(f, rect(x - 0.95, 3.72, x + 0.95, 3.95), 0.05, thick=0.05, color=wall, mat=BRICK)
    d0, d1 = C / 2 - 1.1, C / 2 + 1.1
    cut.wall(-SUNK, top, [rect(d0, -2, d1, 3.35)], 0.28, color=wall, mat=BRICK)
    door(cut, d0 + 0.05, d1 - 0.05, 2.75, -0.2, color=white, glass=0.0 + 0.05, leaves=2, place=None)
    for k in (-1, 1):
        x = C / 2 + k * 0.52
        cut.sheet(f, disc_(x, 1.62, 0.27, 0.72).difference(disc_(x, 1.62, 0.2, 0.64)), -0.17, thick=0.03, color=(200, 190, 160), mat=PAINT)
        cut.sheet(b, disc_(x, 1.62, 0.21, 0.65), -0.185, color=(60, 58, 56), mat=GLASS)
    cut.sheet(b, rect(d0, 2.75, d1, 3.35), -0.2, color=(70, 76, 84), mat=GLASS)
    # Quarter dome of leaded glass, cream with rows of blue
    R, H = C * 0.52, 1.55
    nu, nv = 16, 6
    q = lambda i, j: cut.at(C / 2 + R * np.cos(np.pi * i / nu) * np.cos(np.pi / 2 * j / nv), 3.55 + H * np.sin(np.pi / 2 * j / nv), R * np.sin(np.pi * i / nu) * np.cos(np.pi / 2 * j / nv))
    for i in range(nu):
        for j in range(nv):
            v = [q(i + 1, j), q(i, j), q(i, j + 1), q(i + 1, j + 1)]
            c = (72, 92, 136) if j == 1 or (j == 3 and i % 2) else cream
            b.flat(v, [(0, 1, 2, 3), (3, 2, 1, 0)] if j < nv - 1 else [(0, 1, 2), (2, 1, 0)], color=c, mat=PAINT, light=0.012, prog=WITH_LAMPS)
    for i in range(nu + 1):
        f.tube([q(i, j) for j in range(nv + 1)], 0.018, sides=4, color=(60, 60, 60), mat=METAL)
    for j in range(nv):
        f.tube([q(i, j) for i in range(nu + 1)], 0.03 if j == 0 else 0.014, sides=4, color=(60, 60, 60), mat=METAL)
    b.tube([q(i, 0) + [0, -0.12, 0] for i in range(nu + 1)], 0.09, sides=6, color=(50, 54, 58), mat=METAL)
    # Stone entablature right round the corner
    for g in (fr, cut, fourth):
        W = g.length
        g.band(top - 1.55, 0.12, 0.08, color=stone, mat=STONE)
        g.band(top - 1.43, 0.55, 0.04, color=stone, mat=STONE)
        g.dentils(top - 0.86, 0.16, 0.1, 0.13, 0.27, color=stone, mat=STONE)
        g.moulding(b, [(0, 0), (0.14, 0.02), (0.18, 0.16), (0.42, 0.26), (0.44, 0.42), (0, 0.5)], top - 0.7, -0.12, W + 0.12, color=stone, mat=STONE)
        g.box(b, 0, W, top - 0.22, top + 0.02, -0.02, 0.06, color=wall, mat=BRICK)
        g.box(b, 0, W, -1.0, 0.5, 0, 0.07, color=(104, 78, 68), mat=BRICK)
    for g, x in ((fr, 1.2), (cut, C / 2), (fourth, 5.0)):
        g.rod(f, [(x, top, -0.1), (x, top + 0.4, 0.6)], 0.022, color=BLACK, mat=PAINT)
        f.box(g.at(x, top + 0.45, 0.65), (0.6, 0.4, 0.08), yaw=g.yaw, color=(60, 62, 62), mat=PAINT)
    bl.place("gillis", "Gillis Brothers corner", "One tall storey at 349 Beale with a leaded-glass half dome over the corner door, named after the Gillis brothers, who from 1900 ran a grocery and a hotel for Black guests on the street.", top=top)


def build(bl):
    for make in (alfreds_patio, alfreds, n203, dyers, wet_willies, tin_roof, tin_roof_yard, peoples, old_daisy, withers, low_row, gillis):
        t = [sum(len(i) for i in b.i) for b in (bl.m, bl.f)]
        make(bl)
        u = [sum(len(i) for i in b.i) for b in (bl.m, bl.f)]
        print(f"  {make.__name__:<14} {u[0] - t[0]:>7} main {u[1] - t[1]:>7} fine")
