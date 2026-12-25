"""South side of Beale Street from Second Street to B.B. King Boulevard.

Fronts look north, so a wall's own coordinate s runs from its east end to its west end, as one sees it from the street.
"""
import numpy as np
import shapely
from shapely import affinity

import arch
import signs_east as se
import signs_west as sw
from kit import *
from kit import BLACK, LIT, SITE
from mesh_format import BRICK, CONCRETE, CORRUGATED, FLATS, GLASS, LAMP, MATTE, METAL, PAINT, STONE, WAREHOUSE, WITH_LAMPS, WOOD
from neon import Sign


def lights(fr, s0, s1, n, y0, y1, frame, place, look, gap=0.12, depth=0.16, split=0.0, sill=(170, 160, 146)):
    """A long row of panes in one frame; returns its opening. The room behind it can be lit."""
    w = (s1 - s0) / n
    back = -depth
    part = pane(fr.m, w, y1 - y0, frame, mull=(0, split), bar=0.05, use=WAREHOUSE, level=0.0, blinds=0.0)
    p, q = fr.plan(s0, back), fr.plan(s1, back)
    fr.m.wall((p[0], -p[1]), (q[0], -q[1]), y0 + fr.y, y1 + fr.y, part=part, cols=n, rows=1, color=frame, mat=PAINT)
    if place:
        Rooms.add(fr, s0, s1, y0, y1, back + 0.014, place, look)
    kw = {"color": frame, "mat": PAINT}
    for k in range(n + 1):
        x = min(max(s0 + w * k, s0 + gap / 2), s1 - gap / 2)
        fr.box(fr.m if k in (0, n) else fr.f, x - gap / 2, x + gap / 2, y0, y1, back, back + 0.09, **kw)
    fr.box(fr.f, s0, s1, y1 - gap * 0.8, y1, back, back + 0.09, **kw)
    fr.box(fr.f, s0 - 0.05, s1 + 0.05, y0 - 0.1, y0 + 0.03, back, 0.06, color=sill, mat=STONE)
    return rect(s0, y0, s1, y1)


def table(b, fr, s, out, color=(196, 60, 50)):
    """Pub table with two steel chairs."""
    c = fr.at(s, 0, out)
    b.lathe([(0.26, 0.0), (0.05, 0.04), (0.035, 0.7), (0.34, 0.71), (0.34, 0.75), (0.0, 0.75)], center=c, sides=8, color=color, mat=PAINT)
    for k in (-1, 1):
        q = fr.at(s + 0.62 * k, 0.24, out)
        b.box(q + [0, 0.2, 0], (0.4, 0.05, 0.4), yaw=fr.yaw, color=(44, 60, 96), mat=PAINT)
        b.box(q + fr.right * 0.19 * k + [0, 0.45, 0], (0.05, 0.5, 0.4), yaw=fr.yaw, color=(44, 60, 96), mat=PAINT)
        for x, z in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            foot, seat = fr.at(s + 0.62 * k + 0.19 * x, 0.0, out + 0.19 * z), fr.at(s + 0.62 * k + 0.16 * x, 0.43, out + 0.16 * z)
            b.beam(foot, seat, 0.024, 0.024, color=(44, 46, 50), mat=METAL)


def bb_kings(bl):
    """Two storeys of dark red brick on the corner of Second Street."""
    S = SITE["bbking"]
    wall, top, stone = S["wall"], S["top"], (150, 140, 128)
    mass(bl, "bbking", S["roof"], top, wall, skip={5, 6, 0}, coping=(104, 64, 56))
    rooftop(bl, "bbking", S["roof"], 51)
    b, f = bl.m, bl.f
    fr, cut, sec = (Front.of(bl, "bbking", k) for k in (5, 6, 0))
    L, M = fr.length, sec.length
    club = "bb-kings"
    white, dark = (214, 212, 206), (96, 104, 116)
    kw = {"place": club, "split": 0.0}
    piers = {fr: (0.22, 6.4, 14.0, L - 0.2), sec: (0.2, 6.9, 13.9, M - 0.2)}
    holes = {
        fr: [lights(fr, 0.75, 6.0, 5, 5.85, 8.25, dark, look="blue", **kw), lights(fr, 6.95, 13.5, 6, 5.85, 8.25, white, look="blue", **kw), lights(fr, 14.6, 17.3, 2, 5.85, 8.25, white, look="blue", **kw),
             lights(fr, 0.75, 6.0, 5, 3.35, 4.5, white, look="diner", depth=0.12, **kw), lights(fr, 6.95, 13.5, 6, 3.35, 4.5, white, look="bar", depth=0.12, **kw)],
        sec: [lights(sec, 0.8, 6.4, 5, 5.85, 8.25, white, look="blue", **kw), lights(sec, 7.45, 13.4, 6, 5.85, 8.25, white, look="blue", **kw), lights(sec, 14.5, 20.6, 6, 5.85, 8.25, dark, look="blue", **kw),
              lights(sec, 0.8, 6.4, 5, 3.35, 4.5, white, look="bar", depth=0.12, **kw), lights(sec, 7.45, 13.4, 6, 3.35, 4.5, white, look="bar", depth=0.12, **kw)],
        cut: [lights(cut, 0.45, cut.length - 0.45, 2, 5.85, 8.25, white, look="blue", **kw)],
    }
    spans = {fr: [(0.45, 13.8), (14.3, L - 0.35)], sec: [(0.5, 13.6)], cut: [(0.4, cut.length - 0.4)]}
    for g in (fr, sec, cut):
        g.shops(top, holes[g], spans[g], 2.9, wall)
        for s in piers.get(g, ()):
            g.box(b, s - 0.24, s + 0.24, 2.9, top + 0.1, 0, 0.14, color=wall, mat=BRICK)
            g.box(b, s - 0.3, s + 0.3, 9.35, top + 0.28, 0, 0.2, color=stone, mat=STONE)
        g.band(top - 0.25, 0.25, 0.06, color=(104, 64, 56), mat=BRICK)
        # Flat canopy that glows red from below
        g.box(b, -0.1, g.length + 0.1, 2.92, 3.08, 0, 1.15, color=(92, 40, 38), mat=PAINT, skip=())
    iron = (30, 30, 34)
    shopfront(fr, 0.45, 13.8, 2.9, [("W", 1.9), ("F", 1.0), ("W", 1.7), ("P", 0.4), ("W", 1.9), ("W", 1.9), ("W", 1.9), ("P", 0.4), ("W", 1.9)], club, "bar", iron, glass=(0.75, 2.7), transom=False, door_color=(150, 30, 34), mull=0.0, plinth=(84, 78, 74))
    shopfront(fr, 14.3, L - 0.35, 2.9, [("W", 1.0)], club, "stage", (40, 48, 74), glass=(1.0, 2.7), transom=False)
    shopfront(cut, 0.4, cut.length - 0.4, 2.9, [("FF", 1.0)], club, "bar", iron, door_color=(150, 30, 34), transom=False)
    shopfront(sec, 0.5, 13.6, 2.9, [("W", 1.9), ("W", 1.9), ("P", 0.4), ("W", 1.9), ("D", 1.6), ("W", 1.9), ("P", 0.4), ("W", 1.9), ("W", 1.9)], club, "bar", iron, glass=(0.75, 2.7), transom=False, door_color=(150, 30, 34), plinth=(84, 78, 74))
    fr.box(b, 14.55, 17.35, 3.35, 4.65, 0, 0.06, color=(224, 220, 210), mat=PAINT)
    fr.sheet(f, rect(14.55, 3.35, 17.35, 4.65).difference(rect(14.63, 3.43, 17.27, 4.57)), 0.07, color=(170, 30, 36), mat=PAINT)
    fr.text(f, 15.95, 4.08, "Good Eatin'", 0.34, "yellowtail", out=0.062, depth=0.006, color=(176, 34, 40), mat=PAINT)
    fr.text(f, 15.95, 3.58, "at B.B.'s", 0.34, "yellowtail", out=0.062, depth=0.006, color=(214, 130, 40), mat=PAINT)
    g = Sign("bbking_canopy", club)
    for h, s0, s1 in ((fr, 0.3, L), (cut, 0.0, cut.length), (sec, 0.0, 14.0)):
        g.tube([h.world(s0, 2.88, 1.02), h.world(s1, 2.88, 1.02)], "ruby", 0.01)
    g.floor = fr.y
    # Fenced terrace on the pavement
    pts = [fr.plan(6.7, 0.1), fr.plan(6.7, 2.9), fr.plan(L + 0.4, 2.9)]
    arch.railing(f, [(*p, fr.y) for p in pts], h=1.0, post=1.9, color=BLACK, step=0.14)
    for k, s in enumerate((7.8, 9.7, 11.6, 13.5, 15.4, 17.0)):
        table(f, fr, s, 1.7 + 0.5 * (k % 2), ((196, 60, 50), (222, 220, 212))[k % 2])
    for g, xs in ((fr, (2.2, 5.0, 9.5, 12.2)), (sec, (2.0, 8.0, 11.0))):  # floodlights over the parapet
        for s in xs:
            g.rod(f, [(s, top, -0.1), (s, top + 0.45, 1.3)], 0.022, color=BLACK, mat=PAINT)
            f.box(g.at(s, top + 0.4, 1.4), (0.4, 0.14, 0.26), yaw=g.yaw, color=(60, 62, 62), mat=PAINT)
    sw.bb_king(fr, "bbking_beale")
    sw.bb_king(sec, "bbking_second")
    k = 0.9
    body = [(0, 0.75), (0.13, 0.7), (0.2, 0.58), (0.13, 0.46), (0.17, 0.36), (0.27, 0.2), (0.2, 0.02), (0, -0.05)]
    guitar = [(x * k, y * k) for x, y in body] + [(-x * k, y * k) for x, y in body[::-1]]
    se.window_neon(fr, "bbk_upstairs", club, 15.95, 6.4, [("line", guitar, "sky"), ("line", [(-0.03, 0.66), (-0.03, 1.5)], "sky"), ("line", [(0.03, 0.66), (0.03, 1.5)], "sky"), ("box", -0.09, 1.5, 0.09, 1.75, "sky")], -0.13)
    # A plain lobster in the corner window
    claw = lambda m: [(m * 0.16, 0.5), (m * 0.3, 0.62), (m * 0.42, 0.8), (m * 0.34, 0.98), (m * 0.24, 0.84), (m * 0.2, 0.98), (m * 0.14, 0.8), (m * 0.22, 0.66)]
    items = [("oval", 0, 0.36, 0.14, 0.24, "red"), ("line", claw(1), "red"), ("line", claw(-1), "red"), ("line", [(0, 0.12), (-0.13, 0.02), (0.13, -0.06), (-0.11, -0.14), (0.1, -0.22), (0, -0.3)], "red")]
    items += [("line", [(m * 0.14, 0.4 - 0.1 * j), (m * 0.32, 0.36 - 0.13 * j)], "red") for m in (-1, 1) for j in range(3)]
    se.window_neon(fr, "bbk_lobster", club, 15.9, 1.6, items, -0.21)
    se.window_neon(fr, "bbk_beer", club, 11.0, 1.9, [("script", "Ice Cold", 0, 0.24, 0.17, "yellowtail", "sky"), ("script", "Beer", 0, -0.02, 0.24, "yellowtail", "white"), ("oval", 0, 0.18, 0.52, 0.34, "red")], -0.21)
    bl.place("bbking", "B.B. King's Blues Club, 143 Beale", "The first of the clubs that carry the guitarist's name opened here in May 1991; the stage is on the ground floor.", top=top)


