"""North side of Beale Street from the car park at Main to B.B. King Boulevard."""
import numpy as np
import shapely

import arch
import signs_east as se
import signs_west as sw
from kit import *
from kit import BLACK, IRON, SITE, WHITE
from mesh_format import BRICK, CONCRETE, CORRUGATED, MATTE, METAL, PAINT, STONE, WAREHOUSE, WOOD
from neon import STEADY, Sign

STUCCO = MATTE


def corbels(fr, y, h, color, s0=0.0, s1=None, out=0.16, step=0.42):
    """The usual brick cornice: a row of little brackets that carry two courses."""
    s1 = fr.length if s1 is None else s1
    fr.dentils(y, h * 0.5, out * 0.8, step * 0.5, step, s0, s1, color=color, mat=BRICK)
    fr.box(fr.m, s0, s1, y + h * 0.5, y + h, 0, out, color=color, mat=BRICK)


def lansky(bl):
    """126 Beale Street, corner of Second: red painted brick with ten tall windows."""
    S = SITE["lansky"]
    wall, trim, dark = S["wall"], S["trim"], (118, 48, 44)
    mass(bl, "lansky", S["roof"], S["top"], wall, skip={6, 0}, roof_color=(178, 176, 170), coping=(120, 50, 46))
    rooftop(bl, "lansky", S["roof"], 3, 1.2)
    fr = Front.of(bl, "lansky")
    frame = (52, 60, 64)
    up = row(fr, 5.7 + 2.0 * np.arange(10), 4.75, 1.0, 2.35, rise=0.2, frame=frame, sill=0.1, hood="seg", trim=dark, mat=PAINT)
    porch = arched(2.2, 2.2, 4.7, 7.6, 0.25)
    fr.shops(S["top"], [*up, porch, rect(1.35, -2, 3.25, 2.55)], [(5.3, 24.9)], 3.25, wall)
    fr.sheet(fr.m, rect(1.1, 4.7, 3.3, 7.6), -1.2, color=(34, 26, 26))
    balcony(fr, 0.9, 3.5, 4.7, out=0.75)
    door(fr, 1.35, 3.25, 2.5, -0.15, (206, 190, 158), glass=0.3, leaves=2, place="music-hall-of-fame", look="museum")
    # White letter box over the door
    fr.box(fr.m, 0.5, 5.0, 3.05, 4.3, 0, 1.25, color=(224, 224, 218), mat=PAINT, skip=())
    fr.box(fr.f, 0.45, 5.05, 4.3, 4.4, 0, 1.3, color=dark, mat=PAINT)
    fr.box(fr.f, 0.45, 5.05, 2.98, 3.06, 0, 1.3, color=dark, mat=PAINT)
    for k, (w, cap) in enumerate((("MEMPHIS MUSIC", 0.3), ("HALL OF FAME", 0.3))):
        fr.text(fr.f, 2.75, 3.75 - 0.46 * k, w, cap, "oswald", out=1.26, depth=0.01, color=(30, 28, 30), mat=PAINT)
    shopfront(fr, 5.3, 24.9, 3.25, [("C", 0.3), ("W", 2.0), ("W", 2.0), ("C", 0.3), ("DD", 2.4), ("C", 0.3), ("W", 2.0), ("W", 2.0), ("C", 0.3), ("W", 2.0), ("W", 2.0), ("C", 0.3), ("D", 1.6), ("C", 0.3)], "music-hall-of-fame", "museum", trim, glass=(0.7, 2.75), transom=False, column="square", fascia=(3.25, 0.42, 0.12, trim))
    for k in range(8):
        awning(fr, 5.4 + 2.43 * k, 5.4 + 2.43 * (k + 1) - 0.06, 3.3, out=1.15, drop=0.62, colors=((196, 198, 194), (150, 156, 158)), stripe=0.3, valance=0.16, scallop=False)
    for y, h, o in ((4.28, 0.14, 0.07), (8.0, 0.16, 0.08), (9.1, 0.22, 0.12), (9.85, 0.25, 0.18)):
        fr.band(y, h, o, color=wall, mat=BRICK)
    fr.dentils(9.33, 0.2, 0.1, 0.2, 0.42, color=wall, mat=BRICK)
    fr.box(fr.m, 13.4, 16.4, 8.35, 8.95, 0, 0.04, color=(196, 188, 172), mat=STONE)
    side = Front.of(bl, "lansky", 0)
    xs = np.arange(2.2, 46, 3.3)
    side.shops(S["top"], row(side, xs, 4.75, 1.0, 2.35, rise=0.2, frame=frame, sill=0.1, hood="seg", trim=dark, mat=PAINT), [(0.6, 9.4)], 3.25, wall)
    shopfront(side, 0.6, 9.4, 3.25, [("C", 0.3), ("W", 2.0), ("W", 2.0), ("C", 0.3), ("W", 2.0), ("W", 2.0), ("C", 0.3)], "music-hall-of-fame", "museum", trim, glass=(0.7, 2.75), transom=False, column="square", fascia=(3.25, 0.42, 0.12, trim))
    for y, h, o in ((4.28, 0.14, 0.07), (8.0, 0.16, 0.08), (9.1, 0.22, 0.12), (9.85, 0.25, 0.18)):
        side.band(y, h, o, color=wall, mat=BRICK)
    bl.place("lansky", "Lansky building, 126 Beale", "Clothier Bernard Lansky dressed Elvis Presley here. The Memphis Music Hall of Fame has its rooms in the building, which the Rock 'n' Soul Museum bought in 2024; the restaurant below closed in 2023.", top=S["top"])


