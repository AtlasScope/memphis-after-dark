"""Elvis Presley's Memphis, the visitors' quarter of 2017 west of the boulevard: ticket hall, soundstage, museums, restaurants.

Outlines follow OpenStreetMap (2026), set to the walls and roof heights of the lidar of 2017; paving, canopies and parasols are
those of the aerial photograph of June 2025, the ticket hall's front from a photograph. The other fronts, their colours and the
lettering of the signs are reconstructed: only the names on them are known. The exhibition hall in the west is younger than
the survey, its height is estimated.
"""
from .jets import bolt
from .kit import *  # noqa: F403

PANEL = dict(color=(176, 176, 172), mat=CLADDING)
TRIM = dict(color=(204, 204, 200), mat=PAINT)
NAVY = dict(color=(17, 30, 66), mat=PAINT)
DARK_ = dict(color=(62, 64, 70), mat=CLADDING)
GOLD = dict(color=(176, 134, 58), mat=PAINT)
WHITE_ = dict(color=(210, 210, 206), mat=PAINT)
ROOF = dict(color=(186, 186, 182), mat=MATTE)
CLOTH = dict(color=(22, 40, 92), mat=MATTE)
ROAD = dict(color=(34, 36, 42), mat=MATTE)
PAVE = dict(color=(142, 132, 116), mat=CONCRETE)
STORE = dict(frame=(170, 172, 172), glass=(26, 30, 34), shop=True, use=SHOP, level=0.0115, cool=0.3)
Y = 23.05

SOUND = [(2883.0, -10923.4), (2883.0, -10961.1), (2920.0, -10961.1), (2920.0, -10964.7), (2944.9, -10964.7), (2944.9, -10923.4)]
SHOPS = [(2944.9, -10923.4), (2944.9, -10961.0), (2949.3, -10961.0), (2957.4, -10953.0), (2957.4, -10948.8), (2966.1, -10948.6), (2966.1, -10923.4)]
SMOKE = [(2989.4, -10923.4), (2989.4, -10949.2), (2998.2, -10949.2), (2998.2, -10952.8), (3006.8, -10961.3), (3024.0, -10961.3), (3024.0, -10923.4)]
EXHIBIT = [(2882.8, -11039.6), (2916.8, -11036.1), (2920.2, -11036.1), (2920.2, -10961.1), (2882.8, -10961.1)]
CAREER = [(2833.8, -11101.9), (2920.2, -11101.9), (2920.2, -11052.2), (2929.0, -11052.2), (2929.0, -11036.1), (2916.8, -11036.1), (2916.8, -11039.4), (2833.8, -11039.4)]
MIDDLE = [(2920.2, -11089.5), (2998.3, -11089.5), (2998.3, -11052.2), (2920.2, -11052.2)]
MOTORS = [(2998.3, -11102.1), (3036.0, -11102.1), (3036.0, -11052.0), (2998.3, -11052.0)]
CORNER = [(3010.8, -11047.9), (3043.5, -11036.0), (3052.4, -11060.3), (3038.2, -11065.5), (3036.0, -11065.5), (3036.0, -11052.0), (3010.8, -11052.0)]
TICKETS = [(2943.4, -11016.2), (2943.4, -10984.2), (2962.1, -10984.2), (2962.1, -10976.7), (2993.4, -10976.7), (2993.4, -10984.2), (3002.6, -10984.2), (3002.6, -11016.2), (2993.4, -11016.2), (2993.4, -11034.5), (2962.1, -11034.5), (2962.1, -11016.2)]
SHELTER = [(3010.0, -10975.0), (3026.0, -10975.0), (3025.8, -11016.3), (3034.3, -11039.3), (3019.1, -11044.8), (3009.6, -11017.1)]
HALL = [(2722.4, -11012.8), (2722.4, -10902.6), (2790.6, -10902.6), (2790.6, -11012.8)]

UNITS = {"SHOPS": [(2955.0, -10929.0), (2955.0, -10941.0), (2951.0, -10950.0)], "SMOKE": [(3015.3, -10929.2), (2997.5, -10935.3), (3017.0, -10937.7), (3006.5, -10940.8), (3015.0, -10940.8), (3015.0, -10950.3)],
         "EXHIBIT": [(e, n) for e in (2889.6, 2901.9, 2912.7) for n in (-10976.5, -11000.8, -11021.9)], "CAREER": [(e, n) for e in (2845.0, 2860.4, 2876.1, 2909.6) for n in (-11052.0, -11069.2, -11088.8)] + [(2893.5, -11056.7), (2893.5, -11081.5)],
         "MIDDLE": [(e, n) for e in (2934.6, 2958.9, 2983.4) for n in (-11058.8, -11071.2, -11081.2)], "MOTORS": [(3013.4, -11059.6), (3026.9, -11062.7), (3014.2, -11068.5), (3026.9, -11068.5), (3003.8, -11090.0), (3016.5, -11090.0), (3026.9, -11090.0)],
         "TICKETS": [(2966.6, -10998.3), (2978.9, -10998.6), (2989.8, -10998.6), (2966.6, -11010.0), (2973.0, -11009.8), (2989.9, -11011.7)],
         "HALL": [(e, n) for e in (2735.0, 2757.0, 2778.0) for n in (-10915.0, -10943.0, -10972.0, -11000.0)]}