def company_store(bl):
    S = SITE["company_store"]
    wall = S["wall"]
    mass(bl, "company_store", 5.1, 5.75, wall, coping=(96, 90, 82))
    fr = Front.of(bl, "company_store")
    L = fr.length
    copper = (150, 92, 50)
    fr.shops(5.75, [], [(0.35, L - 0.35)], 3.35, wall)
    shopfront(fr, 0.35, L - 0.35, 3.35, [("C", 0.24), ("W", 1.5), ("DD", 1.9), ("W", 1.5), ("C", 0.24)], "bb-kings", "shop", copper, glass=(0.5, 2.55), column="spiral", accent=(206, 150, 80), deep=0.9)
    sw.store_letters(fr)
    bl.place("company_store", "B.B. King's Company Store, 147 Beale", "One-storey shop of the club next door, its name painted across the brick.", top=5.8)


def memphis_music(bl):
    """Three narrow storeys whose tall front hides a lower house."""
    S = SITE["memphis_music"]
    wall, tall, y = S["wall"], S["top"] + 0.2, S["pavement"]
    grey = (128, 128, 124)
    mass(bl, "memphis_music", S["roof"], S["roof"] + 0.3, grey, coping=(150, 148, 140))
    fr = Front.of(bl, "memphis_music")
    b, f, L = bl.m, bl.f, fr.length
    q = [fr.plan(0, -2.1), fr.plan(L, -2.1), fr.plan(L, 0), fr.plan(0, 0)]
    for i, (p0, p1) in enumerate(((q[2], q[1]), (q[1], q[0]), (q[0], q[3]))):
        b.wall((p0[0], -p0[1]), (p1[0], -p1[1]), y + S["roof"] - 0.4, y + tall, color=wall if i != 1 else grey, mat=BRICK)
    b.flat([arch.up(p, y + tall) for p in (fr.plan(0, 0), fr.plan(0, -2.1), fr.plan(L, -2.1), fr.plan(L, 0))][::-1], [(0, 1, 2, 3)], color=(150, 148, 140), mat=STONE)
    xs = (1.5, L / 2, L - 1.5)
    kw = {"frame": (108, 104, 98), "sill": 0.1, "hood": "seg", "rise": 0.2, "trim": (170, 166, 156), "mat": PAINT}
    fr.shops(tall, [*row(fr, xs, 5.6, 1.05, 2.35, **kw), *row(fr, xs, 9.25, 1.05, 2.0, **kw)], [(0.3, L - 0.3)], 4.55, wall)
    for h, k, o in ((5.0, 0.18, 0.08), (8.75, 0.14, 0.06), (tall - 0.55, 0.2, 0.1), (tall - 0.2, 0.2, 0.2)):
        fr.band(h, k, o, color=wall, mat=PAINT)
    fr.dentils(tall - 0.35, 0.16, 0.12, 0.16, 0.4, color=wall, mat=PAINT)
    green = (48, 60, 58)
    shopfront(fr, 0.3, L - 0.3, 3.95, [("C", 0.24), ("W", 1.7), ("W", 1.7), ("DD", 1.8), ("W", 1.7), ("C", 0.24)], "memphis-music", "shop", green, glass=(0.5, 2.55), fascia=(3.95, 0.6, 0.14, green))
    fr.text(f, L / 2, 4.12, "Records  •  Souvenirs  •  Musical Gifts", 0.24, "roboto-slab", out=0.145, depth=0.008, weight=700, color=(214, 210, 196), mat=PAINT)
    # One letter of glass tube in each pane above the windows
    word = "MEMPHIS MUSIC"
    colors = ("sky", "red", "green", "gold", "violet", "sky", "orange", "red", "pink", "green", "gold", "red", "sky")
    items = [("outline", ch, 0.62 * (k - 6), 0.0, 0.4, "alfa-slab-one", colors[k]) for k, ch in enumerate(word) if ch != " "]
    se.window_neon(fr, "music_panes", "memphis-music", L / 2, 2.98, items, -0.14, "dusk")
    side = Front(bl, q[2] + bl.origin, q[1] + bl.origin, y)
    side.box(b, 0.15, side.length - 0.1, S["roof"] + 0.4, tall - 0.3, 0, 0.08, color=(120, 122, 120), mat=PAINT)
    flagstaff(fr, 2.7, 8.2)
    flagstaff(fr, L - 2.7, 8.2)
    sw.memphis_music(fr)
    bl.place("memphis_music", "Memphis Music, 149 Beale", "Record and souvenir shop in a three-storey brick house, painted white and worn off again.", top=tall)


