"""Kay Research and Care Center, Marlo Thomas Center and Chili's Care Center: three buildings round a roof garden."""
import numpy as np
import shapely

from kit import *  # noqa: F403

ROSE = (222, 196, 176)
PINK = {"color": ROSE, "mat": CONCRETE}
STOREY = 5.2


def groups(b, a, c, y0, floors, cells, pat, storey, sill, head, out, last, **kw):
    """Ribbon windows in groups between broad piers. cells: glazed stretches as shares of the length, left to right."""
    a, c = np.asarray(a, float), np.asarray(c, float)
    top = y0 + floors * storey
    front(b, [a, c], y0, top, part=pat, rows=floors, color=(66, 78, 80), mat=PAINT)
    t = (c - a) / np.linalg.norm(c - a)
    for k in range(floors + 1):
        lo = y0 if k == 0 else y0 + (k - 1) * storey + head
        hi = top + last if k == floors else y0 + k * storey + sill
        ledge(b, [a, c], lo, hi, out, back=0.05, **kw)
    edge = [0.0] + [e for s in cells for e in s] + [1.0]
    for i in range(0, len(edge), 2):
        if edge[i + 1] - edge[i] > 1e-6:
            p, q = a + (c - a) * edge[i], a + (c - a) * edge[i + 1]
            post(b, p, q, y0, top, out, 0.05, **kw)
    return b


def kay(S):
    """Seven storeys of 5.2 metres: precast, ribbon windows in five groups on each long side, glass storey on top."""
    L = S.frame(1540, 1010, 19)
    g = level(70.6)
    b, f = S.on(g)
    y = lambda k: g + k
    pat = b.glazing(bay=1.6, storey=STOREY, w=1.6, h=STOREY, recess=0.0, mull=(0, 0), bar=0.07, frame=(84, 100, 100), glass=(34, 72, 80), mirror=0.5, blinds=0.4, use=HOSPITAL, seed=0.27)
    u0, u1, v0, v1 = 5.0, 44.0, -37.0, 34.0
    cells = [(0.02, 0.10), (0.15, 0.36), (0.40, 0.60), (0.64, 0.85), (0.90, 0.98)]
    n = 8
    for a, c, cc in ((L(u1, v0), L(u1, v1), cells), (L(u0, v1), L(u0, v0), cells), (L(u1, v1), L(u0, v1), [(0.05, 0.45), (0.55, 0.95)]), (L(u0, v0), L(u1, v0), [(0.05, 0.45), (0.55, 0.95)])):
        front(b, [a, c], g - 1.5, y(0.6), **PINK)
        groups(b, a, c, y(0.0), n, cc, pat, STOREY, 1.35, 3.75, 0.3, 45.2 - n * STOREY, **PINK)
    ring = L.rect(u0 - 0.3, v0 - 0.3, u1 + 0.3, v1 + 0.3)
    well = L.rect(15, 16, 26.5, 31)
    roof(b, ring, y(44.3), parapet=0.9, wall=ROSE, holes=[well])
    r = ccw(well)
    for p, q in zip(r, np.roll(r, -1, 0)):
        b.wall((q[0], -q[1]), (p[0], -p[1]), y(37), y(44.3), color=(200, 190, 178), mat=CORRUGATED, ao=0.6)
    lid(b, r, y(37), color=(86, 88, 90), ao=0.5)
    fans(b, L, 17.5, 17.5, 24.5, 23.5, y(37), 1, 1, r=2.6, h=3.6)
    f.box(L.at(20.6, 27.6, y(38.6)), (8.6, 3.0, 4.8), yaw=L.heading, color=(196, 198, 194), mat=PAINT)
    equipment(f, L.rect(6, -36, 43, 14), y(44.3), seed=44, density=0.55, big=False)
    # Low strip and the curved Marlo Thomas Center on the east side, with its red porch of glass.
    q = L.rect(44, -34, 51.5, 27)
    front(b, [*q, q[0]], g - 1.5, y(7.0), part=pat, rows=1, **PINK)
    roof(b, q, y(6.4), parapet=0.6, wall=ROSE, color=(214, 198, 188))
    S.place("sj-kay", "Kay Research and Care Center", "Opened in 2015. Its lowest floors hold the first proton therapy center built only for children.", ring, g, y(45), also=[q])
    marlo(S, L, g, y, pat)