def hall(S, ring, roof, top, units=(), look=PANEL, skip=(), plinth=True):
    """Metal hall: panelled walls on a dark plinth, parapet with a white cap, white roof with its machines. Returns its sides."""
    r = ccw(S.local(ring))
    F = S.faces(r, Y)
    for i, f in enumerate(F):
        if i in skip:
            continue
        f.wall(0, f.L, -1.6, top, **look)
        if plinth:
            f.blocks([(0, f.L, -1.6, 0.9)], 0.05, 0.0, faces="flrt", color=(98, 98, 96), mat=CONCRETE)
        f.run([(0, 0), (0.09, 0), (0.09, 0.32), (0, 0.32)], top - 0.3, **TRIM)
    deck(S.main, r, Y + roof, Y + top, 0.3, ROOF, PANEL, TRIM)
    for e, n in S.local(units):
        S.main.box(up((e, n), Y + roof + 0.75), (2.3, 1.1, 1.5), color=(150, 152, 152), mat=METAL)
        S.main.box(up((e, n), Y + roof + 0.12), (2.7, 0.24, 1.9), color=(120, 120, 118), mat=METAL)
    return F


def awn(S, u0, u1, F, y, out=2.2, rise=0.75, posts=True):
    """Blue barrel canopy over a door: F has its u along the wall, v out of it."""
    vault(S.main, F, u0, u1, out / 2, y, y, rise, 7, (True, True), 0.3, **CLOTH)
    if posts:
        for u in (u0 + 0.1, u1 - 0.1):
            for v in (-out / 2 + 0.05, out / 2 - 0.05):
                S.main.beam(up(F(u, v), Y - 0.3), up(F(u, v), y), 0.1, 0.1, up=(1, 0, 0), **NAVY)


def poster(S, f, s, w, h0, h1, color, out=1.5):
    """Tall frame like a cinema's display standing before a wall, with a lit panel that shows no real picture."""
    f.blocks([(s - w / 2, s - w / 2 + 0.3, 0, h1), (s + w / 2 - 0.3, s + w / 2, 0, h1), (s - w / 2, s + w / 2, h1 - 0.5, h1), (s - w / 2, s + w / 2, h0 - 0.35, h0)], out, out - 0.45, faces="flrtb", **NAVY)
    f.blocks([(s - w / 2 + 0.3, s + w / 2 - 0.3, h0, h1 - 0.5)], out - 0.15, out - 0.35, faces="f", color=color, mat=PAINT, light=0.05, prog=WITH_LAMPS)
    m, k = (h0 + h1 - 0.5) / 2, min(w * 0.55, (h1 - h0) * 0.3)
    panel = shapely.box(s - w / 2 + 0.55, h0 + 0.25, s + w / 2 - 0.55, h1 - 0.75)
    for g in (shapely.affinity.translate(bolt(k), s - 0.03 * k, m - 0.35 * k), panel.difference(panel.buffer(-0.07, join_style="mitre"))):
        f.sheet(g, out - 0.14, fine=True, color=(196, 160, 86), mat=PAINT, light=0.08, prog=WITH_LAMPS)
    n = max(3, int((w - 0.3) / 0.45))
    f.blocks([(x - 0.05, x + 0.05, h, h + 0.1) for x in np.linspace(s - w / 2 + 0.2, s + w / 2 - 0.2, n) for h in (h1 - 0.3, h0 - 0.22)], out + 0.04, out, faces="f", fine=True, color=(255, 226, 180), mat=LAMP, light=2.0, prog=WITH_LAMPS)


def doors(f, s, w, h, cols=4, bar=0.07, fine=False, **more):
    """Glazed entrance with white bars."""
    f.blocks([(s - w / 2 - 0.12, s - w / 2, 0, h + 0.12), (s + w / 2, s + w / 2 + 0.12, 0, h + 0.12), (s - w / 2, s + w / 2, h, h + 0.12)], 0.12, 0.0, faces="flrtb", **WHITE_)
    f.pane(s - w / 2, s + w / 2, 0.05, h, 0.05, (cols, 1), bar=bar, **(STORE | more))
    f.blocks([(s - w / 2, s + w / 2, 2.25, 2.35)], 0.09, 0.05, faces="ftb", **WHITE_)