def walking_pants(bl):
    """Three plain shops under one low parapet, and a stall in the passage beside them."""
    S = SITE["walking_pants"]
    wall = S["wall"]
    mass(bl, "walking_pants", 5.0, 5.35, wall, coping=(150, 144, 134))
    rooftop(bl, "walking_pants", 5.0, 53, 1.0)
    fr = Front.of(bl, "walking_pants")
    b, f, L = bl.m, bl.f, fr.length
    third = L / 3
    fr.shops(5.35, [], [(third * k + 0.3, third * (k + 1) - 0.3) for k in range(3)], 3.3, wall)
    colors = ((52, 86, 84), (40, 44, 48), (122, 44, 40))
    plans = ([("W", 1.5), ("D", 1.4), ("W", 1.5)], [("W", 1.3), ("W", 1.3), ("F", 1.0)], [("F", 1.0), ("W", 1.4), ("W", 1.4)])
    for k in range(3):
        s0, s1 = third * k + 0.3, third * (k + 1) - 0.3
        shopfront(fr, s0, s1, 3.3, plans[k], "walking-pants", "shop", colors[k], glass=(0.6, 2.6), fascia=(3.3, 0.5, 0.1, colors[k]))
        fr.box(b, third * k - 0.02, third * k + 0.3, -1.0, 5.35, 0, 0.08, color=wall, mat=BRICK)
        fr.box(f, s0 + 0.4, s1 - 0.4, 4.25, 4.7, 0, 0.04, color=tuple(int(c * 0.85) for c in wall), mat=BRICK)
    fr.box(b, L - 0.3, L, -1.0, 5.35, 0, 0.08, color=wall, mat=BRICK)
    fr.text(f, third * 1.5, 3.42, "WALKING PANTS", 0.26, "josefin-sans", weight=700, out=0.105, depth=0.008, color=(226, 222, 208), mat=PAINT)
    for k, w in ((0, "155"), (2, "151")):
        fr.text(f, third * (k + 0.5), 3.42, w, 0.26, "josefin-sans", weight=700, out=0.105, depth=0.008, color=(214, 196, 140), mat=PAINT)
    fr.dentils(4.85, 0.16, 0.08, 0.14, 0.34, color=wall, mat=BRICK)
    fr.band(5.01, 0.14, 0.12, color=wall, mat=BRICK)
    awning(fr, 0.15, third - 0.15, 3.35, out=1.2, drop=0.6, colors=((56, 104, 110), (222, 216, 200)), stripe=0.3)
    # Stall and gate between this house and the next
    y = (SITE["lawler"]["pavement"] + S["pavement"]) / 2
    gap = Front(bl, SITE["lawler"]["ring"][1], S["ring"][0], y)
    g0 = gap.length - 3.2
    shed = [gap.plan(g0, -1.2), gap.plan(gap.length, -1.2), gap.plan(gap.length, -4.4), gap.plan(g0, -4.4)]
    arch.walls(b, arch.ccw(np.array(shed)), y - 1.0, y + 3.5, color=(96, 92, 84), mat=WOOD)
    arch.slab(b, arch.grow(arch.ccw(np.array(shed)), 0.3), y + 3.5, y + 3.64, bottom=True, color=(110, 112, 112), mat=CORRUGATED)
    front = gap.part(g0, gap.length, -1.2)
    front.box(b, 0.25, 2.9, 1.0, 2.5, 0.0, 0.03, color=(36, 38, 40), mat=PAINT)
    Rooms.add(front, 0.3, 2.85, 1.05, 2.45, 0.036, "walking-pants", "kitchen", open_=1.0)
    front.box(b, 0.15, 3.0, 0.92, 1.0, 0, 0.35, color=(92, 62, 40), mat=WOOD)
    arch.railing(f, [(*gap.plan(0, -1.4), y), (*gap.plan(g0, -1.4), y)], h=2.1, post=1.3, color=BLACK, step=0.13)
    bl.place("walking_pants", "Walking Pants, 153 Beale", "Low row of shops; the oddities store took its name from a piece of clothing with a mind of its own.", top=5.4)


def lawler(bl):
    S = SITE["lawler"]
    wall, black, blue = S["wall"], (24, 24, 26), (44, 88, 172)
    mass(bl, "lawler", S["roof"], S["top"], wall, coping=(140, 116, 92))
    rooftop(bl, "lawler", S["roof"], 57)
    fr = Front.of(bl, "lawler")
    b, f, L = bl.m, bl.f, fr.length
    spans = [(0.4, L / 2 - 0.25), (L / 2 + 0.25, L - 0.4)]
    fr.shops(S["top"], [], spans, 3.15, wall)
    shopfront(fr, *spans[0], 3.15, [("O", 2.0), ("FF", 1.6), ("O", 2.0)], "king-lawlers", "bar", black, glass=(1.0, 2.5), transom=False, door_color=(40, 40, 44))
    shopfront(fr, *spans[1], 3.15, [("W", 1.7), ("D", 1.5), ("W", 1.7)], "king-lawlers", "diner", black, glass=(0.8, 2.6), transom=False, door_color=(40, 40, 44))
    fr.box(b, 0.15, L - 0.15, 3.2, 3.95, 0, 0.1, color=black, mat=PAINT)
    for x, w, wide in ((L * 0.26, "HALL OF FAME BAR & GRILLE", 5.4), (L * 0.74, "LIVE MUSIC  •  BAR-B-Q PORK", 5.6)):
        t, n = text_shape(w, "alfa-slab-one", 0.34)
        k = min(1.0, wide / n)
        for g in t:
            fr.sheet(f, affinity.translate(affinity.scale(g, k, 1.0, origin=(0, 0)), x, 3.41), 0.112, color=(226, 222, 208), mat=PAINT)
    for s0, s1 in ((0.2, L / 2 - 0.1), (L / 2 + 0.1, L - 0.2)):
        awning(fr, s0, s1, 3.18, out=1.25, drop=0.65, colors=(blue, (52, 100, 186)), stripe=0.4, valance=0.32)
        for k in range(3):  # small crowns on the valance
            c = s0 + (s1 - s0) * (k + 0.5) / 3
            crown = shapely.Polygon([(c - 0.2, 2.3), (c + 0.2, 2.3), (c + 0.26, 2.56), (c + 0.1, 2.44), (c, 2.62), (c - 0.1, 2.44), (c - 0.26, 2.56)])
            fr.sheet(f, crown, 1.262, color=(222, 186, 66), mat=PAINT)
    fr.box(b, 0, L, S["top"] - 0.62, S["top"] - 0.5, 0, 0.06, color=wall, mat=BRICK)
    fr.dentils(S["top"] - 0.5, 0.2, 0.1, 0.18, 0.42, color=wall, mat=BRICK)
    fr.box(b, 0, L, S["top"] - 0.3, S["top"] - 0.1, 0, 0.14, color=wall, mat=BRICK)
    for s in (0.13, L / 2, L - 0.13):
        fr.box(b, s - 0.2, s + 0.2, -1.0, 3.2, 0, 0.05, color=wall, mat=BRICK)
    fr.box(f, L / 2 - 0.17, L / 2 + 0.17, 1.5, 1.95, 0.05, 0.08, color=(70, 60, 44), mat=METAL)
    speaker(fr, 3.4, 4.25)
    sw.lawler(fr)
    se.window_neon(fr, "lawler_open", "king-lawlers", L * 0.62, 1.5, [("outline", "BAR", 0, 0.1, 0.3, "archivo-black", "red"), ("box", -0.45, 0.0, 0.45, 0.5, "blue")], -0.22)
    bl.place("lawler", "King Jerry Lawler's Hall of Fame Bar and Grille", "Bar of the Memphis wrestler Jerry Lawler at 159 Beale, under a sign with his crown and signature.", top=S["top"])