def marlo(S, L, g, y, pat):
    b, f = S.main, S.fine
    arc_ = [L(*p) for p in smooth([(80.5, -9.0), (79.8, -3.0), (75.2, 4.5), (68.5, 11.5), (60.5, 15.6), (51.5, 17.2)], 3.0)]
    ring = arc_ + [L(51.5, -9.0)]
    glass = b.glazing(bay=2.0, storey=8.6, w=2.0, h=6.6, lift=-0.2, recess=0.1, mull=(0, 2.2), bar=0.08, frame=(150, 44, 50), glass=(36, 62, 70), mirror=0.35, blinds=0.1, use=HOSPITAL, seed=0.71, level=0.03, cool=0.25)
    front(b, arc_, g - 1.5, y(0.4), **PINK)
    front(b, arc_, y(0.4), y(8.4), part=glass, rows=1, **PINK)
    front(b, [ring[-1], ring[0]], g - 1.5, y(8.4), **PINK)
    front(b, [ring[-2], ring[-1]], g - 1.5, y(8.4), **PINK)
    ledge(b, arc_, y(8.4), y(10.2), 0.5, 0.4, color=(232, 226, 216), mat=PAINT)
    lid(b, ring, y(10.0), color=ROOF)
    # Red sunshade halfway up the bow, as the imagery shows it.
    ledge(b, arc_[: len(arc_) * 2 // 3], y(3.6), y(3.9), 1.5, color=(196, 40, 50), mat=PAINT)
    q = L.rect(50, -20.5, 79.8, -8.8)
    front(b, [*q, q[0]], g - 1.5, y(14.2), **PINK)
    roof(b, q, y(13.6), parapet=0.6, wall=ROSE)
    q = [L(*p) for p in ((51.5, -20.5), (58, -20.5), (60.5, -34.5), (76, -34.5), (82, -30.5), (82, -25.5), (84, -26), (84, -4.5), (79.8, -4.5), (79.8, -20.5))]
    front(b, [q[0], q[2]], g - 1.5, y(6.6), **PINK)
    front(b, q[2:9], y(-1.5), y(6.6), **PINK)
    few = b.glazing(bay=4.6, storey=5.2, w=2.2, h=2.4, recess=0.18, mull=(1.1, 0), bar=0.07, frame=(150, 44, 50), glass=(30, 52, 60), mirror=0.35, blinds=0.3, use=HOSPITAL, seed=0.44)
    for p, r in zip(q[2:7], q[3:8]):
        if np.hypot(*np.subtract(r, p)) > 4:
            t = np.subtract(r, p) / np.hypot(*np.subtract(r, p))
            m = out_of(t) * 0.02
            front(b, [np.add(p, m), np.add(r, m)], y(0.6), y(5.8), part=few, rows=1, **PINK)
    roof(b, [q[0], *q[2:6], L(79.8, -25.5), q[9]], y(6.0), parapet=0.6, wall=ROSE)
    roof(b, L.rect(79.0, -26, 84.0, -4.5), y(10.6), parapet=0.6, wall=ROSE)
    front(b, [*L.rect(79.0, -26, 84.0, -4.5), L(79.0, -26)], y(6.0), y(11.2), part=0, **PINK)
    q = L.rect(84, -18.5, 91, -11)
    b.prism(shapely.Polygon(ccw(q)), y(4.4), y(5.0), bottom=True, color=(196, 34, 46), mat=PAINT)
    for u in (85.6, 87.6, 89.6):
        f.beam(L.at(u, -18.5, y(5.05)), L.at(u, -11, y(5.05)), 0.18, 0.18, color=(150, 26, 34), mat=PAINT)
    for u, v in ((90.3, -17.8), (90.3, -11.7)):
        b.box(L.at(u, v, y(1.9)), (0.7, 5.0, 0.7), yaw=L.heading, color=TAN, mat=CONCRETE)
    f.text("Marlo Thomas Center for Global Education", L.at(91.02, -14.75, y(4.55)), right=(L.v[0], 0, -L.v[1]), cap=0.24, font="open-sans", weight=700, depth=0.03, color=(244, 238, 230), mat=LAMP, light=0.1, prog=WITH_LAMPS)
    for v in (-16.5, -13):
        f.box(L.at(87.5, v, y(4.36)), (0.4, 0.06, 0.4), yaw=L.heading, color=(255, 228, 192), mat=LAMP, light=1.2, prog=WITH_LAMPS)
    hull = [*arc_, L(51.5, -34.5), L(76, -34.5), L(84, -26), L(84, -4.5)]
    S.place("sj-marlo", "Marlo Thomas Center for Global Education and Collaboration", "Lecture hall and meeting rooms under one curved roof, opened in 2014 and named after the founder’s daughter.", hull, g, y(14))


def care_center(S):
    """Chili's Care Center: sheets of teal glass three floors high between bands of rose precast."""
    F = S.frame(1504.1, 1010.6, 72.07)
    L = S.frame(1540, 1010, 19)
    g = level(70.4)
    b, f = S.on(g)
    y = lambda k: g + k
    teal = b.glazing(bay=1.7, storey=4.9, w=1.7, h=4.9, recess=0.0, mull=(0, 1.35), bar=0.06, frame=(20, 60, 74), glass=(14, 66, 78), mirror=0.62, blinds=0.25, use=HOSPITAL, seed=0.58)
    flat = b.glazing(bay=1.7, storey=4.9, w=1.7, h=2.5, recess=0.15, mull=(0, 0), bar=0.07, frame=(180, 184, 182), glass=(20, 66, 78), mirror=0.55, blinds=0.35, use=HOSPITAL, seed=0.68)
    ring = ccw([L(*p) for p in ((-74.5, 5.5), (-40.0, -20.0), (-2.0, 34.0), (-34.0, 59.5))])
    i = min(range(4), key=lambda k: np.hypot(*np.subtract(ring[k], L(-74.5, 5.5))))
    p = [ring[(i + k) % 4] for k in range(4)]  # west corner, south corner, east corner, north corner
    rows = ((6.3, 7.0, None), (7.0, 16.8, 2), (16.8, 19.4, None), (19.4, 34.1, 3), (34.1, 37.0, None), (37.0, 43.0, 1), (43.0, 44.6, None))
    for a, c, glass in ((p[0], p[1], teal), (p[3], p[0], teal), (p[2], p[3], teal), (p[1], p[2], flat)):
        front(b, [a, c], g - 1.5, y(6.3), part=0, **PINK)
        for lo, hi, n in rows:
            if n:
                front(b, [a, c], y(lo), y(hi), part=glass, rows=n if glass != flat else max(1, round((hi - lo) / 4.9)), **PINK)
            else:
                ledge(b, [a, c], y(lo), y(hi), 0.45, 0.05, **PINK)
    well = [F(*q) for q in ((19.0, 5.0), (33.5, 5.0), (33.5, 17.0), (19.0, 17.0))]
    r = ccw(p)
    c = np.mean(p, 0)
    ax = (np.subtract(p[2], p[1])) / np.linalg.norm(np.subtract(p[2], p[1]))
    ay = np.array([-ax[1], ax[0]])
    W = lambda s, t: tuple(np.asarray(p[1]) + ax * s + ay * t)
    ln, wd = np.linalg.norm(np.subtract(p[2], p[1])), np.linalg.norm(np.subtract(p[0], p[1]))
    well = [W(ln - 24.0, 9.0), W(ln - 8.5, 9.0), W(ln - 8.5, 25.5), W(ln - 24.0, 25.5)]
    roof(b, r, y(43.7), parapet=0.9, wall=ROSE, holes=[well])
    w = ccw(well)
    for a, q in zip(w, np.roll(w, -1, 0)):
        b.wall((q[0], -q[1]), (a[0], -a[1]), y(37.2), y(43.7), color=(196, 190, 182), mat=CORRUGATED, ao=0.6)
    lid(b, w, y(37.2), color=(90, 92, 94), ao=0.5)
    G = S.frame(*np.add(W(ln - 16.0, 10.0), S.origin), float(np.degrees(np.arctan2(ay[1], ay[0]))))
    fans(b, G, 0.0, -7.2, 14.8, -1.4, y(37.3), 1, 4, r=1.75, h=2.6)
    f.box(up(W(ln - 21.0, 17.0), y(38.8)), (13.0, 3.0, 4.4), yaw=G.heading, color=(200, 202, 198), mat=PAINT)
    for k in range(9):
        a = W(3.5 + k * 6.6, wd - 3.6)
        f.beam(up(a, y(44.0)), up(np.asarray(a) - ay * 4.6, y(44.0)), 0.5, 0.35, color=(120, 122, 122), mat=PAINT)
    equipment(f, [W(3, 3), W(ln - 28, 3), W(ln - 28, wd - 9), W(3, wd - 9)], y(43.7), seed=52, density=0.6, big=False)
    # Skirt of low rooms on the two outer sides.
    for a, q in ((p[3], p[0]), (p[0], p[1])):
        t = np.subtract(q, a) / np.linalg.norm(np.subtract(q, a))
        n = out_of(t) * 5.4
        s = [tuple(a), tuple(np.add(a, n)), tuple(np.add(q, n)), tuple(q)]
        front(b, s, g - 1.5, y(6.3), part=flat, rows=1, **PINK)
        roof(b, s, y(5.8), parapet=0.5, wall=ROSE)
    # Link to the Kay building with a tan plant room, and the bridge at the other end of the court.
    link = [L(*q) for q in ((-40.0, -20.0), (-22.0, -35.0), (6.0, -35.0), (6.0, -17.0), (-17.0, -17.0), (-31.0, -6.5))]
    for a, q, glass in ((link[0], link[1], teal), (link[1], link[2], teal), (link[3], link[4], flat), (link[4], link[5], flat)):
        front(b, [a, q], g - 1.5, y(6.3), **PINK)
        for lo, hi, n in ((6.3, 7.0, None), (7.0, 16.8, 2), (16.8, 19.4, None), (19.4, 34.1, 3), (34.1, 37.0, None), (37.0, 40.2, 1), (40.2, 41.2, None)):
            if n:
                front(b, [a, q], y(lo), y(hi), part=glass, rows=n, **PINK)
            else:
                ledge(b, [a, q], y(lo), y(hi), 0.45, 0.05, **PINK)
    roof(b, link, y(40.5), parapet=0.7, wall=ROSE)
    h = [L(*q) for q in ((-35, -18), (-22, -29), (-16, -23), (-28, -12))]
    front(b, [*ccw(h), ccw(h)[0]], y(40.5), y(45.4), color=(206, 176, 154), mat=CORRUGATED)
    lid(b, h, y(45.4), color=ROOF)
    bridge = [L(*q) for q in ((-11.0, 21.5), (5.0, 21.5), (5.0, 34.0), (-2.0, 34.0))]
    for a, q in ((bridge[0], bridge[1]), (bridge[2], bridge[3])):
        front(b, [a, q], y(20.0), y(40.5), part=teal, rows=4, **PINK)
        front(b, [a, q], y(40.5), y(41.2), **PINK)
    b.prism(shapely.Polygon(ccw(bridge)), y(19.6), y(20.0), bottom=True, top=False, color=ROSE)
    roof(b, bridge, y(40.6), parapet=0.6, wall=ROSE)
    garden(S, L, y)
    S.place("sj-care-center", "Chili’s Care Center", "Clinics and laboratories behind teal glass, opened in 2007 and named after the restaurant chain that raises money for the hospital.", p, g, y(45), also=[link, L.rect(-12, -34, 6, 34)])


def garden(S, L, y):
    """Roof garden in the triangular court: lawn, a blue path and white shade slats, coloured seats for the children."""
    b, f = S.main, S.fine
    court = [L(*p) for p in ((-31.0, -6.5), (-17.0, -17.0), (5.0, -17.0), (5.0, 21.5), (-5.5, 27.5))]
    lid(b, court, y(7.0), color=(206, 200, 190), ao=0.8)
    lawn = [L(*p) for p in smooth([(-16.0, -10.5), (-6.0, -13.0), (2.5, -12.0), (3.0, 0.0), (2.5, 13.0), (-3.0, 11.0), (-9.0, 2.0), (-16.5, -4.0)], 2.5, closed=True)]
    lid(b, lawn, y(7.08), color=(86, 112, 58), mat=PLANTING)
    path = smooth([(-14.0, -4.5), (-8.0, -1.5), (-4.0, 1.0), (-2.4, 6.0), (-1.4, 12.0), (0.5, 17.0)], 1.5)
    p = np.asarray([L(*q) for q in path])
    t = np.gradient(p, axis=0)
    n = np.stack([-t[:, 1], t[:, 0]], 1) / np.linalg.norm(t, axis=1, keepdims=True)
    lid(b, [tuple(q) for q in np.concatenate([p + n * 0.8, (p - n * 0.8)[::-1]])], y(7.14), color=(44, 92, 176))
    for k in range(9):
        a, c = L.at(-26.5 + k * 2.6, -4.6 + k * 3.6, y(10.4)), L.at(-18.5 + k * 2.1, -9.0 + k * 3.0, y(10.4))
        f.beam(a, c, 0.35, 0.18, color=(238, 238, 234), mat=PAINT)
    for u, v, c in ((-15, 0, (44, 150, 206)), (-11, 6, (226, 200, 60)), (-7, 13, (224, 120, 50)), (-3, 20, (44, 150, 206))):
        f.lathe([(0.0, 0.0), (1.1, 0.0), (1.1, 0.5), (0.0, 0.5)], center=L.at(u, v, y(7.05)), sides=12, color=c, mat=PAINT)


def build(S):
    kay(S)
    care_center(S)