def tickets(S):
    """The hall in the middle; its north front greets those who come from the car park."""
    b, d = S.main, S.fine
    S.on(Y)
    middle = [(2962.1, -11016.2), (2962.1, -10984.2), (2993.4, -10984.2), (2993.4, -11016.2)]
    west = [(2943.4, -11016.2), (2943.4, -10984.2), (2962.1, -10984.2), (2962.1, -11016.2)]
    east = [(2993.4, -11016.2), (2993.4, -10984.2), (3002.6, -10984.2), (3002.6, -11016.2)]
    south = [(2962.1, -11034.5), (2962.1, -11016.2), (2993.4, -11016.2), (2993.4, -11034.5)]
    hall(S, middle, 6.6, 9.0, UNITS["TICKETS"])
    W = hall(S, west, 6.6, 7.95)
    hall(S, east, 6.7, 7.95)
    diner = hall(S, south, 6.95, 7.95)
    # North front: navy fascia over a deep porch with seven white posts.
    f = S.face(*S.local([(2993.4, -10976.7), (2962.1, -10976.7)]), Y)
    L = f.L
    f.blocks([(0, L, 4.05, 6.15)], 0.0, -7.5, faces="flrt", **NAVY)
    f.blocks([(0, L, 4.05, 6.15)], 0.0, -7.5, faces="b", color=(150, 152, 156), mat=PAINT, ao=0.6)
    f.blocks([(0, 1.3, -1.5, 4.05), (L - 1.3, L, -1.5, 4.05)], -0.05, -7.5, faces="flr", **NAVY)
    S_ = [2.4 + (L - 4.8) * k / 6 for k in range(7)]
    for s in S_:
        post(b, f.plan(s, -1.0), Y - 0.5, Y + 4.05, 0.14, 12, **WHITE_)
    g = f.sub(1.3, L - 1.3, -7.4)
    m = g.L / 2
    g.wall(0, g.L, -0.5, 4.05, color=(54, 56, 62), mat=CLADDING)
    g.blocks([(0, m - 6.2, -0.5, 1.05), (m + 6.2, g.L, -0.5, 1.05)], 0.06, 0.0, faces="ft", color=(92, 92, 92), mat=CONCRETE)
    g.pane(m - 6.0, m + 6.0, 0.05, 3.1, 0.04, (12, 3), bar=0.08, **(STORE | dict(frame=(206, 208, 208), level=0.014)))
    for s in (m - 1.55, m + 1.55):
        g.blocks([(s - 1.0, s - 0.9, 0, 2.2), (s + 0.9, s + 1.0, 0, 2.2), (s - 0.05, s + 0.05, 0, 2.2), (s - 1.0, s + 1.0, 2.1, 2.22), (s - 1.0, s + 1.0, 0, 0.25)], 0.1, 0.04, faces="flrtb", fine=True, **WHITE_)
    g.blocks([(m - 6.4, m + 6.4, 3.15, 3.85)], 0.1, 0.0, faces="flrtb", color=(150, 150, 148), mat=PAINT)
    g.blocks([(m - 2.35, m + 2.35, 3.08, 3.92)], 0.5, 0.1, faces="flrtb", color=(196, 196, 192), mat=PAINT, light=0.02, prog=WITH_LAMPS)
    g.text("TICKETING", m, 3.27, 0.5, 0.53, "jost", weight=700, spacing=0.03, depth=0.03, color=(20, 34, 76), mat=PAINT)
    for s in (m - 11.2, m - 8.6, m + 8.6, m + 11.2):
        g.blocks([(s - 1.1, s + 1.1, 0.42, 0.5), (s - 1.0, s - 0.92, 0, 0.42), (s + 0.92, s + 1.0, 0, 0.42), (s - 1.1, s + 1.1, 0.62, 0.95)], 0.6, 0.15, faces="flrtb", fine=True, color=(28, 28, 30), mat=PAINT)
    for k in range(3):
        f.blocks([(s - 0.12, s + 0.12, 4.02, 4.04) for s in S_], -2.0 - 2.4 * k, -2.24 - 2.4 * k, faces="b", fine=True, color=(255, 232, 200), mat=LAMP, light=4.0, prog=WITH_LAMPS)
    gold = GOLD | dict(depth=0.14, light=0.02, prog=WITH_LAMPS)
    f.text("WELCOME TO", 2.3, 4.72, 0.98, 0.12, "jost", weight=700, spacing=0.17, align="left", **gold)
    f.text("Graceland", 14.7, 4.62, 1.55, 0.16, "leckerli-one", align="left", curve=2, **(gold | dict(depth=0.18)))
    for s in (-2.2, L + 2.2):  # masts with banners
        p = f.plan(s, 1.5)
        post(b, p, Y - 0.3, Y + 4.4, 0.06, 8, color=(120, 122, 122), mat=METAL)
        h = f.sub(s, s + 1.0, 1.5)
        h.blocks([(0.1, 0.72, 2.7, 4.2)], 0.02, -0.02, faces="fr", fine=True, color=(92, 44, 98) if s > 0 else (30, 52, 110), mat=MATTE)
        S.face(h.plan(1.0), h.plan(0.0), Y).blocks([(0.28, 0.9, 2.7, 4.2)], 0.02, -0.02, faces="f", fine=True, color=(92, 44, 98) if s > 0 else (30, 52, 110), mat=MATTE)
        d.beam(up(p, Y + 4.25), up(h.plan(0.78), Y + 4.25), 0.04, 0.04, color=(120, 122, 122), mat=METAL)
    # Diner in the south wing: street door under a white canopy, terrace with parasols on its east side.
    order = {tuple(np.round(q.o).astype(int)): q for q in diner}
    s_, e_ = order[(0, -1)], order[(1, 0)]
    m = s_.L / 2
    s_.blocks([(m - 7.0, m + 7.0, 3.1, 3.5)], 2.4, 0.0, faces="flrtb", **WHITE_)
    s_.blocks([(m + x - 0.07, m + x + 0.07, -0.4, 3.1) for x in (-6.8, -2.3, 2.3, 6.8)], 2.3, 2.16, faces="flrb", **WHITE_)
    doors(s_, m, 7.6, 2.95, 5)
    s_.text("Gladys' Diner", m, 4.55, 1.35, 0.1, "pacifico", wide=13.0, curve=2, depth=0.12, color=(196, 52, 60), mat=PAINT, light=0.35, prog=WITH_LAMPS)
    s_.blocks([(m - 7.4, m + 7.4, 6.45, 6.55), (m - 7.4, m + 7.4, 3.95, 4.05)], 0.12, 0.0, faces="ftb", color=(235, 180, 170), mat=LAMP, light=1.4, prog=WITH_LAMPS)
    for x in (m - 11.4, m + 11.4):
        s_.pane(x - 2.4, x + 2.4, 0.9, 2.9, 0.05, (3, 1), bar=0.07, **STORE)
    e_.pane(1.6, e_.L - 1.6, 0.3, 3.0, 0.05, (7, 1), bar=0.08, **STORE)
    e_.blocks([(1.0, e_.L - 1.0, 3.15, 3.4)], 1.6, 0.0, faces="flrtb", **CLOTH)
    # Gift shop door on the west side, passage to the shelter on the east.
    w_ = [q for q in W if q.o[0] < -0.9][0]
    doors(w_, w_.L * 0.5, 5.0, 2.95, 4)
    awn(S, -3.2, 3.2, S.frame(*np.add(w_.plan(w_.L * 0.5, 1.2), S.origin), 90), Y + 3.1, 2.4)
    p = S.local([(3002.6, -11007.6), (3009.9, -11007.6), (3009.9, -10994.3), (3002.6, -10994.3)])
    prism(b, p, Y + 4.1, Y + 4.6, bottom=True, **TRIM)
    S.place("graceland-tickets", "Elvis Presley's Memphis", "Visitors' quarter of Graceland, opened in March 2017: museums, restaurants and a soundstage around a paved street.", S.local(TICKETS), Y, Y + 9.0)