def schwab_front(fr, xs, w, y0, h, arched_, top, S, board, entry):
    """Ground floor and windows of one of the two halves of the store."""
    b, f, L = fr.m, fr.f, fr.length
    wall, green, stone, navy = S["wall"], S["trim"], (150, 142, 130), (34, 40, 58)
    grey = (178, 172, 160)
    if arched_:
        up = [sash(fr, x, y0, w, h, rise=w / 2 - 0.02, frame=(210, 206, 196), lights=(1, 1), sill=0.0, hood="round", trim=stone, seed=0.11 + 0.29 * (k % 3)) for k, x in enumerate(xs)]
    else:
        up = [sash(fr, x, y0, w, h, frame=(206, 202, 192), sill=0.0, trim=stone, seed=0.11 + 0.29 * (k % 3)) for k, x in enumerate(xs)]
        for x in xs:
            for m in (-1, 1):
                fr.box(b, x + m * (w / 2 + 0.11) - 0.11, x + m * (w / 2 + 0.11) + 0.11, y0, y0 + h + 0.2, 0, 0.05, color=grey, mat=STONE)
            fr.box(f, x - w / 2 - 0.22, x + w / 2 + 0.22, y0 + h, y0 + h + 0.2, 0, 0.07, color=grey, mat=STONE)
    fr.shops(top, up, [(0.3, L - 0.3)], 4.25, wall)
    fr.band(5.55, 0.14, 0.1, color=(150, 126, 108), mat=STONE)
    fr.box(b, 0.0, L, 4.22, 5.55, -0.06, 0.05, color=green, mat=BRICK)
    s0, s1 = board
    fr.box(b, s0, s1, 4.38, 5.4, 0.05, 0.1, color=navy, mat=BRICK)
    fr.sheet(f, rect(s0, 4.38, s1, 5.4).difference(rect(s0 + 0.07, 4.45, s1 - 0.07, 5.33)), 0.106, color=(226, 224, 216), mat=PAINT)
    t, n = text_shape("A. SCHWAB", "archivo-black", 0.6)
    k = (s1 - s0 - 0.6) / n
    for g in t:
        fr.sheet(f, affinity.translate(affinity.scale(g, k, 1.0, origin=(0, 0)), (s0 + s1) / 2, 4.6), 0.108, color=(232, 230, 222), mat=PAINT)
    # Clerestory with short stone columns, set back in the shade
    n = 5
    a, c = 0.45, L - 0.45
    part = pane(b, (c - a) / (n * 2), 1.02, green, bar=0.05, level=0.0, blinds=0.0)
    p, q = fr.plan(a, -0.3), fr.plan(c, -0.3)
    b.wall((p[0], -p[1]), (q[0], -q[1]), fr.y + 3.16, fr.y + 4.18, part=part, cols=n * 2, rows=1, color=green, mat=PAINT)
    Rooms.add(fr, a, c, 3.18, 4.16, -0.286, "a-schwab", "shop")
    for i in range(1, n):
        x = a + (c - a) * i / n
        fr.f.lathe([(0.17, 0), (0.17, 0.08), (0.12, 0.12), (0.12, 0.8), (0.19, 0.92), (0.19, 1.05)], center=fr.at(x, 3.13, -0.12), sides=10, color=stone, mat=STONE)
    for e in (0.0, L - 0.32):
        fr.box(b, e, e + 0.32, -1.0, 4.25, -0.3, 0.06, color=green, mat=PAINT)
    # Glass cases that stand out from the wall, with the entrance between them
    out, white = 0.95, (222, 222, 218)
    fr.box(b, 0.3, L - 0.3, 3.0, 3.13, -0.3, out + 0.12, color=green, mat=PAINT, skip=())
    e0, e1 = entry
    for x0, x1 in ((0.35, e0), (e1, L - 0.35)):
        if x1 - x0 < 0.6:
            continue
        m = max(1, int(round((x1 - x0) / 1.55)))
        w0 = (x1 - x0) / m
        fr.box(b, x0, x1, -0.5, 0.55, 0.0, out, color=(150, 140, 126), mat=CONCRETE, skip=())
        glass = pane(b, w0, 2.4, white, bar=0.03, level=0.0, blinds=0.0)
        g = fr.part(x0, x1, out)
        p, q = g.plan(0), g.plan(g.length)
        b.wall((p[0], -p[1]), (q[0], -q[1]), fr.y + 0.58, fr.y + 2.98, part=glass, cols=m, rows=1, color=white, mat=PAINT)
        Rooms.add(g, 0, g.length, 0.6, 2.96, 0.014, "a-schwab", "shop")
        for i in range(m + 1):
            g.box(f, w0 * i - 0.025, w0 * i + 0.025, 0.55, 3.0, -0.02, 0.05, color=white, mat=PAINT)
        g.box(f, 0, g.length, 0.53, 0.6, -0.02, 0.06, color=white, mat=PAINT)
        for x, turn in ((x0, 1), (x1, -1)):
            u, v = fr.plan(x, 0.0), fr.plan(x, out)
            if turn < 0:
                u, v = v, u
            part2 = pane(b, out, 2.4, white, bar=0.03, level=0.0, blinds=0.0)
            b.wall((u[0], -u[1]), (v[0], -v[1]), fr.y + 0.58, fr.y + 2.98, part=part2, cols=1, rows=1, color=white, mat=PAINT)
            Rooms.add(Front(fr.block, u + fr.block.origin, v + fr.block.origin, fr.y), 0.03, out - 0.03, 0.62, 2.94, 0.014, "a-schwab", "shop")
    shopfront(fr, e0, e1, 3.0, [("DD", 1.0)], "a-schwab", "shop", green, transom=False, deep=1.2)
    return stone


def schwab(bl):
    """A. Schwab's two halves: round heads on the east, square ones between grey stone on the west."""
    W, E = SITE["schwab_west"], SITE["schwab_east"]
    b = bl.m
    mass(bl, "schwab_west", W["roof"], W["top"], W["wall"], back=(168, 108, 80), coping=(150, 126, 108))
    mass(bl, "schwab_east", E["roof"], E["top"], E["wall"], back=(168, 108, 80), coping=(150, 126, 108))
    rooftop(bl, "schwab_west", W["roof"], 61, 1.0)
    rooftop(bl, "schwab_east", E["roof"], 62, 1.0)
    fr = Front.of(bl, "schwab_east")
    L = fr.length
    top = E["top"]
    schwab_front(fr, 1.35 + (L - 2.7) / 4 * np.arange(5), 1.05, 5.69, 2.75, True, top, E, (1.5, L - 0.9), (1.0, 2.7))
    for x in 1.35 + (L - 2.7) / 4 * np.arange(5):
        fr.sheet(bl.f, arched(x, 0.55, 8.95, 9.4, 0.24), 0.012, color=(40, 30, 28))
    for k in range(3):  # stepped cornice
        fr.box(b, 0, L, 9.75 + 0.3 * k, 9.95 + 0.3 * k, 0, 0.08 + 0.09 * k, color=E["wall"], mat=BRICK)
        fr.dentils(9.95 + 0.3 * k, 0.1, 0.14 + 0.09 * k, 0.14, 0.32, color=E["wall"], mat=BRICK)
    fr.box(b, 0, L, top - 0.5, top - 0.1, 0, 0.3, color=E["wall"], mat=BRICK)
    fr = Front.of(bl, "schwab_west", y=E["pavement"] + 0.1)
    L = fr.length
    top = W["top"]
    schwab_front(fr, 1.7 + (L - 3.4) / 3 * np.arange(4), 1.1, 5.69, 3.1, False, top, W, (1.3, L - 1.2), (3.9, 5.7))
    for x in (0.0, L - 0.5):
        fr.box(b, x, x + 0.5, 5.69, 9.6, 0, 0.1, color=W["wall"], mat=BRICK)
    fr.moulding(b, [(0, 0), (0.16, 0.06), (0.2, 0.3), (0.5, 0.5), (0.5, 0.7), (0, 0.8)], 9.75, color=(150, 142, 130), mat=STONE)
    fr.dentils(9.85, 0.24, 0.26, 0.16, 0.42, color=(150, 142, 130), mat=STONE)
    sw.schwab(fr)
    se.window_neon(fr, "schwab_soda", "a-schwab", 8.4, 1.5, [("script", "Soda Fountain", 0, 0.1, 0.2, "yellowtail", "red")], 0.93, "open")
    note = "Dry-goods store of the Schwab family since 1876, on this side of Beale since 1912: the oldest business on the street."
    bl.place("schwab_west", "A. Schwab, 163 Beale", note, top=W["top"])
    bl.place("schwab_east", "A. Schwab, 165 Beale", note, top=E["top"])


def pig(bl):
    S = SITE["pig"]
    wall, red = S["wall"], S["trim"]
    roof, top = 6.85, 9.2
    mass(bl, "pig", roof, 7.15, wall, coping=(120, 84, 68))
    rooftop(bl, "pig", roof, 67, 1.6)
    fr = Front.of(bl, "pig")
    b, f, L = bl.m, bl.f, fr.length
    xs = (1.75, L / 2, L - 1.75)
    kw = {"frame": red, "sill": 0.1, "trim": (120, 84, 68), "mat": BRICK, "level": 0.05}
    fr.shops(top, row(fr, xs, 4.75, 1.25, 2.3, rise=0.3, hood="seg", **kw), [(0.35, L - 0.35)], 3.45, wall, depth=0.26)
    back = Front(bl, fr.c - fr.o * 0.42 + bl.origin, fr.a - fr.o * 0.42 + bl.origin, fr.y)
    back.wall(roof, top, color=(136, 92, 74), mat=BRICK)
    fr.box(b, 0, L, top, top + 0.08, -0.42, 0.26, color=(120, 84, 68), mat=STONE, skip=())
    for s in (0.0, L / 3 - 0.2, 2 * L / 3 - 0.2, L - 0.4):  # flat piers that carry a table of little arches
        fr.box(b, s, s + 0.4, 4.2, 8.2, 0, 0.12, color=wall, mat=BRICK)
    n = 15
    teeth = [arched(L * (k + 0.5) / n, L / n * 0.66, 7.4, 8.02, L / n * 0.33, 6) for k in range(n)]
    fr.sheet(b, rect(0, 7.55, L, 8.25).difference(shapely.union_all(teeth)), 0.13, thick=0.13, color=wall, mat=BRICK)
    for k in range(3):
        fr.box(b, 0, L, 8.25 + 0.27 * k, 8.45 + 0.27 * k, 0, 0.14 + 0.07 * k, color=wall, mat=BRICK)
        fr.dentils(8.45 + 0.27 * k, 0.07, 0.17 + 0.07 * k, 0.12, 0.26, color=wall, mat=BRICK)
    shopfront(fr, 0.35, L - 0.35, 3.45, [("C", 0.22), ("W", 1.9), ("DD", 1.9), ("W", 1.9), ("C", 0.22), ("O", 2.2), ("F", 1.0), ("C", 0.22)], "the-pig", "diner", red, glass=(0.7, 2.6), col_color=(150, 34, 38), accent=(226, 190, 80), fascia=(3.45, 0.5, 0.12, red))
    fr.text(f, L / 2, 3.58, "BAR-B-Q     RIBS     PULLED PORK", 0.24, "alfa-slab-one", out=0.125, depth=0.008, color=(236, 214, 130), mat=PAINT)
    awning(fr, 0.2, L - 0.2, 3.42, out=1.35, drop=0.62, colors=((178, 32, 38), (166, 28, 34)), stripe=0.36, valance=0.3)
    t, n = text_shape("WORLD FAMOUS BAR-B-Q", "oswald", 0.17, 700)
    for g in t:
        fr.sheet(f, affinity.translate(g, L / 2, 2.53), 1.362, color=(240, 206, 70), mat=PAINT)
    for k, s in enumerate((1.5, 5.2, 8.6)):
        table(f, fr, s, 2.0, (150, 40, 40))
    sw.pig(fr)
    se.window_neon(fr, "pig_ribs", "the-pig", 1.9, 1.45, [("outline", "BBQ", 0, 0.4, 0.3, "archivo-black", "red"), ("outline", "RIBS", 0, 0.0, 0.3, "archivo-black", "red"), ("box", -0.5, -0.1, 0.5, 0.8, "sky")], -0.21)
    se.window_neon(fr, "pig_beer", "the-pig", xs[2], 5.2, [("script", "Cold", 0, 0.42, 0.3, "yellowtail", "ruby"), ("script", "Beer", 0, 0.0, 0.3, "yellowtail", "white")], -0.2)
    bl.place("pig", "The Pig on Beale, 167 Beale", "Barbecue under a corbel table of little brick arches; its neon pig promises pork with an attitude.", top=top)