def terrace(bl):
    """The deck west of it, over an open ground floor, with shade sails."""
    S = SITE["lansky_terrace"]
    wall, y = S["wall"], S["pavement"]
    bl.ground(y)
    b, f = bl.m, bl.f
    r = arch.ccw(bl.rel(S["ring"]))
    arch.slab(b, r, y + 3.0, y + S["roof"], bottom=True, color=wall, mat=BRICK)
    b.prism(shapely.Polygon(arch.grow(r, -0.3)), y + S["roof"], y + S["roof"] + 0.03, color=(150, 142, 128), mat=WOOD)
    k = S["front"]
    fr = Front.of(bl, "lansky_terrace")
    side = Front.of(bl, "lansky_terrace", (k - 1) % len(r))
    for g in (fr, side):
        n = max(2, int(g.length / 3.4))
        for i in range(n):
            s = 0.45 + (g.length - 0.9) * i / max(1, n - 1)
            g.box(b, s - 0.42, s + 0.42, 0.55, 3.0, -0.85, 0.0, color=wall, mat=BRICK, skip=())
            g.box(b, s - 0.48, s + 0.48, -0.6, 0.55, -0.91, 0.06, color=(176, 168, 152), mat=CONCRETE, skip=())
    back = arch.grow(r, -2.6)
    arch.walls(b, back, y - 0.4, y + 3.0, color=(70, 40, 38), ao=0.5)
    arch.railing(f, [(*p, y + S["roof"]) for p in np.vstack([r, r[:1]])], h=1.05, post=2.0, color=BLACK)
    c = r.mean(0)
    posts = [c + (p - c) * 0.72 for p in r[:: max(1, len(r) // 5)]][:5]
    tops = []
    for i, p in enumerate(posts):
        h = y + S["roof"] + (3.6 if i % 2 else 2.9)
        b.beam((p[0], y + S["roof"], -p[1]), (p[0], h, -p[1]), 0.13, 0.13, color=BLACK, mat=PAINT)
        tops.append(np.array([p[0], h - 0.1, -p[1]]))
    for i in range(len(tops) - 2):
        sail(b, tops[i], tops[i + 1], tops[i + 2], ((206, 172, 104), (196, 190, 174))[i % 2])
    bl.place("lansky_terrace", "Terrace at 126 Beale", "Roof deck over an open ground floor on the west side of the Lansky building.", top=S["top"])


def sail(b, p, q, r, color, n=6, dip=0.35):
    """Shade cloth between three posts, hollow edges and a slack middle."""
    v, idx = [], {}
    c = (p + q + r) / 3
    for i in range(n + 1):
        for j in range(n + 1 - i):
            a, s, t = i / n, j / n, 1 - i / n - j / n
            m = a * p + s * q + t * r
            edge = min(a, s, t)
            m = c + (m - c) * (1 - 0.35 * (1 - max(a, s, t)) * (1 - edge * 3) * 0.6)
            m = m - [0, dip * 27 * a * s * t * 0.5, 0]
            idx[i, j] = len(v)
            v.append(m)
    f = []
    for i in range(n):
        for j in range(n - i):
            f.append((idx[i, j], idx[i + 1, j], idx[i, j + 1]))
            if i + j < n - 1:
                f.append((idx[i + 1, j], idx[i + 1, j + 1], idx[i, j + 1]))
    b.flat(v, f, color=color)
    b.flat(v, [k[::-1] for k in f], color=tuple(int(c * 0.9) for c in color))


def cafe(bl):
    """Blues City Cafe at the corner of Second Street."""
    S = SITE["cafe"]
    wall, green, y = S["wall"], S["trim"], S["pavement"]
    top = 7.0
    mass(bl, "cafe", S["roof"], top, wall, skip={1, 2}, roof_color=(190, 188, 182), coping=(48, 48, 50))
    fr, sec = Front.of(bl, "cafe"), Front.of(bl, "cafe", 1)
    b, f = bl.m, bl.f
    cut = 2.3  # the corner stands back behind a green steel post
    L = sec.length
    for g, s0, s1 in ((fr, cut, fr.length - 0.35), (sec, 6.0, L - cut)):
        g.shops(top, [], [(0.0, s1) if g is fr else (s0, L)], 4.0, wall)
        plan = [("C", 0.12), ("W", 1.5), ("W", 1.5), ("C", 0.12), ("W", 1.5), ("W", 1.5), ("C", 0.12)] if g is fr else [("C", 0.12), ("W", 1.5), ("W", 1.5), ("C", 0.12), ("D", 1.3), ("C", 0.12), ("W", 1.5), ("W", 1.5), ("C", 0.12), ("W", 1.5), ("W", 1.5), ("C", 0.12), ("W", 1.5), ("W", 1.5), ("C", 0.12)]
        shopfront(g, s0, s1, 2.75, plan, "blues-city-cafe", "diner", (28, 28, 32), glass=(0.75, 2.65), transom=False, column="square", col_color=green, frame=(46, 70, 60), deep=0.7, door_h=2.62)
        # Band of small green windows that runs round the corner
        a0, a1 = (0.0, s1) if g is fr else (s0, L)
        n = int(round((a1 - a0) / 1.02))
        g.box(b, a0, a1, 2.72, 2.95, -0.16, 0.05, color=green, mat=PAINT, skip=())
        g.box(b, a0, a1, 3.82, 4.02, -0.16, 0.04, color=green, mat=PAINT, skip=())
        part = pane(b, (a1 - a0) / n, 0.88, green, mull=(0, 0.44), bar=0.03, use=WAREHOUSE, level=0.0, blinds=0.0)
        p, q = g.plan(a0, -0.12), g.plan(a1, -0.12)
        b.wall((p[0], -p[1]), (q[0], -q[1]), y + 2.95, y + 3.83, part=part, cols=n, rows=1, color=green, mat=PAINT)
        Rooms.add(g, a0, a1, 2.97, 3.8, -0.105, "blues-city-cafe", "diner")
        for k in range(n + 1):
            x = a0 + (a1 - a0) * k / n
            g.box(f if k % 2 else b, x - 0.09, x + 0.09, 2.95, 3.83, -0.12, 0.0, color=green, mat=PAINT)
        # Red bands with painted words under the panes, short blue and white awnings over them
        g.box(b, s0, s1, 0.72, 1.12, -0.17, -0.12, color=(150, 30, 34), mat=PAINT)
        words = ("MUSIC", "FOOD", "STEAKS", "RIBS") if g is fr else ("CATFISH", "GUMBO", "SHRIMP", "KITCHEN OPEN LATE", "FOOD", "MUSIC")
        for k, w in enumerate(words):
            x = s0 + (s1 - s0) * (k + 0.5) / len(words)
            g.text(f, x, 0.82, w, 0.2, "oswald", out=-0.115, depth=0.008, color=WHITE, mat=PAINT)
        awning(g, s0 + 0.1, s1 - 0.1, 2.85, out=0.75, drop=0.32, colors=((58, 84, 150), WHITE), stripe=0.16, valance=0.2)
        g.box(b, s0 if g is fr else 0, s1 if g is sec else g.length, -0.4, 0.35, -0.16, -0.1, color=(24, 24, 28), mat=PAINT)
    # Doors behind the corner post
    a, c = sec.plan(L - cut, -0.2), fr.plan(cut, -0.2)
    slant = Front(bl, a + bl.origin, c + bl.origin, y)
    w = slant.length
    slant.wall(-0.4, 2.75, [rect(0.45, -1, w - 0.45, 2.45)], 0.05, color=(46, 70, 60), mat=PAINT)
    door(slant, 0.45, w - 0.45, 2.42, -0.05, green, leaves=2, place="blues-city-cafe", look="diner")
    slant.text(f, w / 2, 2.5, "Welcome", 0.14, "yellowtail", out=0.01, depth=0.005, color=(214, 90, 60), mat=PAINT)
    corner = fr.plan(0.0)
    tri = [arch.up(q, y + 2.78) for q in (corner, a, c)]
    b.flat(tri[::-1], [(0, 1, 2)], color=(60, 62, 60), ao=0.45)
    b.flat(tri, [(0, 1, 2)], color=(60, 62, 60), ao=0.45)
    p = corner - fr.o * 0.12 - sec.o * 0.12
    b.box((p[0], y + 1.25, -p[1]), (0.24, 3.1, 0.24), yaw=fr.yaw, color=(56, 92, 74), mat=PAINT)
    downpipe(fr, 0.18, 0.2, 5.6, color=(34, 36, 40))
    for g in (fr, sec):
        g.band(top - 0.12, 0.14, 0.05, color=(48, 48, 50), mat=PAINT)
        for k in range(int(g.length / 3.1)):
            g.box(f, 1.6 + 3.1 * k, 1.95 + 3.1 * k, 6.05, 6.25, 0.0, 0.012, color=(70, 62, 54))
    # Kitchen fans, seen from half the street
    for dx, r, h in ((3.0, 0.62, 1.9), (5.4, 0.52, 1.6)):
        q = sec.plan(L - dx, -3.2 - dx * 0.4)
        b.lathe([(r * 0.7, 0), (r * 0.7, h * 0.45), (r * 1.15, h * 0.55), (r * 1.15, h * 0.75), (r * 0.5, h * 0.8), (r * 0.8, h), (0, h)], center=(q[0], y + roof_at("cafe", *(q + bl.origin)), -q[1]), sides=12, color=(176, 180, 182), mat=METAL)
    q = sec.plan(L - 11, -4)
    b.box((q[0], y + roof_at("cafe", *(q + bl.origin)) + 0.8, -q[1]), (3.4, 1.3, 2.0), yaw=sec.yaw, color=(170, 174, 176), mat=METAL)
    sw.blues_city(fr, "bcc_beale")
    g = sw.blues_city(sec, "bcc_second")
    sw.corner_cafe(sec)
    glass = -0.2
    se.window_neon(fr, "bcc_window", "blues-city-cafe", 4.2, 1.35, [("script", "World Famous", 0, 0.32, 0.17, "yellowtail", "red"), ("script", "Steaks", 0, 0.02, 0.22, "yellowtail", "red")], glass)
    se.window_neon(sec, "bcc_window2", "blues-city-cafe", L - 4.4, 1.35, [("script", "Best Meal", 0, 0.32, 0.18, "yellowtail", "green"), ("script", "on Beale", 0, 0.02, 0.18, "yellowtail", "green")], glass)
    se.window_neon(sec, "bcc_late", "blues-city-cafe", L - 7.8, 1.4, [("script", "OPEN LATE", 0, 0.1, 0.2, "league-gothic", "ruby"), ("oval", 0, 0.2, 0.55, 0.24, "blue")], glass, "dusk")
    bl.place("cafe", "Blues City Cafe", "Kitchen, bar and stage at Second Street, known for the forks of glass tube on its signs. Opened in 1991, under this name since 1993.", top=top)
    return g


def n140(bl):
    """Narrow grey stucco front with the BAR sign."""
    S = SITE["n140"]
    wall = S["wall"]
    mass(bl, "n140", S["roof"], S["top"], wall, mat=STUCCO, sides=(150, 148, 140), coping=(150, 156, 156))
    fr = Front.of(bl, "n140")
    up = row(fr, (1.35, 3.75), 4.75, 1.1, 2.0, frame=(48, 56, 64), lights=(3, 2), sill=0.06, trim=wall, mat=STUCCO)
    fr.shops(S["top"], up, [(0.35, fr.length - 0.35)], 2.9, wall, STUCCO)
    shopfront(fr, 0.35, fr.length - 0.35, 2.9, [("O", 2.2), ("C", 0.2), ("F", 1.1), ("P", 0.7)], "blues-city-cafe", "bar", (42, 42, 46), glass=(1.05, 2.4), transom=False, column="square")
    awning(fr, 0.2, fr.length - 0.2, 3.55, out=1.45, drop=0.75, colors=((36, 34, 36), (128, 48, 58)), stripe=0.33, valance=0.24)
    for x, words in ((1.0, "FROZEN DRINKS"), (2.5, "BIGGEST ON BEALE")):
        fr.sheet(fr.f, sw.disc(x, 2.55, 0.62, 24, ry=0.2), 1.48, both=True, color=WHITE, mat=PAINT)
        fr.text(fr.f, x, 2.48, words, 0.12, "archivo-black", out=1.485, depth=0.004, color=(170, 40, 44), mat=PAINT)
    fr.box(fr.f, 2.2, 2.75, 7.35, 7.65, 0, 0.012, color=(60, 60, 60))
    sw.bar(fr)
    bl.place("n140", "140 Beale", "Two storeys of grey plaster with a bar counter on the street.", top=S["top"])


def lerner(bl):
    """The Lerner Building of 1924: two shops under one brick front with stone lines."""
    W, E = SITE["lerner_west"], SITE["lerner_east"]
    wall, stone = W["wall"], W["trim"]
    for key, S in (("lerner_west", W), ("lerner_east", E)):
        mass(bl, key, S["roof"], S["top"] - (0 if key == "lerner_west" else 0.27), wall, coping=stone)
        rooftop(bl, key, S["roof"], 11 if key == "lerner_west" else 12)
    a, c = Front.of(bl, "lerner_west"), Front.of(bl, "lerner_east", y=W["pavement"])
    blue = (140, 162, 172)
    kw = {"frame": blue, "sill": 0.0, "pair": 2, "depth": 0.14, "blinds": 0.75}
    e = c.length - 0.3
    wins = {a: row(a, (2.05, 7.15), 4.95, 2.35, 2.0, **kw), c: row(c, (2.35,), 4.95, 2.35, 2.0, **kw)}
    y1 = {a: W["top"], c: W["top"]}
    spans = {a: [(0.45, 7.35), (7.75, 8.95)], c: [(0.3, e)]}
    for g, L in ((a, a.length), (c, c.length)):
        g.shops(y1[g], wins[g], spans[g], [3.05, 2.6] if g is a else 3.15, wall)
        kw = {"color": stone, "mat": STONE}
        g.box(bl.m, 0, L, 4.78, 4.95, 0, 0.06, **kw)
        g.box(bl.m, 0, L, 7.02, 7.12, 0, 0.03, **kw)
        # Long framed panel under the parapet, lozenges between the windows
        x0, x1 = (0.75, L - 1.5) if g is a else (1.2, L - 0.4)
        ring = rect(x0, 7.55, x1, 8.75)
        g.sheet(bl.m, ring.difference(ring.buffer(-0.1, join_style="mitre")), 0.035, thick=0.035, **kw)
        for x in np.linspace(x0 + 1.2, x1 - 1.2, 2):
            g.box(bl.f, x - 0.3, x + 0.3, 8.05, 8.3, 0, 0.012, color=(56, 48, 44))
        xs = (0.42, 3.75, 4.75, 8.85) if g is a else (0.6, 4.2)
        for x in xs:
            g.sheet(bl.f, shapely.affinity.rotate(rect(x - 0.13, 5.85, x + 0.13, 6.11), 45), 0.02, thick=0.02, **kw)
        for x in (0.12, L - 0.12):
            g.box(bl.f, x - 0.12, x + 0.12, 3.2, 3.5, 0, 0.03, **kw)
    a.box(bl.m, a.length - 1.35, a.length + 1.05, 7.75, 8.75, 0, 0.05, color=stone, mat=STONE)
    a.text(bl.f, a.length - 0.15, 8.35, "1924", 0.22, "cinzel", out=0.05, depth=0.008, color=(170, 162, 146), mat=STONE)
    a.text(bl.f, a.length - 0.15, 7.92, "LERNER", 0.26, "cinzel", out=0.05, depth=0.008, color=(170, 162, 146), mat=STONE)
    # 142: boards with red letters, bar windows, steel door
    shopfront(a, 0.45, 7.35, 3.05, [("O", 2.0), ("P", 0.35), ("F", 1.1), ("P", 0.35), ("O", 2.0)], "blues-city-band-box", "club", (34, 34, 38), glass=(0.95, 2.45), transom=False, frame=WHITE, door_color=(128, 134, 138))
    for k, ch in enumerate("MUSIC"):
        x = 1.15 + 1.38 * k
        a.box(bl.m, x - 0.62, x + 0.62, 3.4, 4.45, 0.02, 0.12, color=(222, 218, 206), mat=PAINT)
        a.text(bl.f, x, 3.62, ch, 0.62, "alfa-slab-one", out=0.12, depth=0.02, color=(170, 34, 40), mat=PAINT)
    a.box(bl.m, 0.45, 7.35, 3.08, 3.38, 0.0, 0.1, color=(26, 26, 28), mat=PAINT)
    a.text(bl.f, 3.9, 3.14, "KITCHEN   OPEN   LATE", 0.18, "archivo-black", out=0.1, depth=0.01, color=WHITE, mat=PAINT)
    awning(a, 0.4, 7.4, 3.05, out=1.3, drop=0.6, colors=((34, 32, 34), (130, 46, 58)), stripe=0.36, valance=0.22)
    door(a, 7.85, 8.85, 2.45, -0.18, (60, 72, 70), place="blues-city-band-box", look="club")
    awning(a, 7.7, 9.0, 3.05, out=1.0, drop=0.65, colors=((176, 34, 40),), stripe=0.33, valance=0.2)
    # 144: general store
    pale = (150, 176, 164)
    shopfront(c, 0.3, e, 3.15, [("W", 1.3), ("D", 1.4), ("W", 1.8)], "blues-city-general-store", "shop", pale, glass=(0.7, 2.9), transom=False, plinth=(150, 136, 112))
    for k, ch in enumerate("GIFTS"):
        x = 0.72 + (e - 0.84) / 4 * k
        c.box(bl.m, x - 0.43, x + 0.43, 3.55, 4.5, 0.02, 0.12, color=(222, 218, 206), mat=PAINT)
        c.text(bl.f, x, 3.76, ch, 0.52, "alfa-slab-one", out=0.12, depth=0.02, color=(170, 34, 40), mat=PAINT)
    v = [c.at(0.2, 3.42, 0.02), c.at(e + 0.1, 3.42, 0.02), c.at(e + 0.1, 3.12, 1.1), c.at(0.2, 3.12, 1.1)]
    bl.m.flat(v[::-1], [(0, 1, 2, 3)], color=pale, mat=CORRUGATED)
    bl.m.flat(v, [(0, 1, 2, 3)], color=(110, 128, 120), ao=0.5)
    c.box(bl.f, 0.2, e + 0.1, 3.0, 3.13, 1.07, 1.1, color=pale, mat=PAINT)
    sw.bandbox(a)
    sw.general_store(c)
    for g, s in ((a, 2.5), (a, 6.3)):
        speaker(g, s, 2.72, 0.5, 0.32)
    bl.place("lerner_west", "Lerner Building, 142 Beale", "Shop and club front of 1924 in brown brick with stone lines; the Blues City Band Box plays here.", top=W["top"])
    bl.place("lerner_east", "Lerner Building, 144 Beale", "The eastern half of the 1924 front, a general store with letters on boards.", top=W["top"])


def club152(bl):
    """Three storeys of pale yellow brick, empty since the club closed."""
    S = SITE["club152"]
    wall, stone = S["wall"], S["trim"]
    mass(bl, "club152", S["roof"], S["top"], wall, skip={3}, sides=(176, 168, 154), back=(150, 140, 128), coping=(170, 168, 160))
    rooftop(bl, "club152", S["roof"], 5, 1.0)
    fr = Front.of(bl, "club152")
    L = fr.length
    xs = [1.55, 2.95, 4.35, 7.1, 9.6, 12.1, 14.9, 17.45]
    kw = {"frame": (92, 104, 112), "sill": 0.1, "trim": stone, "depth": 0.24, "blinds": 0.6}
    w = [1.0, 1.0, 1.0, 1.25, 1.25, 1.25, 1.25, 1.25]
    holes = [sash(fr, x, y, v, 2.65, seed=0.11 + 0.29 * (k % 3), **kw) for y in (5.6, 10.3) for k, (x, v) in enumerate(zip(xs, w))]
    fr.shops(S["top"], holes, [(0.5, L - 0.5)], 4.6, wall)
    b, f = bl.m, bl.f
    for y in (5.35, 9.75, 13.35):
        fr.band(y, 0.16, 0.07, color=stone, mat=STONE)
    fr.box(b, 0, L, 8.95, 9.05, 0, 0.05, color=wall, mat=BRICK)
    fr.dentils(9.05, 0.28, 0.08, 0.2, 0.42, color=wall, mat=BRICK)
    fr.box(b, 0, L, 9.33, 9.42, 0, 0.09, color=wall, mat=BRICK)
    fr.dentils(14.2, 0.35, 0.16, 0.22, 0.5, color=wall, mat=BRICK)
    fr.box(b, 0, L, 14.55, 14.75, 0, 0.18, color=wall, mat=BRICK)
    fr.moulding(b, [(0, 0), (0.12, 0.0), (0.2, 0.14), (0.42, 0.2), (0.42, 0.32), (0, 0.36)], S["top"] - 0.5, color=stone, mat=STONE)
    for x in (0.0, L - 0.62):  # corner piers in darker brick
        fr.box(b, x, x + 0.62, 4.6, S["top"] - 0.5, 0, 0.09, color=(168, 132, 112), mat=BRICK)
    # Dark timber front of the closed club: shutters down, no light
    dark = (40, 48, 60)
    shopfront(fr, 0.5, L - 0.5, 4.6, [("P", 1.2), ("G", 2.6), ("P", 0.4), ("F", 1.2), ("P", 0.6), ("G", 2.6), ("P", 0.6), ("FF", 1.9), ("P", 0.6), ("G", 2.6), ("P", 1.2)], "club-152", "dark", dark, glass=(1.1, 2.6), transom=False, deep=0.6)
    fr.box(b, 0.45, L - 0.45, 3.35, 4.6, -0.1, 0.12, color=dark, mat=PAINT)
    n = 14
    part = pane(b, (L - 1.6) / n, 0.7, dark, bar=0.03, use=WAREHOUSE, level=0.0, blinds=0.2)
    p, q = fr.plan(0.8, 0.13), fr.plan(L - 0.8, 0.13)
    b.wall((p[0], -p[1]), (q[0], -q[1]), fr.y + 3.65, fr.y + 4.35, part=part, cols=n, rows=1, color=dark, mat=PAINT)
    for k in range(n + 1):
        x = 0.8 + (L - 1.6) * k / n
        fr.box(f, x - 0.04, x + 0.04, 3.62, 4.38, 0.12, 0.17, color=dark, mat=PAINT)
    roof = [fr.at(0.4, 3.35, 0.1), fr.at(L - 0.4, 3.35, 0.1), fr.at(L - 0.4, 2.92, 1.15), fr.at(0.4, 2.92, 1.15)]
    b.flat(roof[::-1], [(0, 1, 2, 3)], color=(86, 92, 98), mat=CORRUGATED)
    b.flat(roof, [(0, 1, 2, 3)], color=(40, 42, 44), ao=0.5)
    fr.box(f, 0.4, L - 0.4, 2.84, 2.93, 1.1, 1.16, color=dark, mat=PAINT)
    sw.heart(fr)
    bl.place("club152", "Former Club 152", "Three storeys of pale brick, the tallest front of this block. The dance club on its three floors has closed.", top=S["top"])


def watson(bl):
    """The Watson building: six windows under arched hoods, one roof with two shops."""
    S = SITE["watson"]
    wall, stone, dark = S["wall"], S["trim"], (126, 74, 60)
    mass(bl, "watson", S["roof"], S["top"], wall, coping=dark)
    rooftop(bl, "watson", S["roof"], 8)
    fr = Front.of(bl, "watson")
    L = fr.length
    xs = 1.35 + (L - 2.7) / 5 * np.arange(6)
    up = row(fr, xs, 4.85, 1.05, 2.1, rise=0.22, frame=(214, 214, 208), sill=0.12, hood="key", trim=dark, mat=BRICK)
    fr.shops(S["top"], up, [(0.25, L - 0.25)], 3.3, wall)
    corbels(fr, 8.45, 0.8, wall)
    fr.box(bl.m, 0, L, 9.25, 9.6, 0, 0.2, color=wall, mat=BRICK)
    fr.box(bl.m, L / 2 - 1.1, L / 2 + 1.1, 9.05, 9.5, 0, 0.24, color=stone, mat=STONE)
    fr.text(bl.f, L / 2, 9.14, "WATSON", 0.24, "cinzel", out=0.24, depth=0.006, color=(150, 140, 122), mat=STONE)
    for x in xs:
        fr.box(bl.f, x - 0.36, x + 0.36, 7.75, 8.1, 0, 0.012, color=(44, 32, 30))
    for x in (2.6, 6.0, 9.4):  # floodlights on arms over the parapet
        fr.rod(bl.f, [(x, 9.6, 0.0), (x, 10.1, 0.9)], 0.02, color=IRON, mat=PAINT)
        c = fr.at(x, 10.05, 1.0)
        bl.f.box(c, (0.42, 0.14, 0.28), yaw=fr.yaw, color=(196, 198, 198), mat=PAINT)
    m = L * 0.52
    yellow = (218, 178, 58)
    shopfront(fr, 0.25, m, 3.3, [("F", 1.0), ("P", 0.2), ("O", 1.7), ("O", 1.7), ("P", 0.3), ("F", 1.0)], "beale-sweets", "bar", yellow, glass=(1.0, 2.4), transom=False, door_color=(150, 40, 36))
    shopfront(fr, m, L - 0.25, 3.3, [("W", 1.6), ("D", 1.5), ("W", 1.9)], "beale-sweets", "candy", (40, 38, 42), glass=(0.6, 2.7))
    awning(fr, 0.1, m, 4.4, out=1.6, drop=1.05, colors=((58, 74, 72), (206, 208, 200)), stripe=0.34, valance=0.24)
    awning(fr, m, L + 0.1, 4.4, out=1.6, drop=1.05, colors=((58, 172, 190), (220, 130, 158)), stripe=0.34, valance=0.24, peaks=1)
    g = Sign("sweets_bulbs", "beale-sweets", "dusk")
    for k, x in enumerate(np.linspace(m + 0.1, L, 22)):
        g.tube([fr.world(x, 3.02 - 0.07 * np.sin(k * np.pi / 3.5) ** 2, 1.66)], ("red", "green", "gold", "sky", "pink")[k % 5], 0.022, STEADY, 0)
    g.floor = fr.y
    fr.text(bl.f, 3.0, 2.78, "COLD BEER", 0.16, "alfa-slab-one", out=0.03, depth=0.01, color=(170, 34, 40), mat=PAINT)
    sw.sweets(fr)
    bl.place("watson", "Watson building, 156 Beale", "Two storeys with corbelled brick and hooded windows; Beale Sweets sells candy by the pound below.", top=S["top"])


def west_patio(bl):
    """Fenced yard beside King's Palace with painted boards on the wall."""
    a, c = np.array(SITE["watson"]["ring"][(SITE["watson"]["front"] + 1) % 4]), np.array(SITE["kings_palace"]["ring"][SITE["kings_palace"]["front"]])
    y = (SITE["watson"]["pavement"] + SITE["kings_palace"]["pavement"]) / 2
    fr = Front(bl, a, c, y)
    bl.ground(y)
    green = (44, 78, 58)
    L = fr.length
    for k in range(int(L / 0.16)):
        x = 0.1 + 0.16 * k
        fr.box(bl.m if k % 2 else bl.f, x, x + 0.14, -0.5, 1.9 + 0.03 * (k % 3), -0.05, -0.02, color=green, mat=WOOD)
    fr.box(bl.m, 0.05, L - 0.05, -0.5, 1.75, -0.1, -0.05, color=(38, 66, 50), mat=WOOD)
    for x in (0.1, L / 3, 2 * L / 3, L - 0.1):
        fr.box(bl.m, x - 0.08, x + 0.08, -0.5, 2.1, -0.12, 0.02, color=green, mat=WOOD)
    fr.box(bl.m, L * 0.42, L * 0.62, 2.1, 2.75, -0.1, 0.0, color=(226, 220, 200), mat=PAINT)
    fr.text(bl.f, L * 0.52, 2.33, "PATIO", 0.24, "alfa-slab-one", out=0.0, depth=0.01, color=(150, 36, 36), mat=PAINT)
    # Boards on the side wall of King's Palace, our own words instead of its painted pictures
    side = Front.of(bl, "kings_palace", (SITE["kings_palace"]["front"] - 1) % 4)
    for x0, y0, w, h, col, words in ((side.length - 3.3, 6.6, 2.8, 2.1, (176, 120, 92), ""), (side.length - 3.4, 4.0, 1.5, 2.1, (96, 60, 118), "BLUES"), (side.length - 1.75, 3.2, 1.25, 3.0, (222, 212, 186), "CAFE"), (side.length - 3.4, 2.7, 1.5, 0.9, (226, 224, 216), "PATIO")):
        side.box(bl.m, x0, x0 + w, y0, y0 + h, 0.0, 0.05, color=col, mat=PAINT)
        if words:
            side.text(bl.f, x0 + w / 2, y0 + h * 0.5, words, min(0.4, w * 0.24), "limelight", out=0.05, depth=0.008, color=(230, 200, 90) if col[2] > 100 else (60, 40, 36), mat=PAINT)


def kings_palace(bl):
    S = SITE["kings_palace"]
    wall, stone, red = S["wall"], S["trim"], (150, 40, 40)
    mass(bl, "kings_palace", S["roof"], S["top"], wall, coping=(120, 70, 58))
    rooftop(bl, "kings_palace", S["roof"], 21)
    fr = Front.of(bl, "kings_palace")
    L = fr.length
    up = row(fr, 1.25 + (L - 2.5) / 4 * np.arange(5), 5.2, 1.1, 2.4, rise=0.25, frame=(206, 200, 186), sill=0.1, hood="seg", trim=stone)
    fr.shops(S["top"], up, [(0.4, L - 0.4)], 3.5, wall)
    corbels(fr, 9.6, 0.8, wall, out=0.24, step=0.62)
    fr.moulding(bl.m, [(0.2, 0), (0.32, 0.08), (0.46, 0.2), (0.46, 0.34), (0, 0.4)], 10.4, color=(120, 70, 58), mat=BRICK)
    for y in (4.6, 8.7):
        fr.band(y, 0.14, 0.05, color=stone, mat=STONE)
    shopfront(fr, 0.4, L - 0.4, 3.5, [("C", 0.24), ("W", 1.8), ("DD", 2.2), ("W", 1.8), ("C", 0.24), ("O", 2.4), ("C", 0.24)], "kings-palace-cafe", "diner", (64, 34, 32), glass=(0.65, 2.7), accent=(190, 160, 80))
    awning(fr, 0.2, L - 0.2, 4.2, out=1.5, drop=0.9, colors=(red, WHITE), stripe=0.36, valance=0.26)
    fr.text(bl.f, L / 2, 3.09, "KING'S PALACE CAFE", 0.17, "alfa-slab-one", out=1.52, depth=0.008, color=(226, 222, 208), mat=PAINT)
    speaker(fr, 3.4, 4.75)
    flagstaff(fr, 8.4, 5.0)
    sw.kings_palace(fr)
    se.window_neon(fr, "kings_window", "kings-palace-cafe", 1.6, 1.4, [("script", "Gumbo", 0, 0.2, 0.26, "yellowtail", "orange"), ("oval", 0, 0.28, 0.5, 0.26, "sky")], -0.21)
    bl.place("kings_palace", "King's Palace Cafe, 162 Beale", "Brick front with a bracketed cornice. The rusted sign still promises air conditioning.", top=S["top"])


def absinthe(bl):
    S = SITE["absinthe"]
    wall, trim = S["wall"], S["trim"]
    mass(bl, "absinthe", S["roof"], S["top"], wall)
    fr = Front.of(bl, "absinthe")
    L = fr.length
    up = row(fr, (1.15, L / 2, L - 1.15), 5.1, 1.05, 2.5, frame=(70, 84, 76), sill=0.1, hood="flat", trim=(150, 140, 124))
    fr.shops(S["top"], up, [(0.35, L - 0.35)], 3.7, wall)
    corbels(fr, 9.3, 0.7, wall, out=0.2)
    fr.band(10.0, 0.3, 0.26, color=wall, mat=BRICK)
    fr.band(4.55, 0.16, 0.06, color=(150, 140, 124), mat=STONE)
    shopfront(fr, 0.35, L - 0.35, 3.7, [("C", 0.2), ("W", 2.0), ("D", 1.7), ("C", 0.2), ("F", 1.1), ("C", 0.2)], "absinthe-room", "bar", trim, glass=(0.75, 2.75), accent=(120, 150, 90), fascia=(3.7, 0.5, 0.14, trim))
    fr.text(bl.f, L / 2, 3.82, "ABSINTHE ROOM", 0.26, "limelight", out=0.145, depth=0.01, color=(196, 214, 140), mat=PAINT)
    # The door that stands in a flood of green, with the number of the stairs over it
    g = Sign("absinthe_door", "absinthe-room")
    x = L - 1.05
    sw.absinthe(fr, x - 0.95)
    fr.text(bl.f, x, 2.86, "162", 0.24, "alfa-slab-one", out=-0.16, depth=0.01, color=(224, 220, 206), mat=PAINT)
    fr.text(bl.f, x, 2.66, "UPSTAIRS", 0.11, "archivo-black", out=-0.16, depth=0.006, color=(224, 220, 206), mat=PAINT)
    for s in (x - 0.62, x + 0.62):
        g.tube([fr.world(s, 0.3, -0.05), fr.world(s, 2.5, -0.05)], "green", 0.0075)
    g.tube([fr.world(x - 0.62, 2.55, -0.05), fr.world(x + 0.62, 2.55, -0.05)], "green", 0.0075)
    g.floor = fr.y
    bl.place("absinthe", "Absinthe Room, 166 Beale", "Upstairs bar next to King's Palace; its door stands in green light.", top=S["top"])


def tap_room(bl):
    S = SITE["tap_room"]
    wall, stone = S["wall"], S["trim"]
    mass(bl, "tap_room", S["roof"], S["top"], wall)
    fr = Front.of(bl, "tap_room")
    L = fr.length
    up = row(fr, 1.0 + (L - 2.0) / 3 * np.arange(4), 5.0, 0.95, 2.3, rise=0.2, frame=(200, 196, 184), sill=0.1, hood="seg", trim=stone)
    fr.shops(S["top"], up, [(0.35, L - 0.35)], 3.5, wall)
    corbels(fr, 8.4, 0.7, wall)
    fr.band(9.1, 0.35, 0.2, color=stone, mat=STONE)
    shopfront(fr, 0.35, L - 0.35, 3.5, [("C", 0.2), ("O", 2.2), ("C", 0.2), ("D", 1.7), ("C", 0.2), ("O", 2.2), ("C", 0.2)], "tap-room", "bar", (78, 50, 34), glass=(1.0, 2.7), accent=(200, 160, 80), fascia=(3.5, 0.48, 0.12, (78, 50, 34)))
    fr.text(bl.f, L / 2, 3.61, "TAP ROOM", 0.28, "alfa-slab-one", out=0.125, depth=0.012, color=(226, 190, 104), mat=PAINT)
    sw.tap_room(fr)
    se.window_neon(fr, "tap_window", "tap-room", L / 2, 2.55, [("script", "Beer", 0, 0.0, 0.24, "yellowtail", "gold"), ("oval", 0.02, 0.09, 0.42, 0.22, "ruby")], -1.15)
    bl.place("tap_room", "King's Palace Tap Room, 168 Beale", "Beer bar with music in the middle of the block, under a mug of glass tubes.", top=S["top"])


def strange_cargo(bl):
    """An old front with nothing but a gallery behind its upper windows; the shop itself is one storey high."""
    S = SITE["strange_cargo"]
    wall, cream, black = S["wall"], S["trim"], (34, 34, 38)
    y = S["pavement"]
    bl.ground(y)
    fr = Front.of(bl, "strange_cargo")
    L = fr.length
    b, f = bl.m, bl.f
    xs = 1.6 + (L - 3.2) / 3 * np.arange(4)
    holes = [arched(x, 1.7, 4.85, 7.95, 0.85) for x in xs]
    fr.weather(S["top"], [*holes, rect(0.4, -2, L - 0.4, 3.7)], wall)
    fr.shops(4.2, [], [(0.4, L - 0.4)], 3.7, wall, depth=0.55, worn=0)
    fr.wall(4.2, S["top"], holes, 0.55, color=wall, mat=BRICK, reveal={"color": cream, "mat": STONE})
    back = Front(bl, fr.c - fr.o * 0.55 + bl.origin, fr.a - fr.o * 0.55 + bl.origin, y)
    back.wall(3.7, S["top"], [rect(L - h.bounds[2], h.bounds[1], L - h.bounds[0], h.bounds[3] - 0.1) for h in holes], 0.0, color=(150, 96, 78), mat=BRICK)
    fr.box(b, 0, L, S["top"], S["top"] + 0.06, -0.55, 0.0, color=(150, 146, 138), mat=STONE, skip=())
    for x in xs:
        fr.box(b, x - 0.95, x + 0.95, 4.71, 4.85, -0.02, 0.08, color=cream, mat=STONE, skip=())
        rail = {"color": (188, 164, 128), "mat": PAINT}
        for h in (4.98, 5.78):
            fr.beam(f, (x - 0.85, h, -0.44), (x + 0.85, h, -0.44), 0.035, 0.035, **rail)
        for s in np.linspace(x - 0.78, x + 0.78, 13):
            fr.beam(f, (s, 4.98, -0.44), (s, 5.78, -0.44), 0.018, 0.018, **rail)
    for x in np.linspace(0, L - 0.5, 5):
        fr.box(b, x, x + 0.5, 3.7, 8.3, 0, 0.1, color=wall, mat=BRICK)
        fr.box(f, x + 0.08, x + 0.42, 7.2, 8.1, 0.1, 0.13, color=cream, mat=STONE)
    fr.moulding(b, [(0, 0), (0.12, 0.05), (0.18, 0.25), (0.4, 0.4), (0.55, 0.62), (0.55, 0.8), (0, 0.9)], 8.35, color=(186, 146, 92), mat=PAINT)
    fr.dentils(8.5, 0.24, 0.3, 0.14, 0.34, color=(196, 160, 108), mat=PAINT)
    shopfront(fr, 0.4, L - 0.4, 3.7, [("C", 0.26), ("W", 2.0), ("C", 0.26), ("W", 2.0), ("DD", 2.1), ("W", 2.0), ("C", 0.26), ("W", 2.0), ("C", 0.26)], "strange-cargo", "shop", black, glass=(0.6, 2.6), column="spiral", col_color=(48, 96, 160), accent=(60, 130, 190), fascia=(3.7, 0.55, 0.16, black))
    for k in range(9):
        fr.sheet(f, sw.disc(0.9 + (L - 1.8) * k / 8, 3.97, 0.13, 10), 0.175, color=(190, 150, 80), mat=PAINT)
    fr.text(f, L * 0.3, 3.86, "STRANGE CARGO", 0.24, "anton", out=0.165, depth=0.01, color=(226, 224, 214), mat=PAINT)
    fr.text(f, L * 0.74, 3.86, "GIFTS & TEES", 0.24, "anton", out=0.165, depth=0.01, color=(226, 224, 214), mat=PAINT)
    # The gallery: floor and metal roof, open to the north; then the low shop
    ring = arch.ccw(bl.rel(S["ring"]))
    arch.slab(b, ring, y + 4.4, y + 4.5, bottom=True, color=(160, 156, 148), mat=CONCRETE)
    arch.slab(b, ring, y + 9.05, y + 9.15, bottom=True, color=(150, 160, 168), mat=METAL)
    for s in np.linspace(0.15, L - 0.15, 4):
        fr.box(b, s - 0.09, s + 0.09, 4.5, 9.05, -2.85, -2.67, color=(120, 112, 100), mat=WOOD, skip=())
    low = [(697.53, -577.5), (707.44, -580.5), (710.01, -573.03), (699.94, -569.98)]
    mass(bl, "strange_cargo", 4.5, 4.75, wall, ring=low, skip={0})
    q = np.array([703.0, -577.0]) - bl.origin
    b.box((q[0], y + 5.1, -q[1]), (2.2, 1.1, 1.6), yaw=fr.yaw, color=(168, 170, 168), mat=PAINT)
    sw.strange_cargo(fr)
    se.window_neon(fr, "cargo_open", "strange-cargo", 2.0, 1.9, [("outline", "OPEN", 0, 0.0, 0.22, "archivo-black", "red"), ("oval", 0, 0.11, 0.55, 0.27, "blue")], -0.21)
    whole = [(706.45, -583.35), low[1], low[2], low[3], low[0], (696.7, -580.06)]
    bl.plans.append(low)
    bl.place("strange_cargo", "Strange Cargo, 172 Beale", "Gift shop of one storey: behind the old upper windows lies nothing but a gallery three metres deep.", ring=whole, top=S["top"])


def blues_hall(bl):
    S = SITE["blues_hall"]
    wall, green = S["wall"], S["trim"]
    mass(bl, "blues_hall", S["roof"], S["top"], wall, coping=(150, 120, 100))
    rooftop(bl, "blues_hall", S["roof"], 31)
    fr = Front.of(bl, "blues_hall")
    L = fr.length
    b = bl.m
    up = row(fr, 1.3 + (L - 2.6) / 6 * np.arange(7), 5.3, 1.15, 2.7, frame=green, sill=0.12, hood="flat", trim=(190, 178, 156), lights=(1, 1))
    fr.shops(S["top"], up, [(0.4, L - 0.4)], 4.3, wall)
    fr.moulding(b, [(0, 0), (0.1, 0.04), (0.16, 0.24), (0.42, 0.42), (0.52, 0.6), (0.52, 0.74), (0, 0.82)], 9.35, color=(186, 146, 92), mat=PAINT)
    fr.dentils(9.45, 0.24, 0.28, 0.14, 0.4, color=(196, 160, 108), mat=PAINT)
    fr.band(4.85, 0.16, 0.07, color=(190, 178, 156), mat=STONE)
    m = L * 0.55
    shopfront(fr, 0.4, m, 4.3, [("C", 0.22), ("O", 2.4), ("C", 0.22), ("DD", 2.2), ("C", 0.22), ("O", 2.4), ("C", 0.22)], "blues-hall", "stage", green, glass=(0.95, 2.5), transom_glass=(150, 196, 180))
    shopfront(fr, m, L - 0.4, 4.3, [("W", 2.0), ("D", 1.7), ("W", 2.0), ("C", 0.22), ("W", 2.0), ("C", 0.22)], "rum-boogie-cafe", "bar", green, glass=(0.75, 2.7))
    awning(fr, 0.3, m, 3.45, out=1.45, drop=0.7, colors=((50, 142, 112),), stripe=0.36, valance=0.3)
    awning(fr, m, L, 3.45, out=1.45, drop=0.7, colors=((44, 112, 80), (178, 56, 60)), stripe=0.36, valance=0.3)
    for x in (2.2, 5.0, 7.8):
        gooseneck(fr, x, 4.75, out=0.95, color=(216, 216, 208))
    speaker(fr, 5.2, 5.1)
    flagstaff(fr, 3.2, 5.2)
    flagstaff(fr, L - 4.0, 5.2)
    sw.blues_hall(fr)
    se.window_neon(fr, "hall_drinks", "blues-hall", 2.0, 2.2, [("script", "DRINKS TO GO", 0, 0.0, 0.2, "league-gothic", "red"), ("box", -0.62, -0.09, 0.62, 0.29, "red")], -0.4)
    bl.place("blues_hall", "Rum Boogie's Blues Hall, 174 Beale", "Long narrow room with a stage at the back, kept as a juke joint next to the Rum Boogie Cafe.", top=S["top"])


def rum_boogie(bl):
    """The Bensieck building at the corner of B.B. King Boulevard."""
    S = SITE["rum_boogie"]
    wall, green, stone = S["wall"], S["trim"], (206, 198, 178)
    mass(bl, "rum_boogie", S["roof"], S["top"], wall, skip={1, 2, 3, 4}, coping=stone)
    rooftop(bl, "rum_boogie", S["roof"], 41)
    b, f = bl.m, bl.f
    fr, cut, e1, e2 = (Front.of(bl, "rum_boogie", k) for k in (1, 2, 3, 4))
    kw = {"frame": green, "sill": 0.1, "trim": stone, "depth": 0.16, "blinds": 0.6}
    wins = {fr: [sash(fr, 2.0, 4.65, 2.4, 2.0, pair=2, **kw), sash(fr, 5.4, 4.65, 2.4, 2.0, pair=2, seed=0.4, **kw)], cut: [sash(cut, cut.length / 2, 4.65, 1.1, 2.0, **kw)],
            e1: [sash(e1, 2.6, 4.65, 3.2, 2.0, pair=3, **kw), sash(e1, 6.7, 4.65, 2.2, 2.0, pair=2, seed=0.4, **kw)], e2: [sash(e2, x, 4.65, 2.2, 2.0, pair=2, seed=0.11 + 0.29 * k, **kw) for k, x in enumerate((2.0, 6.0, 10.0))]}
    spans = {fr: [(0.5, 6.6)], cut: [(0.45, 1.75)], e1: [(1.2, 4.2)], e2: [(1.6, 3.4)]}
    for g in (fr, cut, e1, e2):
        g.shops(S["top"] - (0 if g is not e2 else 0.5), wins[g], spans[g], 3.0, wall)
        for y, h, o in ((4.45, 0.2, 0.06), (6.75, 0.14, 0.05), (S["top"] - 0.22, 0.22, 0.1)):
            g.band(y, h, o, color=stone, mat=STONE)
        g.box(b, 0, g.length, S["top"] - 1.15, S["top"] - 1.02, 0, 0.05, color=wall, mat=BRICK)
        g.box(b, 0, g.length, -0.4, 0.5, 0, 0.05, color=(150, 140, 120), mat=CONCRETE)
    cut.box(b, 0.15, cut.length - 0.15, 7.6, 8.15, 0, 0.05, color=stone, mat=STONE)
    cut.text(f, cut.length / 2, 7.76, "BENSIECK", 0.24, "cinzel", out=0.05, depth=0.006, color=(140, 126, 106), mat=STONE)
    e1.box(f, 2.1, 3.1, 7.7, 8.0, 0, 0.02, color=stone, mat=STONE)
    shopfront(fr, 0.5, 6.6, 3.0, [("O", 2.2), ("P", 0.3), ("D", 1.5), ("P", 0.3), ("W", 1.9)], "rum-boogie-cafe", "stage", green, glass=(0.8, 2.6), transom=False)
    door(cut, 0.45, 1.75, 2.5, -0.15, (36, 60, 52), place="rum-boogie-cafe", look="stage")
    cut.sheet(b, rect(0.45, 2.5, 1.75, 3.0), -0.14, color=green, mat=PAINT)
    shopfront(e1, 1.2, 4.2, 3.0, [("W", 1.0)], "rum-boogie-cafe", "stage", green, glass=(0.75, 2.7), transom=False)
    door(e2, 1.6, 3.4, 2.5, -0.15, (36, 60, 52), leaves=2, place="rum-boogie-cafe", look="stage")
    for s in (0.62, 4.75):
        e1.box(f, s - 0.28, s + 0.28, 1.0, 2.3, 0, 0.08, color=(120, 84, 52), mat=WOOD)
        e1.box(f, s - 0.22, s + 0.22, 1.08, 2.22, 0.08, 0.085, color=(226, 220, 202), mat=PAINT)
    # The awning goes round the corner in one sweep
    kw = {"colors": ((52, 124, 92), (178, 56, 64)), "stripe": 0.42, "valance": 0.3, "drop": 1.15}
    awning(fr, 0.0, fr.length + 0.42, 4.35, out=1.5, ends=False, **kw)
    awning(cut, -0.42, cut.length + 0.42, 4.35, out=1.5, ends=False, **kw)
    awning(e1, -0.42, e1.length, 4.35, out=1.5, **kw)
    cut.text(f, cut.length / 2, 2.98, "182", 0.2, "alfa-slab-one", out=1.52, depth=0.008, color=WHITE, mat=PAINT)
    speaker(cut, 0.4, 4.15)
    sw.rum_boogie(fr)
    sw.drum(e1)
    # Round neon in the side window
    se.window_neon(e1, "rum_window", "rum-boogie-cafe", 2.7, 1.75, [("outline", "RUM", 0, 0.24, 0.24, "anton", "red"), ("outline", "BOOGIE", 0, -0.09, 0.24, "anton", "red"), ("outline", "CAFE", 0, -0.42, 0.24, "anton", "red"), ("oval", 0, 0.04, 0.68, 0.68, "blue"),
        *[("line", [(0.74 * np.cos(a), 0.04 + 0.74 * np.sin(a)), (0.86 * np.cos(a), 0.04 + 0.86 * np.sin(a))], "blue") for a in np.linspace(0, 2 * np.pi, 25)[:-1]]], -0.2)
    # Letters in the panes upstairs
    items = [("outline", ch, 0.0 + 1.07 * (k % 3), 0.0, 0.42, "alfa-slab-one", ("red", "white")[k % 2]) for k, ch in enumerate("RUM")]
    se.window_neon(e1, "rum_panes", "rum-boogie-cafe", 1.53, 5.25, items, -0.12)
    items = [("outline", ch, 1.1 * k, 0.0, 0.42, "alfa-slab-one", ("white", "red")[k % 2]) for k, ch in enumerate("BO")]
    se.window_neon(e1, "rum_panes2", "rum-boogie-cafe", 6.15, 5.25, items, -0.12)
    bl.place("rum_boogie", "Bensieck building, Rum Boogie Cafe", "Corner house with the name Bensieck in stone. Guitars given by the players hang inside the Rum Boogie Cafe, open since 1985.", top=S["top"])


def build(bl):
    for part in (terrace, lansky, cafe, n140, lerner, club152, watson, west_patio, kings_palace, absinthe, tap_room, strange_cargo, blues_hall, rum_boogie):
        t = [sum(len(i) for i in b.i) for b in (bl.m, bl.f)]
        part(bl)
        u = [sum(len(i) for i in b.i) for b in (bl.m, bl.f)]
        print(f"  {part.__name__:<14} {u[0] - t[0]:>7} main {u[1] - t[1]:>7} fine")