def shelter(S):
    """Open roof where the shuttle buses to the house leave."""
    b, d = S.main, S.fine
    r = ccw(S.local(SHELTER))
    prism(b, r, Y + 5.2, Y + 5.75, bottom=True, **WHITE_)
    F = S.faces(r, Y)
    for f in F:
        f.run([(0, 0), (0.07, 0), (0.07, 0.5), (0, 0.5)], 5.35, color=(24, 40, 84), mat=PAINT)
    mid = np.array([(3018.0, -10975.0), (3017.7, -11016.7), (3026.7, -11042.0)]) - S.origin
    for a, c, n in ((mid[0], mid[1], 6), (mid[1], mid[2], 4)):
        t = (c - a) / np.hypot(*(c - a))
        o = np.array([-t[1], t[0]])
        for k in range(n):
            p = a + (c - a) * (k + 0.5) / n
            for s in (-6.6, 6.6):
                b.beam(up(p + o * s, Y - 0.6), up(p + o * s, Y + 5.2), 0.3, 0.3, up=(1, 0, 0), **WHITE_)
            for s in (-3.4, 0, 3.4):
                d.box(up(p + o * s, Y + 5.17), (1.2, 0.05, 0.16), color=(255, 240, 220), mat=LAMP, light=3.0, prog=WITH_LAMPS)
            d.box(up(p, Y + 0.45), (0.45, 0.06, 3.0), yaw=float(np.arctan2(t[0], t[1])), color=(40, 42, 44), mat=PAINT)
    S.place("graceland-shuttle", "Shuttle to the house", "From this shelter small buses cross the boulevard to Elvis Presley's house.", r, Y, Y + 5.8)