def silky_entry(bl):
    """A white glazed-brick front that also stands on props, with the way into the patio below it."""
    a, c = np.array([698.7, -600.95]), np.array([691.0, -598.45])
    y = 18.25
    bl.ground(y)
    fr = Front(bl, a, c, y)
    b, f, L = bl.m, bl.f, fr.length
    white, top = (214, 212, 204), 9.6
    shape = rect(0, -1.5, L, top)
    hole = rect(1.5, 5.0, L - 1.5, 8.0)
    way = rect(0.7, -2, L - 0.7, 3.3)
    fr.sheet(b, shape.difference(shapely.union_all([hole, way])), 0.0, both=True, thick=0.45, color=white, edge=(120, 90, 76), mat=PAINT)
    LIT.append((fr, [hole, way], white, False, 0.0, top))
    fr.box(b, 0, L, top, top + 0.2, -0.5, 0.12, color=(150, 146, 138), mat=STONE, skip=())
    for h in (3.75, 4.6, 8.5):
        fr.band(h, 0.12, 0.05, b=f, color=(96, 120, 104), mat=PAINT)
    black = (30, 34, 34)
    shopfront(fr, 0.7, L - 0.7, 3.3, [("P", 0.8), ("W", 1.3), ("DD", 2.0), ("W", 1.3), ("P", 0.8)], "silky-osullivans", "bar", black, glass=(0.9, 2.6), transom=False, door_color=(40, 74, 54))
    awning(fr, L / 2 - 1.5, L / 2 + 1.5, 3.35, out=1.3, drop=0.6, colors=((226, 186, 60),), stripe=0.4, valance=0.28)
    star = [(L / 2 + (0.5 if k % 2 == 0 else 0.2) * np.sin(np.pi * k / 5), 4.2 + (0.5 if k % 2 == 0 else 0.2) * np.cos(np.pi * k / 5)) for k in range(10)]
    fr.sheet(f, shapely.Polygon(star), 0.05, thick=0.05, color=(90, 124, 100), mat=PAINT)
    props(bl, fr, (0.9, L / 2, L - 0.9), 9.55, (4.2, 8.9), 1.05, 3.6, 5.6, (70, 104, 88))
    sw.silky_board(fr)
    for s in (0.9, L - 0.9):
        lantern(fr, s, 2.6)


def lantern(fr, s, y, out=0.0, kcd=0.12):
    """Wall lantern with a warm bulb."""
    c = fr.at(s, y, out + 0.16)
    fr.beam(fr.f, (s, y + 0.34, out), (s, y + 0.34, out + 0.16), 0.03, 0.03, color=BLACK, mat=PAINT)
    fr.f.lathe([(0.03, -0.04), (0.07, 0.0), (0.1, 0.24), (0.0, 0.34)], center=c, sides=6, color=BLACK, mat=PAINT)
    fr.f.lathe([(0.05, 0.03), (0.075, 0.12), (0.05, 0.2)], center=c, sides=6, color=(255, 206, 140), mat=LAMP, light=kcd * 60, prog=WITH_LAMPS)


def props(bl, fr, xs, high, levels, gap, foot, knee, color, cross=()):
    """Steel frame that holds a free-standing front: posts, rails tied back to the wall, raking legs on concrete blocks."""
    b, f = bl.m, bl.f
    kw = {"color": color, "mat": PAINT}
    tall = high if isinstance(high, (list, tuple)) else [high] * len(xs)
    I = lambda p, q, w=0.26, t=b: fr.beam(t, p, q, w, w, **kw)
    for s, h in zip(xs, tall):
        # Posts read as H sections: two flanges and a web
        for o in (-0.12, 0.12):
            fr.box(b, s - 0.13, s + 0.13, -1.0, h, gap + o - 0.015, gap + o + 0.015, skip=(), **kw)
        fr.box(b, s - 0.012, s + 0.012, -1.0, h, gap - 0.12, gap + 0.12, skip=(), **kw)
        for y in levels:
            I((s, y, -0.05), (s, y, gap), 0.2)
        I((s, knee, gap + 0.05), (s, 0.93, gap + foot), 0.24)
        fr.box(f, s - 0.3, s + 0.3, 0.86, 0.94, gap + foot - 0.35, gap + foot + 0.3, skip=(), **kw)
    for y in levels:
        I((xs[0] - 0.4, y, gap), (xs[-1] + 0.4, y, gap), 0.2)
    for i, y0, y1 in cross:
        I((xs[i], y0, gap), (xs[i + 1], y1, gap), 0.1)
        I((xs[i], y1, gap), (xs[i + 1], y0, gap), 0.1)
    n = max(1, int((xs[-1] - xs[0] + 2) / 2.6))
    step = (xs[-1] - xs[0] + 1.6) / n
    for k in range(n):
        s0 = xs[0] - 0.8 + step * k
        fr.box(b, s0 + 0.03, s0 + step - 0.03, -0.6, 0.9 + 0.03 * (k % 2), gap + foot - 0.45, gap + foot + 0.45, color=(182, 172, 152), mat=CONCRETE, skip=())