def fronts(S):
    """Soundstage, smokehouse, museums and the hall in the west."""
    b, d = S.main, S.fine
    S.on(Y)
    side = lambda F, o, k=0: sorted([f for f in F if np.dot(f.o, o) > 0.9], key=lambda f: -f.L)[k]
    lit = dict(mat=PAINT, light=0.12, prog=WITH_LAMPS)
    # Soundstage, a tall box without windows; its door is in the south wall.
    F = hall(S, SOUND, 11.35, 11.8)
    s = side(F, (0, -1))
    x = float(np.dot(np.array(S.local([(2930.8, -10964.8)])[0]) - s.a, s.t))
    s.blocks([(x - 7.6, x + 7.6, 3.4, 11.0)], 0.35, 0.0, faces="flrtb", **NAVY)
    s.text("GRACELAND", x, 8.1, 1.45, 0.4, "jost", weight=700, spacing=0.12, wide=13.6, depth=0.12, color=(214, 214, 208), **lit)
    s.text("SOUNDSTAGE", x, 5.6, 1.45, 0.4, "jost", weight=700, spacing=0.12, wide=13.6, depth=0.12, color=(214, 214, 208), **lit)
    doors(s, x, 9.6, 3.0, 6)
    s.blocks([(x - 5.4, x + 5.4, 3.15, 3.4)], 2.6, 0.0, faces="flrtb", **TRIM)
    n_ = side(F, (0, 1))
    n_.blocks([(q - 0.12, q + 0.12, 0.9, 11.4) for q in np.arange(7.8, n_.L - 2, 7.85)], 0.05, 0.0, faces="flr", color=(158, 158, 154), mat=PAINT)
    S.place("graceland-soundstage", "Graceland Soundstage", "Concert hall of the visitors' quarter, opened in 2017.", S.local(SOUND), Y, Y + 11.8)
    # Shops beside the walk with their row of tall displays.
    F = hall(S, SHOPS, 6.1, 7.0, UNITS["SHOPS"])
    e = side(F, (1, 0))
    for k, c in enumerate(((66, 34, 92), (24, 44, 104), (22, 30, 60), (84, 30, 78))):
        poster(S, e, e.L * (0.14 + 0.24 * k), 4.4, 1.0, 8.2 if k % 2 else 7.6, c)
    for k in range(3):
        e.pane(e.L * (0.26 + 0.24 * k) - 1.0, e.L * (0.26 + 0.24 * k) + 1.0, 0.1, 2.8, 0.05, (2, 1), bar=0.07, **STORE)
    g = side(F, (0.7, -0.7))
    doors(g, g.L / 2, 6.4, 2.9, 5)
    g.blocks([(0.6, g.L - 0.6, 3.1, 3.4)], 1.6, 0.0, faces="flrtb", **TRIM)
    g.text("GIFTS", g.L / 2, 4.2, 1.1, 0.08, "jost", weight=700, spacing=0.2, depth=0.1, color=(24, 40, 84), **(lit | dict(light=0.02)))
    S.clear(S.local(SHOPS))
    # Smokehouse.
    F = hall(S, SMOKE, 6.1, 7.0, UNITS["SMOKE"])
    g = side(F, (-0.7, -0.7))
    doors(g, g.L / 2, 7.0, 2.9, 5)
    g.blocks([(0.4, g.L - 0.4, 3.1, 3.4)], 1.6, 0.0, faces="flrtb", **TRIM)
    g.text("VERNON'S", g.L / 2, 5.2, 0.95, 0.08, "rokkitt", weight=700, spacing=0.08, wide=9.6, depth=0.1, color=(120, 36, 28), **lit)
    g.text("SMOKEHOUSE", g.L / 2, 3.95, 0.95, 0.08, "rokkitt", weight=700, spacing=0.08, wide=9.6, depth=0.1, color=(120, 36, 28), **lit)
    w = side(F, (-1, 0))
    for k, c in enumerate(((28, 46, 100), (92, 34, 38), (28, 46, 100))):
        poster(S, w, w.L * (0.2 + 0.3 * k), 4.0, 1.0, 7.4, c, 1.2)
    awn(S, 0.0, 7.2, S.frame(2989.2, -10951.0, 0), Y + 3.0, 3.4, 1.0)
    e = side(F, (1, 0))
    e.pane(1.5, 13.0, 0.6, 2.9, 0.05, (6, 1), bar=0.08, **STORE)
    e.blocks([(14.5, 17.0, 0, 2.6)], 0.06, 0.0, faces="flrt", color=(70, 74, 80), mat=PAINT)
    S.place("vernons-smokehouse", "Vernon's Smokehouse", "Barbecue restaurant of the visitors' quarter, named after Elvis Presley's father.", S.local(SMOKE), Y, Y + 7.0)
    # Exhibition building along the inner street.
    F = hall(S, EXHIBIT, 6.05, 6.9, UNITS["EXHIBIT"])
    e = side(F, (1, 0))
    for k in range(8):
        x = e.L * (k + 0.5) / 8
        if k in (2, 5):
            doors(e, x, 4.6, 2.9, 4)
            e.blocks([(x - 3.0, x + 3.0, 3.1, 3.4)], 1.8, 0.0, faces="flrtb", **CLOTH)
        else:
            c = ((24, 44, 104), (118, 88, 38), (84, 30, 78), (150, 150, 148))[k % 4]
            e.blocks([(x - 2.6, x + 2.6, 1.3, 5.6)], 0.14, 0.0, faces="flrtb", color=c, mat=PAINT)
            e.blocks([(x - 2.75, x + 2.75, 1.15, 1.3), (x - 2.75, x + 2.75, 5.6, 5.75), (x - 2.75, x - 2.6, 1.15, 5.75), (x + 2.6, x + 2.75, 1.15, 5.75)], 0.2, 0.0, faces="flrtb", fine=True, **NAVY)
    S.clear(S.local(EXHIBIT))
    # Career museum: its tall corner closes the view down the street.
    F = hall(S, CAREER, 11.0, 11.5, UNITS["CAREER"])
    e = side(F, (1, 0), 1)
    m = e.L / 2
    e.blocks([(0.5, e.L - 0.5, 3.6, 11.0)], 0.4, 0.0, faces="flrtb", **NAVY)
    e.text("ELVIS", m, 7.0, 3.2, 0.45, "anton", wide=13.4, spacing=0.35, depth=0.2, color=(170, 28, 30), mat=PAINT, light=0.5, prog=WITH_LAMPS)
    e.text("THE ENTERTAINER", m, 5.55, 0.85, 0.45, "jost", weight=700, spacing=0.12, wide=13.6, depth=0.1, color=(214, 178, 96), **lit)
    e.text("CAREER MUSEUM", m, 4.25, 0.85, 0.45, "jost", weight=700, spacing=0.12, wide=13.6, depth=0.1, color=(214, 178, 96), **lit)
    doors(e, m, 8.4, 3.0, 6)
    e.blocks([(m - 5.0, m + 5.0, 3.15, 3.45)], 3.0, 0.0, faces="flrtb", **TRIM)
    S.place("elvis-career-museum", "Elvis: The Entertainer Career Museum", "Stage costumes, records and films in the largest hall of the visitors' quarter, open since 2017.", S.local(CAREER), Y, Y + 11.5)
    # Shops and the army years in the long hall, cars in the corner.
    F = hall(S, MIDDLE, 6.0, 6.9, UNITS["MIDDLE"])
    n_ = side(F, (0, 1))
    at = lambda e_: float(np.dot(np.array(S.local([(e_, -11052.7)])[0]) - n_.a, n_.t))
    for e_, word, c in ((2952.0, "PRIVATE PRESLEY", (72, 74, 52)), (2976.0, "GIFTS", (24, 40, 84))):
        x = at(e_)
        doors(n_, x, 6.0, 2.9, 4)
        n_.blocks([(x - 4.2, x + 4.2, 3.1, 3.4)], 1.8, 0.0, faces="flrtb", **CLOTH)
        n_.text(word, x, 4.3, 1.0, 0.08, "jost", fine=True, weight=700, spacing=0.12, wide=10.0, depth=0.1, color=c, **(lit | dict(light=0.02)))
    for e_ in (2938.0, 2964.0, 2988.5):
        n_.blocks([(at(e_) - 3.0, at(e_) + 3.0, 1.3, 5.4)], 0.14, 0.0, faces="flrtb", color=(24, 44, 104) if e_ < 2980 else (118, 88, 38), mat=PAINT)
    S.clear(S.local(MIDDLE))
    F = hall(S, MOTORS, 9.3, 9.8, UNITS["MOTORS"])
    n_ = side(F, (0, 1))
    x = n_.L - 5.6
    n_.blocks([(n_.L - 11.0, n_.L - 0.4, 3.5, 9.3)], 0.35, 0.0, faces="flrtb", color=(20, 22, 26), mat=PAINT)
    n_.text("Presley Motors", x, 6.6, 1.6, 0.4, "yellowtail", wide=9.6, curve=2, depth=0.12, color=(206, 206, 210), **(lit | dict(light=0.3)))
    n_.text("AUTOMOBILE MUSEUM", x, 4.6, 0.7, 0.4, "jost", weight=700, spacing=0.08, wide=9.4, depth=0.08, color=(200, 60, 46), **(lit | dict(light=0.2)))
    doors(n_, x, 6.0, 3.0, 4)
    n_.blocks([(x - 3.6, x + 3.6, 3.12, 3.4)], 2.2, 0.0, faces="flrtb", **TRIM)
    S.place("presley-motors", "Automobile museum", "Shows the pink Cadillac Fleetwood of 1955 that Elvis Presley gave to his mother, and other cars and motorcycles he owned.", S.local(MOTORS), Y, Y + 9.8)
    F = hall(S, CORNER, 6.4, 7.2)
    f = side(F, (-0.34, 0.94))
    doors(f, f.L * 0.45, 9.0, 2.9, 6)
    S.clear(S.local(CORNER))
    # Exhibition centre, younger than the survey.
    F = hall(S, HALL, 9.6, 10.2, UNITS["HALL"])
    e = side(F, (1, 0))
    for k in range(12):
        x = e.L * (k + 0.5) / 12
        e.blocks([(x - 0.15 - e.L / 24, x + 0.15 - e.L / 24, 0.9, 9.8)], 0.25, 0.0, faces="flrt", **TRIM)
        e.pane(x - 3.6, x + 3.6, 6.6, 8.8, 0.04, (5, 1), bar=0.08, **(STORE | dict(glass=(74, 104, 128), level=0.012)))
    doors(e, e.L * 0.86, 11.0, 3.1, 8)
    e.blocks([(e.L * 0.86 - 6.6, e.L * 0.86 + 6.6, 3.3, 3.7)], 4.5, 0.0, faces="flrtb", **TRIM)
    S.place("graceland-exhibition", "Graceland Exhibition Center", "Hall of 80,000 square feet for travelling exhibitions, opened on 25 May 2019.", S.local(HALL), Y, Y + 10.2)