def gallina(bl):
    """The front of the Gallina Building, 1891: the house behind it burned in 1980, steel has held it upright since."""
    a, c = np.array([720.2, -608.1]), np.array([701.5, -601.95])
    y = 17.95
    bl.ground(y)
    fr = Front(bl, a, c, y)
    b, f, L = bl.m, bl.f, fr.length
    wall, stone, red, green = (150, 80, 62), (190, 184, 170), (158, 66, 50), (62, 92, 78)
    T = 0.95
    m = L / 2
    shoulder, crown = 15.2, 17.05
    gable = shapely.Polygon([(m - 3.7, shoulder - 0.1), (m - 3.7, 15.75), (m - 3.2, 15.95), (m - 2.6, 16.45), (m - 1.4, 16.9), (m, crown), (m + 1.4, 16.9), (m + 2.6, 16.45), (m + 3.2, 15.95), (m + 3.7, 15.75), (m + 3.7, shoulder - 0.1)])
    shape = shapely.union_all([rect(0, -1.5, L, shoulder), gable])
    bays = [L * 0.187, m, L * 0.813]
    holes, tops = [], []
    for k, x in enumerate(bays):
        big = arched(x, 4.15, 9.7, 12.55, 2.075, 14)
        tops.append((x, big))
        holes.append(big)
        for d in ((-1.42, 0.0, 1.42) if k != 1 else (-1.45, 0.0, 1.45)):
            holes.append(rect(x + d - 0.55, 6.15, x + d + 0.55, 8.35))
        holes.append(rect(x - 2.45, -2, x + 2.45, 4.6))
        if k != 1:
            for d in (-1.05, 1.05):
                holes.append(arched(x + d, 0.75, 13.0, 13.5, 0.2, 4))
    twin = [arched(m + d, 0.62, 12.95, 14.35, 0.31, 6) for d in (-0.42, 0.42)]
    holes += twin
    cut = shape.difference(shapely.union_all(holes))
    fr.sheet(b, cut, 0.0, both=True, thick=T, color=wall, edge=(140, 78, 62), mat=BRICK)
    LIT.append((fr, holes, wall, True, 0.0, shoulder))
    # Corner piers stand forward; the east one shows the torn brick of the lost side wall
    for x in (0.0, L - 1.15):
        fr.box(b, x, x + 1.15, -1.0, shoulder, 0, 0.12, color=wall, mat=BRICK)
        fr.box(b, x - 0.05, x + 1.2, 13.75, 14.4, 0, 0.2, color=red, mat=STONE)
        for k in range(4):  # leaves of the capital
            fr.sheet(f, disc_(x + 0.15 + 0.29 * k, 14.05, 0.13, 0.26), 0.24, thick=0.04, color=(170, 76, 58), mat=STONE)
        fr.box(b, x - 0.08, x + 1.23, 14.4, 14.6, -0.02, 0.28, color=stone, mat=STONE)
    rng = np.random.default_rng(5)
    for k in range(38):  # torn brick where the side wall was
        h, d = 0.4 * k, 0.55 + 0.5 * rng.random() + (0.5 if k < 25 else 0.0)
        fr.box(b if k % 2 else f, 0.0, 0.42, h - (1.0 if k == 0 else 0), h + 0.4, -T - d, -T, color=(156, 104, 86), mat=BRICK, skip=())
    bands = [(5.35, 0.28, 0.07), (8.55, 0.32, 0.08), (9.35, 0.3, 0.1), (11.0, 0.22, 0.05), (12.72, 0.16, 0.05), (13.62, 0.14, 0.06), (14.45, 0.2, 0.2), (shoulder - 0.12, 0.22, 0.24)]
    solid = shapely.union_all([h.buffer(0.02) for h in holes])
    for y0, h, o in bands:
        g = rect(0, y0, L, y0 + h).difference(solid)
        fr.sheet(b, g, o, thick=o, color=stone, mat=STONE)
    # Terracotta frieze between the stone lines, the raised name in the gable
    fr.box(b, 1.2, L - 1.2, 13.85, 14.4, 0, 0.06, color=red, mat=STONE)
    for k in range(48):
        x = 1.4 + (L - 2.8) * k / 47
        fr.sheet(f, disc_(x, 14.12, 0.11, 0.2), 0.1, thick=0.04, color=(172, 78, 58), mat=STONE)
    fr.sheet(b, shapely.Polygon([(m - 3.1, 15.42), (m + 3.1, 15.42), (m + 3.1, 15.85), (m, 16.55), (m - 3.1, 15.85)]), 0.06, thick=0.06, color=red, mat=STONE)
    fr.text(f, m, 15.55, "GALLINA BUILDING", 0.42, "cinzel", out=0.06, depth=0.04, weight=700, color=(176, 88, 66), mat=STONE)
    for x in (m - 3.7, m + 3.7):
        fr.box(b, x - 0.28, x + 0.28, shoulder, 16.0, -T, 0.16, color=wall, mat=BRICK, skip=())
        fr.f.lathe([(0.3, 0), (0.34, 0.1), (0.18, 0.18), (0.26, 0.5), (0.3, 0.62), (0.0, 0.66)], center=fr.at(x, 16.0, -T / 2), sides=10, color=stone, mat=STONE)
    for x in (0.58,):  # the urn that is left
        b.lathe([(0.44, 0), (0.44, 0.12), (0.34, 0.2), (0.42, 0.62), (0.5, 0.7), (0.5, 0.8), (0.0, 0.8)], center=fr.at(x, shoulder + 0.1, -T / 2), sides=14, color=(170, 66, 48), mat=STONE)
    hood = shapely.Polygon([*[(m + 1.0 * np.cos(t), 14.0 + 0.55 * np.sin(t)) for t in np.linspace(0, np.pi, 12)], *[(m + 0.86 * np.cos(t), 14.0 + 0.42 * np.sin(t)) for t in np.linspace(np.pi, 0, 12)]])
    fr.sheet(f, hood, 0.1, thick=0.1, color=stone, mat=STONE)
    # Window frames without glass
    kw = {"color": green, "mat": PAINT}
    for x, big in tops:
        ring = shapely.Polygon([*[(x + 2.55 * np.cos(t), 10.6 + 2.5 * np.sin(t)) for t in np.linspace(0, np.pi, 18)], *[(x + 2.2 * np.cos(t), 10.6 + 2.12 * np.sin(t)) for t in np.linspace(np.pi, 0, 18)]])
        fr.sheet(b, ring.intersection(rect(0, 10.6, L, 14)).difference(big), 0.08, thick=0.08, color=(168, 94, 76), mat=BRICK)
        fr.sheet(b, big.difference(big.buffer(-0.12)), -0.4, both=True, thick=0.08, **kw)
        for d in (-0.72, 0.72):
            fr.box(b, x + d - 0.09, x + d + 0.09, 9.7, 12.3, -0.5, -0.38, skip=(), **kw)
            fr.f.lathe([(0.1, 0), (0.17, 0.12), (0.17, 0.2)], center=fr.at(x + d, 11.35, -0.36), sides=8, **kw)
        fr.box(b, x - 2.0, x + 2.0, 10.5, 10.62, -0.5, -0.38, skip=(), **kw)
    for h in holes:
        x0, y0, x1, _ = h.bounds
        if 6 < y0 < 7:
            fr.sheet(b, h.difference(h.buffer(-0.09, join_style="mitre")), -0.42, both=True, thick=0.06, **kw)
            fr.box(f, x0, x1, 7.2, 7.28, -0.48, -0.42, skip=(), **kw)
    # Metal cornice and three shops in yellow and maroon
    fr.box(b, 1.1, L - 1.1, 4.55, 5.0, 0, 0.14, **kw)
    fr.moulding(b, [(0.14, 0), (0.3, 0.1), (0.36, 0.26), (0, 0.32)], 5.0, 1.0, L - 1.0, **kw)
    yellow, maroon = (204, 176, 62), (112, 38, 40)
    for k, x in enumerate(bays):
        plan = [("W", 1.7), ("FF", 1.4), ("W", 1.7)] if k != 1 else [("FF", 1.2), ("W", 1.5), ("W", 1.5)]
        shopfront(fr, x - 2.45, x + 2.45, 4.6, plan, "silky-osullivans", "bar", yellow, panel=maroon, glass=(0.75, 2.75), frame=yellow, door_color=(38, 76, 52), door_h=2.5)
        fr.box(b, x - 2.45, x + 2.45, 2.92, 3.08, -0.18, 0.1, color=green, mat=PAINT)
        s = x if k != 1 else x - 1.75
        for d in (-0.35, 0.35):  # gold shamrocks on the doors
            for t in (90, 210, 330):
                fr.sheet(f, disc_(s + d + 0.07 * np.cos(np.radians(t)), 1.62 + 0.07 * np.sin(np.radians(t)), 0.062), -0.165, color=(214, 178, 70), mat=PAINT)
        lantern(fr, x + 2.45, 3.3, 0.0)
    xs = [1.3, 4.85, 8.2, 11.4, 14.75, L - 1.3]
    props(bl, fr, xs, [16.0, 16.9, 17.6, 17.6, 16.9, 16.0], (6.0, 9.55, 14.7), 1.15, 3.35, 9.5, (124, 146, 136), cross=[(1, 9.7, 14.5), (1, 6.1, 9.4), (3, 9.7, 14.5), (3, 6.1, 9.4)])
    ring = [fr.plan(0, 0) + bl.origin, fr.plan(L, 0) + bl.origin, fr.plan(L, -T) + bl.origin, fr.plan(0, -T) + bl.origin]
    bl.place("gallina", "Gallina Building front, 177 to 181 Beale", "Built in 1891 as saloon, hotel and theatre of Squire Charles Gallina. The house burned in 1980; steel has held its front upright ever since.", ring=[[float(v) for v in p] for p in arch.ccw(np.array(ring))], top=crown, base=y)
    bl.plans.append([[float(v) for v in p] for p in arch.ccw(np.array(ring))])


def disc_(x, y, r, ry=None):
    a = np.linspace(0, 2 * np.pi, 9)[:-1]
    return shapely.Polygon([(x + r * np.cos(t), y + (ry or r) * np.sin(t)) for t in a])


def patio(bl):
    """The yard behind the Gallina front: bar, fountain, tables, bulbs in the trees."""
    y = 17.95
    bl.ground(y)
    b, f = bl.m, bl.f
    fr = Front(bl, [720.2, -608.1], [701.5, -601.95], y)
    cream, beam = (206, 202, 190), (60, 52, 46)
    # Half-timbered wall at the back with the bar under a lean-to roof
    back = Front(bl, fr.plan(1.0, -26.0) + bl.origin, fr.plan(17.5, -26.0) + bl.origin, y)
    W = back.length
    back.box(b, 0, W, -1.0, 5.2, -0.3, 0.0, color=cream, mat=MATTE, skip=())
    for x in np.linspace(0.1, W - 0.1, 8):
        back.box(f, x - 0.08, x + 0.08, 3.1, 5.2, 0, 0.04, color=beam, mat=WOOD)
    for h in (3.1, 5.05):
        back.box(f, 0, W, h, h + 0.16, 0, 0.05, color=beam, mat=WOOD)
    back.box(b, 1.5, W - 1.5, -0.5, 1.1, 1.6, 1.8, color=(78, 50, 34), mat=WOOD, skip=())
    back.box(b, 1.4, W - 1.4, 1.1, 1.18, 1.4, 2.05, color=(110, 74, 46), mat=WOOD, skip=())
    b.flat([back.at(0.8, 3.0, 0.0), back.at(W - 0.8, 3.0, 0.0), back.at(W - 0.8, 2.65, 2.6), back.at(0.8, 2.65, 2.6)][::-1], [(0, 1, 2, 3)], color=(96, 98, 96), mat=CORRUGATED)
    b.flat([back.at(0.8, 3.0, 0.0), back.at(W - 0.8, 3.0, 0.0), back.at(W - 0.8, 2.65, 2.6), back.at(0.8, 2.65, 2.6)], [(0, 1, 2, 3)], color=(70, 60, 50), ao=0.6)
    Rooms.add(back, 1.6, W - 1.6, 1.2, 2.6, 0.03, "silky-osullivans", "bar", open_=1.0)
    for x in np.linspace(1.0, W - 1.0, 6):
        back.box(f, x - 0.06, x + 0.06, 0, 2.7, 2.4, 2.52, color=beam, mat=WOOD)
    g = Sign("silky_globes", "silky-osullivans", "dusk")
    for k in range(9):
        g.tube([back.world(1.6 + (W - 3.2) * k / 8, 2.42, 2.3)], "bulb" if k % 2 else "gold", 0.09)
    g.floor = y
    # Three-tier fountain
    c = fr.plan(9.4, -13.0)
    b.lathe([(1.9, -0.3), (1.9, 0.5), (1.7, 0.52), (1.65, 0.3), (0.35, 0.3), (0.28, 0.9), (0.45, 1.05), (1.1, 1.3), (1.12, 1.4), (0.3, 1.36), (0.2, 1.9), (0.7, 2.12), (0.72, 2.2), (0.2, 2.16), (0.13, 2.6), (0.38, 2.75), (0.0, 2.8), (0.0, 3.1)], center=(c[0], y, -c[1]), sides=16, color=(74, 76, 70), mat=METAL)
    rng = np.random.default_rng(12)
    done = []
    for _ in range(60):
        s, o = rng.uniform(1.5, 17.5), -rng.uniform(3.0, 22.0)
        p = np.array([s, o])
        if np.hypot(s - 9.4, o + 13.0) < 3.0 or any(np.hypot(*(p - d)) < 2.1 for d in done):
            continue
        done.append(p)
        table(f, fr, s, o, (40, 40, 42))
        if len(done) >= 16:
            break
    # Bulbs between the house walls
    s = Sign("silky_yard", "silky-osullivans", "dusk")
    for k in range(5):
        o = -5.0 - 4.0 * k
        p, q = fr.world(0.6, 5.6, o), fr.world(17.6, 5.6, o)
        t = np.linspace(0, 1, 15)
        pts = [p + (q - p) * v - [0, 1.1 * 4 * v * (1 - v), 0] for v in t]
        f.tube([v - [bl.origin[0], 0, -bl.origin[1]] for v in pts], 0.006, sides=3, caps=False, color=BLACK)
        for v in pts[1:-1]:
            s.tube([v - [0, 0.05, 0]], "bulb", 0.03)
    s.floor = y