def parasol(S, p, y, color=(150, 26, 26)):
    b, d = S.main, S.fine
    turned(b, p, [(1.35, y + 2.15), (0.0, y + 2.75)], 8, soft=False, color=color, mat=MATTE)
    turned(b, p, [(0.0, y + 2.7), (1.35, y + 2.14)], 8, soft=False, color=np.asarray(color) * 0.5, mat=MATTE)
    d.beam(up(p, y), up(p, y + 2.7), 0.05, 0.05, up=(1, 0, 0), color=(190, 190, 186), mat=METAL)
    turned(d, p, [(0.0, y + 0.7), (0.55, y + 0.7), (0.55, y + 0.74), (0.0, y + 0.74)], 8, soft=False, color=(120, 120, 118), mat=METAL)
    for k in range(4):
        a = k * np.pi / 2 + 0.6
        d.box(up((p[0] + 0.85 * np.cos(a), p[1] + 0.85 * np.sin(a)), y + 0.44), (0.4, 0.05, 0.4), color=(150, 28, 28), mat=PAINT)


def street(S):
    """Paving, the black street with its round place like a record, terraces, the arch at the car park."""
    b, d = S.main, S.fine
    at = lambda q: GROUND.many(np.asarray(q) + S.origin)
    L = S.local
    poly = lambda ring: shapely.Polygon(L(ring))
    houses = shapely.union_all([poly(r).buffer(0.0) for r in (SOUND, SHOPS, SMOKE, EXHIBIT, CAREER, MIDDLE, MOTORS, CORNER, [(2944.7, -10985.2), (3003.1, -10985.2), (3003.1, -11016.4), (2944.7, -11016.4)], [(2963.0, -11016.4), (2993.7, -11016.4), (2993.7, -11034.3), (2963.0, -11034.3)])])
    walk = poly([(2968.6, -10888.4), (2986.2, -10888.4), (2986.2, -10924.2), (2968.6, -10924.2)])
    floor = shapely.union_all([walk, poly([(2918.0, -10922.5), (3036.5, -10922.5), (3036.5, -10967.0), (3010.0, -10968.0), (3010.0, -10980.0), (3012.0, -11054.0), (2918.0, -11054.0)]), poly([(3009.0, -10973.0), (3027.5, -10973.0), (3027.5, -11016.0), (3036.0, -11040.0), (3018.0, -11048.0), (3009.0, -11020.0)]),
                               poly([(2946.0, -10887.6), (2968.0, -10881.6), (2984.0, -10881.0), (2996.0, -10887.6), (2986.2, -10891.0), (2968.6, -10891.0)])]).difference(houses)
    beds = shapely.union_all([poly([(e0, -10892.0), (e1, -10892.0), (e1, -10918.6), (e0, -10918.6)]) for e0, e1 in ((2970.0, 2973.2), (2979.4, 2982.6))])
    disc = shapely.Point(*L([(2977.55, -10960.0)])[0])
    line = lambda pts, w: shapely.LineString(smooth(L(pts), 2.0)).buffer(w / 2, cap_style="flat")
    road = shapely.union_all([disc.buffer(12.0, quad_segs=16), poly([(2973.3, -10931.0), (2982.2, -10931.0), (2982.6, -10950.0), (2972.6, -10950.0)]),
                              line([(2968.5, -10964.0), (2961.0, -10968.6), (2952.0, -10970.7), (2928.4, -10970.4)], 5.0), line([(2986.6, -10964.0), (2996.0, -10969.0), (3004.6, -10971.4), (3010.0, -10971.6)], 5.0),
                              poly([(2928.2, -10972.0), (2940.4, -10972.0), (2940.4, -10981.4), (2936.2, -10982.4), (2936.2, -10984.0), (2930.4, -10984.0), (2930.4, -10981.0), (2928.2, -10981.0)]), line([(2933.3, -10980.0), (2933.3, -11012.0), (2934.6, -11020.0), (2939.5, -11027.0), (2945.0, -11033.0)], 5.8),
                              poly([(2933.3, -11033.3), (2946.0, -11021.7), (2956.7, -11032.2), (2945.0, -11044.4)]), line([(2946.0, -11036.0), (2952.0, -11041.0), (2960.0, -11042.7), (2985.0, -11042.7), (2996.0, -11040.6), (3007.6, -11036.4)], 5.3)])
    ring = disc.buffer(13.1, quad_segs=16).difference(disc.buffer(12.0, quad_segs=16))
    floor = floor.difference(road).difference(beds).difference(ring)
    carpet(b, floor, S.origin, 0.2, 8.0, height=at, rim=True, **PAVE)
    carpet(b, road.difference(disc.buffer(3.7, quad_segs=10)), S.origin, 0.2, 8.0, height=at, rim=True, **ROAD)
    carpet(b, disc.buffer(3.7, quad_segs=10), S.origin, 0.21, 8.0, height=at, color=(150, 142, 126), mat=CONCRETE)
    carpet(b, ring, S.origin, 0.2, 8.0, height=at, color=(168, 160, 144), mat=CONCRETE)
    for r in (5.2, 6.4, 7.6, 8.8, 10.0, 11.2):  # the grooves of the record
        carpet(d, disc.buffer(r + 0.05, quad_segs=14).difference(disc.buffer(r, quad_segs=14)), S.origin, 0.245, 8.0, height=at, color=(66, 68, 74), mat=MATTE)
    for g in beds.geoms:
        carpet(b, g, S.origin, 0.32, 8.0, height=at, rim=True, color=(92, 80, 62), mat=MATTE)
        c = g.centroid
        for k in range(7):
            hedge(d, [(c.x, c.y - 12 + 4 * k - 1.3), (c.x, c.y - 12 + 4 * k + 1.3)], lambda q: at(q) + 0.3, 0.55, 2.0, (44, 60, 36), 2.0)
    white = dict(color=(196, 194, 186), mat=PAINT)
    stripes = [poly([(e, -10968.2), (e + 0.75, -10968.2), (e + 0.75, -10972.4), (e, -10972.4)]) for e in np.arange(2929.0, 2940.6, 1.33)]
    stripes += [poly([(e, -10998.2), (e + 0.6, -10998.2), (e + 0.6, -11002.4), (e, -11002.4)]) for e in np.arange(2930.7, 2936.0, 1.08)]
    stripes += [poly([(2969.4, n), (2973.4, n), (2973.4, n + 0.6), (2969.4, n + 0.6)]) for n in np.arange(-11045.1, -11040.4, 1.0)]
    for (e, n), turn in (((2936.4, -11023.6), 45.0), ((2940.9, -11037.2), 40.0)):
        F = S.frame(e, n, turn)
        stripes += [shapely.Polygon(F.rect(-2.4 + k * 1.05, -2.0, -1.8 + k * 1.05, 2.0)) for k in range(5)]
    carpet(b, shapely.union_all(stripes), S.origin, 0.24, 8.0, height=at, **white)
    # Terraces with red parasols beside the smokehouse and the diner.
    for e0, n0, e1, n1, spots in ((3024.2, -10961.4, 3032.6, -10947.4, [(e, n) for e in (3025.6, 3029.9) for n in (-10948.6, -10951.9, -10954.4, -10956.9, -10959.4)]),
                                  (2993.9, -11034.0, 3003.6, -11017.2, [(2995.2, -11019.2), (2998.0, -11018.2), (2998.0, -11021.8), (3000.8, -11021.4), (2995.4, -11023.4), (3001.8, -11023.6), (2998.0, -11025.6), (2994.6, -11027.4), (3002.4, -11027.4), (2999.4, -11030.2), (3000.8, -11030.9), (2996.4, -11032.4)])):
        for e, n in spots:
            p = L([(e, n)])[0]
            parasol(S, p, float(at([p])[0]) + 0.2)
        line = L([(e0, n0), (e1, n0), (e1, n1), (e0, n1)])
        rail(d, line, lambda q: at(q) + 0.2, 1.05, 0.13, 0.016, 2.0, 0.05, color=(34, 36, 42))
    # Yard with the smokers.
    yard = L([(3023.8, -10924.2), (3035.2, -10924.2), (3035.2, -10935.4), (3023.8, -10935.4)])
    for f in S.faces(yard, Y)[:]:
        if f.o[0] > -0.9:
            f.blocks([(0, f.L, -0.6, 2.2)], 0.0, -0.2, faces="flrt", **PANEL)
            S.face(f.plan(f.L, -0.2), f.plan(0, -0.2), Y).wall(0, f.L, -0.6, 2.2, **PANEL)
    b.box(up(L([(3027.6, -10932.6)])[0], Y + 1.4), (4.4, 2.8, 4.2), **PANEL)
    b.tube([up(L([(3030.6, -10927.6)])[0], Y + 1.3), up(L([(3033.8, -10927.6)])[0], Y + 1.3)], 0.6, sides=10, color=(40, 36, 34), mat=METAL)
    post(b, L([(3031.0, -10927.6)])[0], Y + 1.6, Y + 4.4, 0.13, 8, color=(40, 36, 34), mat=METAL)
    # Free wall beside the diner, blue canopies in the street.
    f = S.face(*L([(2950.6, -11018.6), (2958.6, -11026.4)]), Y)
    for g in (f, S.face(f.plan(f.L, -0.35), f.plan(0, -0.35), Y)):
        g.wall(0, f.L, -0.5, 3.9, color=(24, 40, 84), mat=PAINT)
    f.blocks([(0, f.L, -0.5, 3.9)], 0.0, -0.35, faces="lrt", **NAVY)
    awn(S, 0.0, 6.4, S.frame(2926.9, -11015.0, 90), Y + 3.0, 2.4)
    awn(S, 0.0, 5.6, S.frame(2942.6, -10981.0, 90), Y + 3.0, 2.8)
    awn(S, 0.0, 8.6, S.frame(2941.2, -10891.0, 0), Y - 1.2 + 2.9, 2.4)
    # Arch over the walk from the car park; the survey shows its curve, the words are supplied.
    y = float(at([L([(2976.8, -10888.0)])[0]])[0]) + 0.2
    f = S.face(*L([(2982.6, -10887.8), (2971.0, -10887.8)]), y)
    for s in (0.0, f.L):
        b.beam(up(f.plan(s), y - 0.4), up(f.plan(s), y + 3.75), 0.32, 0.32, up=(1, 0, 0), **NAVY)
    x = np.linspace(0, f.L, 15)
    low = 3.35 + 1.05 * (1 - ((x - f.L / 2) / (f.L / 2)) ** 2)
    g = shapely.Polygon([*zip(x, low - 0.0), *zip(x[::-1], (low + 0.85)[::-1])])
    f.sheet(g, 0.12, -0.12, **NAVY)
    S.face(f.plan(f.L, -0.12), f.plan(0, -0.12), y).sheet(shapely.affinity.scale(g, -1, 1, origin=(f.L / 2, 0)), 0.0, **NAVY)
    R = ((f.L / 2) ** 2 + 1.05**2) / (2 * 1.05)
    word = arc_letters("ELVIS PRESLEY'S MEMPHIS", R + 0.24, 0.42, "jost", 700, spacing=0.07, curve=2)
    for q in (f, S.face(f.plan(f.L), f.plan(0), y)):
        q.sheet(shapely.affinity.translate(word, f.L / 2, 4.4 - R), 0.16, 0.12, fine=True, **(GOLD | dict(light=0.06, prog=WITH_LAMPS)))
    for s0, s1 in ((-5.2, -0.3), (f.L + 0.3, f.L + 5.2)):
        f.blocks([(s0, s1, -0.4, 1.35)], 0.15, -0.15, faces="flrt", **PANEL)
        S.face(f.plan(s1, -0.15), f.plan(s0, -0.15), y).wall(0, s1 - s0, -0.4, 1.35, **PANEL)
    # Lamp posts along the walk and the street.
    for e, n in ((2969.4, -10900.0), (2985.4, -10900.0), (2969.4, -10914.0), (2985.4, -10914.0), (2965.2, -10950.4), (2988.0, -10947.0), (2963.6, -10972.6), (2991.6, -10972.6), (2927.6, -10990.0), (2938.0, -11003.6), (2927.6, -11023.0), (2966.0, -11046.8), (2982.0, -11046.8), (2997.0, -11045.2), (2937.0, -11046.4)):
        p = L([(e, n)])[0]
        y = float(at([p])[0]) + 0.2
        post(b, p, y, y + 4.6, 0.06, 8, color=(30, 32, 36), mat=PAINT)
        turned(b, p, [(0.0, y + 4.55), (0.36, y + 4.62), (0.36, y + 4.7), (0.0, y + 4.82)], 10, color=(30, 32, 36), mat=PAINT)
        turned(d, p, [(0.0, y + 4.52), (0.28, y + 4.6)], 8, color=(255, 230, 196), mat=LAMP, light=6.0, prog=WITH_LAMPS)
        turned(d, p, [(0.28, y + 4.6), (0.0, y + 4.52)], 8, color=(255, 230, 196), mat=LAMP, light=6.0, prog=WITH_LAMPS)


def build(S):
    tickets(S)
    shelter(S)
    fronts(S)
    street(S)