def silky(bl):
    """The bar at the corner of B.B. King Boulevard."""
    S = SITE["silky"]
    wall, green, maroon, yellow = S["wall"], (44, 84, 62), (112, 36, 40), (214, 178, 66)
    top = S["top"]
    mass(bl, "silky", S["roof"], top, wall, back=(150, 112, 96), coping=(150, 140, 126))
    rooftop(bl, "silky", S["roof"], 71)
    fr = Front.of(bl, "silky")
    b, f, L = bl.m, bl.f, fr.length
    xs = (1.75, 4.95, 8.15)
    up = [sash(fr, x, 4.95, 1.95, 1.9, frame=(132, 40, 42), pair=2, sill=0.08, trim=S["trim"], seed=0.11 + 0.29 * k, level=0.03, use=FLATS) for k, x in enumerate(xs)]
    for x in xs:
        fr.sheet(f, rect(x - 1.06, 4.88, x + 1.06, 6.93).difference(rect(x - 0.975, 4.95, x + 0.975, 6.85)), 0.02, thick=0.02, color=green, mat=PAINT)
    vents = [arched(x, 0.75, 7.35, 7.75, 0.3, 5) for x in (2.4, 5.6, 8.6)]
    for v in vents:
        fr.sheet(f, v, 0.012, color=(34, 28, 28))
    fr.shops(top, up, [(0.3, L - 0.55)], 3.55, wall)
    fr.band(4.75, 0.14, 0.05, color=S["trim"], mat=STONE)
    fr.box(b, 0, L, 8.35, 8.5, 0, 0.06, color=wall, mat=BRICK)
    fr.dentils(8.5, 0.12, 0.08, 0.2, 0.4, color=wall, mat=BRICK)
    fr.box(b, 0, L, 8.62, top, 0, 0.1, color=wall, mat=BRICK)
    fr.box(b, L / 2 - 0.9, L / 2 + 0.9, top - 0.2, top + 0.3, -0.3, 0.12, color=S["trim"], mat=STONE, skip=())
    # Worn white paint of old wall signs
    rng = np.random.default_rng(9)
    for _ in range(26):
        x, h = rng.uniform(0.3, L - 1.2), rng.uniform(4.9, 8.2)
        if any(g.buffer(0.15).intersects(rect(x, h, x + 0.8, h + 0.24)) for g in [*up, *vents]):
            continue
        fr.sheet(f, rect(x, h, x + rng.uniform(0.3, 0.9), h + rng.uniform(0.1, 0.3)), 0.008, color=(186, 170, 158), mat=BRICK)
    ghost, n = text_shape("FURNITURE CO.", "alfa-slab-one", 0.42)
    for g in ghost:
        fr.sheet(f, affinity.translate(g, 5.6, 7.86).intersection(rect(0, 7.7, L, 8.32)), 0.01, color=(196, 184, 172), mat=BRICK)
    for x in np.linspace(0.7, L - 0.9, 6):  # anchor plates
        fr.sheet(f, affinity.rotate(rect(x - 0.11, 3.95, x + 0.11, 4.17), 45), 0.03, thick=0.03, color=(130, 44, 42), mat=PAINT)
    kw = dict(color=maroon, panel=yellow, frame=yellow, col_color=green, accent=(60, 104, 78), glass=(0.95, 2.5), door_color=(36, 34, 34), transom=True)
    shopfront(fr, 0.3, L - 0.55, 3.55, [("C", 0.24), ("W", 1.6), ("C", 0.24), ("W", 1.6), ("C", 0.24), ("D", 1.6), ("C", 0.24), ("W", 1.6), ("C", 0.24), ("W", 1.6), ("C", 0.24)], "silky-osullivans", "bar", **kw)
    fr.box(b, 0.2, L - 0.45, 3.5, 3.72, 0, 0.12, color=green, mat=PAINT)
    step = (L - 0.85 - 6 * 0.24) / 5 + 0.24
    for k, w in enumerate(("RIBS", "OYSTERS", "", "SHRIMP", "GUMBO")):
        if w:
            t, n = text_shape(w, "alfa-slab-one", 0.24)
            for g in t:
                fr.sheet(f, affinity.translate(affinity.scale(g, min(1, 1.2 / n), 1, origin=(0, 0)), 0.3 + 0.24 + step * (k + 0.5) - 0.12, 0.42), -0.15, color=maroon, mat=PAINT)
    # Gold leaf edged with light, one letter to a pane
    items = [("outline", ch, step * (k // 2) + 0.97 + 0.78 * (k % 2) - L / 2, 0.0, 0.42, "alegreya-sc", "gold") for k, ch in enumerate("OSULLIVANS")]
    se.window_neon(fr, "silky_transoms", "silky-osullivans", L / 2, 2.86, items, -0.16, "dusk")
    items = []
    for x, w in zip(xs, ("SI", "LK", "Y")):
        for k, ch in enumerate(w):
            items.append(("outline", ch, x - 0.5 + 0.98 * k - L / 2, 0.0, 0.55, "alegreya-sc", "gold"))
    se.window_neon(fr, "silky_upstairs", "silky-osullivans", L / 2, 5.6, items, -0.16, "dusk")
    s3 = 0.3 + 0.24 + step * 3.5 - 0.12
    se.window_neon(fr, "silky_flippin", "silky-osullivans", s3, 1.15, [("outline", w, 0, 0.96 - 0.3 * k, 0.21, "league-gothic", "red") for k, w in enumerate(("FLIPPIN", "DIPPIN", "SIPPIN", "RIBS"))], -0.21)
    se.window_neon(fr, "silky_oysters", "silky-osullivans", s3 + step, 1.2, [("outline", w, 0, 0.9 - 0.28 * k, 0.17, "league-gothic", "green") for k, w in enumerate(("OYSTERS", "ON THE", "HALFSHELL"))], -0.21)
    green_wall(bl, Front.of(bl, "silky", (S["front"] - 1) % len(S["ring"])), top)
    se.silky_front(fr)
    bl.place("silky", "Silky O'Sullivan's, 183 Beale", "Irish bar with a goat yard behind the Gallina front. Gold letters in the panes spell its name.", top=top)
    annex(bl)


def annex(bl):
    """The lean-to along the boulevard: green boards, a red tiled roof, yellow boards that promise oysters."""
    y = SITE["silky_side"]["pavement"]
    b, f = bl.m, bl.f
    green, tile = (40, 88, 70), (158, 78, 66)
    nw, sw, se_, ne = (729.52, -614.29), (709.5, -645.07), (719.82, -647.83), (731.13, -615.40)
    street, south, north = Front(bl, se_, ne, y), Front(bl, sw, se_, y), Front(bl, ne, nw, y)
    low, high = 2.85, (3.35, 4.15)  # eaves; along the bar's wall in the north and in the south
    street.sheet(b, rect(0, -SUNK, street.length, low), 0.0, color=green, mat=WOOD)
    south.sheet(b, shapely.Polygon([(0, -SUNK), (south.length, -SUNK), (south.length, low), (0, high[1])]), 0.0, color=green, mat=WOOD)
    north.sheet(b, shapely.Polygon([(0, -SUNK), (north.length, -SUNK), (north.length, high[0]), (0, low)]), 0.0, color=green, mat=WOOD)
    q = [street.at(-0.25, low - 0.03, 0.4), street.at(street.length + 0.2, low - 0.03, 0.4), arch.up(np.array(nw) - bl.origin, y + high[0]), arch.up(np.array(sw) - bl.origin, y + high[1])]
    q = np.array(q)
    b.flat(q + [0, 0.05, 0], [(0, 1, 2, 3)], color=tile, mat=CORRUGATED)
    b.flat(q, [(3, 2, 1, 0)], color=(80, 62, 52), mat=WOOD, ao=0.6)
    street.box(f, -0.25, street.length + 0.2, low - 0.12, low + 0.03, 0.38, 0.42, color=green, mat=PAINT, skip=())
    for s in np.arange(1.2, street.length, 2.4):  # posts and battens
        street.box(f, s - 0.05, s + 0.05, 0, low - 0.05, 0, 0.05, color=(32, 72, 58), mat=PAINT)
    for s in (4.2, 9.6, street.length - 2.6):
        street.box(f, s - 0.85, s + 0.85, 0.75, 2.35, 0.05, 0.09, color=(226, 206, 60), mat=PAINT)
        for words, h, cap, font, ink in (("Silky", 1.82, 0.36, "bevan", (28, 92, 62)), ("O'Sullivans", 1.4, 0.16, "libre-franklin", (30, 34, 32)), ("OYSTERS", 0.98, 0.21, "libre-franklin", (30, 34, 32))):
            street.text(f, s, h, words, cap, font, out=0.092, depth=0.004, color=ink, mat=PAINT)
    # Cooling machine on a steel frame beside the corner window
    c = north.plan(0.75, 1.0)
    f.box((c[0], y + 2.35, -c[1]), (1.1, 0.7, 0.75), yaw=north.yaw, color=(66, 92, 82), mat=PAINT)
    for u in (0.25, 1.25):
        for o in (0.65, 1.35):
            north.box(f, u - 0.03, u + 0.03, 0, 2.0, o - 0.03, o + 0.03, color=(44, 70, 60), mat=METAL, skip=())
    bl.place("silky_side", "Silky O'Sullivan's annex", "Kitchen and store of the bar on B.B. King Boulevard.", top=4.2)


def green_wall(bl, side, top):
    """The side towards the boulevard: painted green from end to end, the name in yellow and an arrow to the door."""
    f, M = bl.f, side.length
    ink = {"color": (216, 190, 62), "mat": PAINT}
    s0 = max(0.0, M - 16.5)
    green = (44, 86, 72)
    side.wall(-1.5, top + 0.02, [], s0=s0, s1=M, out=0.03, color=green, mat=PAINT)
    # Window beside the corner, in the colours of the front
    w0, w1, gold, maroon = M - 2.2, M - 0.62, (206, 172, 62), (104, 36, 40)
    side.box(f, w0 - 0.08, w1 + 0.08, 0.1, 3.72, 0.03, 0.06, color=gold, mat=PAINT)
    side.box(f, w0, w1, 0.16, 0.98, 0.06, 0.075, color=gold, mat=PAINT)
    side.sheet(bl.m, rect(w0, 1.02, w1, 3.66), 0.064, color=(40, 44, 46), mat=GLASS)
    Rooms.add(side, w0, w1, 1.02, 3.66, 0.066, "silky-osullivans", "bar")
    for u0, u1, h0, h1 in ((w0, w1, 0.98, 1.06), (w0, w1, 2.68, 2.8), (w0, w0 + 0.06, 1.0, 3.7), (w1 - 0.06, w1, 1.0, 3.7), ((w0 + w1) / 2 - 0.03, (w0 + w1) / 2 + 0.03, 1.0, 2.7)):
        side.box(f, u0, u1, h0, h1, 0.06, 0.11, color=maroon if h0 > 2 else gold, mat=PAINT)
    x = M - 1.25
    arrow = shapely.Polygon([(x - 0.3, 8.35), (x - 0.05, 8.75), (x + 0.2, 8.35), (x + 0.26, 5.15), (x + 0.52, 5.3), (x + 0.3, 4.75), (x + 0.1, 3.95), (x - 0.62, 4.65), (x - 0.85, 5.05), (x - 0.34, 4.98)])
    side.sheet(f, arrow, 0.042, **ink)
    for word, h, cap in (("On", 8.05, 0.62), ("Beale", 7.25, 0.52)):
        side.text(f, x - 1.75, h, word, cap, "bevan", out=0.036, depth=0.006, **ink)
    name, n = text_shape("SILKY O'SULLIVAN'S", "alfa-slab-one", 1.3)
    fit = min(1.0, (M - 4.6 - s0) / n)
    for g in name:
        side.sheet(f, affinity.translate(affinity.scale(g, fit, 1, origin=(0, 0)), (s0 + M - 4.0) / 2, 7.25), 0.036, **ink)
    glow = Sign("silky_wall", "silky-osullivans", "dusk")
    for k in range(5):
        s, h = M - 1.6 - 3.1 * k, 9.0 if k % 2 == 0 else 6.55
        gooseneck(side, s, h, out=0.8)
        glow.lamp(side.world(s, h - 0.15, 0.8), 520, "bulb", -0.5 * side.face - np.array([0, 1.0, 0]))
    glow.floor = side.y
    LIT.append((side.part(s0, M, 0.03), [rect(w0 - s0, 0.1, w1 - s0, 3.7)], green, False, 3.0, top))


def silky_shed(bl):
    """Bar and stage at the west side of the yard."""
    r = np.asarray(SITE["silky_shed"]["ring"])
    y = SITE["silky_shed"]["pavement"]
    bl.ground(y)
    p = arch.ccw(bl.rel(r))
    arch.walls(bl.m, p, y - 1.0, y + 4.0, color=(120, 86, 70), mat=WOOD)
    arch.slab(bl.m, arch.grow(p, 0.35), y + 4.0, y + 4.18, bottom=True, color=(120, 122, 120), mat=CORRUGATED)


def build(bl):
    for part in (bb_kings, company_store, memphis_music, walking_pants, lawler, schwab, pig, silky_entry, gallina, patio, silky, silky_shed):
        t = [sum(len(i) for i in b.i) for b in (bl.m, bl.f)]
        part(bl)
        u = [sum(len(i) for i in b.i) for b in (bl.m, bl.f)]
        print(f"  {part.__name__:<14} {u[0] - t[0]:>7} main {u[1] - t[1]:>7} fine")
