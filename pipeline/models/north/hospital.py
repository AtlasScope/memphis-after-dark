"""The old heart of the campus: the stepped cream hospital, the tower with the red letters and the two research blocks."""
import numpy as np
import shapely

from kit import *  # noqa: F403

SHELL = {"color": CREAM, "mat": CONCRETE}
ROSE = (220, 196, 174)
WALL = (228, 211, 198)
PINK = {"color": ROSE, "mat": CONCRETE}
FRAME = (132, 38, 44)
NAME = "St. Jude Children’s Research Hospital"
LETTERS = {"color": (210, 36, 42), "mat": LAMP, "light": 0.10, "prog": WITH_LAMPS, "side": (112, 22, 28)}


def rail(f, line, y, k=1.0):
    """Two red tubes on the parapet, bent round the corners of a terrace."""
    for h in (0.45, 0.95):
        f.tube([up(p, y + h * k) for p in line], 0.05, sides=5, color=FRAME, mat=PAINT)
    p = np.asarray(line, float)
    n = max(2, int(length(line) / 1.8))
    for i in range(n + 1):
        q, _ = along(p, min(length(line) * i / n, length(line) - 1e-3))
        f.beam(up(q, y - 0.05), up(q, y + 0.95 * k), 0.06, 0.06, up=(1, 0, 0), color=FRAME, mat=PAINT)


def mirror(ring):
    """The same outline on the other side of the axis v = 0, still counter-clockwise."""
    return [(u, -v) for u, v in ring[::-1]]


def tier(S, F, ring, y0, y1, open_, part=0, parapet=0.9, rails=(), storeys=None):
    """One step of the hospital: walls on the listed sides, a terrace behind a parapet, red rails on some edges.

    open_: numbers of the sides that show. rails: lists of corner numbers that carry a rail.
    """
    b, f = S.main, S.fine
    q = [F(*p) for p in ring]
    n = len(q)
    for i in range(n):
        if i in open_:
            pat = part[i] if isinstance(part, dict) and i in part else 0 if isinstance(part, dict) else part
            front(b, [q[i], q[(i + 1) % n]], y0, y1 - parapet, part=pat, rows=storeys, **SHELL)
            front(b, [q[i], q[(i + 1) % n]], y1 - parapet, y1, **SHELL)
    roof(b, q, y1 - parapet, parapet=parapet, thick=0.35, wall=CREAM, color=(188, 188, 184), mat=CONCRETE)
    for r in rails:
        rail(f, [q[i % n] for i in r], y1)


def care(S):
    """Patient Care Center: terraces round an octagon, windows few and small, all of it the colour of cream."""
    F = S.frame(1538.6, 878.9, 19)
    g = level(71.14)
    b, f = S.on(g)
    y = lambda k: g + k
    win = b.glazing(bay=4.4, storey=4.3, w=1.7, h=2.6, lift=0.15, recess=0.2, mull=(0, 1.75), bar=0.06, frame=FRAME, glass=(26, 72, 88), mirror=0.7, blinds=0.4, use=HOSPITAL, seed=0.15)
    low = b.glazing(bay=6.9, storey=4.3, w=2.6, h=1.75, lift=0.1, recess=0.2, mull=(0.87, 0.9), bar=0.06, frame=FRAME, glass=(26, 72, 88), mirror=0.7, blinds=0.4, use=HOSPITAL, seed=0.45)
    # Two-storey wings north and south, their long sides broken by shallow bays.
    for south in (False, True):
        m = mirror if south else (lambda r: r)
        # A mirrored outline runs the other way, so the numbers of its sides and corners do too.
        sides = lambda n, *k: {(n - 2 - i) % n if south else i for i in k}
        rails = lambda n, *k: [tuple(n - 1 - i for i in e) if south else e for e in k]
        ring = m([(30.3, 54.0), (-29.0, 54.0), (-29.0, 40.0), (-13.8, 22.8), (12.5, 21.5), (30.2, 40.5)])
        tier(S, F, ring, g - 1.5, y(9.6), {0, 1, 2, 3, 4, 5}, part=low, storeys=2)
        for u in (-22.6, -11.3, 0.4, 12.0, 23.4):
            s = 1 if ring[0] == (30.3, 54.0) else -1
            r = F.rect(u - 4.4, s * 53.8, u + 4.4, s * 56.4) if s > 0 else F.rect(u - 4.4, -56.4, u + 4.4, -53.8)
            front(b, [*r, r[0]], g - 1.5, y(9.0), part=low, rows=2, **SHELL)
            lid(b, r, y(9.0), **SHELL)
        for a, c in (((-29.0, 40.0), (-22.5, 32.6)), ((-19.2, 28.9), (-15.0, 24.2)), ((16.5, 25.8), (22.0, 31.7)), ((25.8, 35.8), (30.2, 40.5))):
            s = 1 if ring[0] == (30.3, 54.0) else -1
            rail(f, [F(a[0], s * a[1]), F(c[0], s * c[1])], y(9.6))
        tier(S, F, m([(9.2, 43.5), (-7.5, 43.5), (-9.3, 36.0), (-9.3, 32.0), (10.3, 32.0), (10.3, 36.0)]), y(8.7), y(13.9), sides(6, 0, 1, 2, 4, 5), part=win, rails=rails(6, (4, 5, 0), (1, 2, 3)), storeys=1)
        tier(S, F, m([(10.3, 32.4), (-9.5, 32.4), (-9.5, 21.0), (10.3, 21.0)]), y(8.7), y(18.0), sides(4, 0, 1, 3), part=win, rails=rails(4, (0, 1)), storeys=2)
        tier(S, F, m([(10.0, 21.3), (-8.5, 21.3), (-8.5, 13.2), (10.0, 13.2)]), y(17.0), y(24.0), sides(4, 0, 1, 3))
    # The body: octagon of four floors, diagonal sides to the drive with the hospital's bridge-shaped windows.
    body = [(20.8, -20.6), (20.8, 20.6), (9.0, 22.4), (-12.2, 22.4), (-13.8, 17.3), (-20.4, 11.6), (-22.8, 4.7), (-26.4, 4.7), (-26.4, -4.7), (-22.8, -4.7), (-20.4, -11.6), (-13.8, -17.3), (-12.2, -22.4), (9.0, -22.4)]
    tier(S, F, body, y(8.8), y(18.0), set(range(14)), part={0: low, 3: win, 7: win, 11: win}, rails=[(0, 1), (7, 8), (4, 5), (10, 11)], storeys=2)
    front(b, [F(*p) for p in body[10:] + body[:6]], g - 1.5, y(8.8), **SHELL)
    for s in (1, -1):
        a, c = (F(-13.8, 17.3), F(-20.4, 11.6)) if s > 0 else (F(-20.4, -11.6), F(-13.8, -17.3))
        for k in (5.0, 9.6, 14.0):
            bridge_window(b, a, c, y(k), dark=k < 6)
    # Blocks of three floors beside the door, on tan piers over a loggia of dark glass.
    for s in (1, -1):
        r = [(-26.2, 4.7), (-22.6, 4.7), (-19.2, 8.6), (-19.4, 9.9), (-26.0, 9.9)]
        ring = r if s < 0 else r
        ring = [(u, s * v) for u, v in ring]
        q = ccw([F(*p) for p in ring])
        front(b, [*q, q[0]], y(4.9), y(13.8), part=win, rows=2, **SHELL)
        b.prism(shapely.Polygon(q), y(4.8), y(4.9), bottom=True, top=False, color=(170, 160, 148), ao=0.6)
        roof(b, q, y(12.9), parapet=0.9, wall=CREAM, color=(188, 188, 184), mat=CONCRETE)
        rail(f, [F(-26.0, s * 9.9), F(-26.2, s * 4.9)], y(13.8))
        for u, v in ((-25.5, 9.2), (-25.5, 5.4), (-20.1, 9.2)):
            b.box(F.at(u, s * v, y(1.7)), (1.25, 6.4, 1.25), yaw=F.heading, color=TAN, mat=CONCRETE)
    hall = b.glazing(bay=2.4, storey=8.8, w=2.3, h=8.2, recess=0.1, mull=(1.2, 2.2), bar=0.07, frame=(96, 40, 44), glass=(22, 30, 36), mirror=0.25, blinds=0.0, use=HOSPITAL, seed=0.6, level=0.03, cool=0.2)
    front(b, [F(-13.8, 17.3), F(-19.4, 9.0), F(-23.0, 4.5), F(-23.0, -4.5), F(-19.4, -9.0), F(-13.8, -17.3)][::1], g - 1.0, y(8.8), part=hall, rows=1, **SHELL)
    b.prism(shapely.Polygon(ccw([F(-26.4, -4.7), F(-26.4, 4.7), F(-22.8, 4.7), F(-22.8, -4.7)])), y(8.7), y(8.8), bottom=True, top=False, color=(170, 160, 148), ao=0.6)
    for v in (-4.1, 4.1):
        b.box(F.at(-25.8, v, y(3.6)), (1.2, 10.4, 1.2), yaw=F.heading, color=TAN, mat=CONCRETE)
    # Crown and mast.
    top = [(15.5, -9.0), (15.5, 9.0), (10.7, 13.6), (-10.0, 13.6), (-14.6, 9.5), (-18.6, 6.4), (-18.6, -6.4), (-14.6, -9.5), (-10.0, -13.6), (10.7, -13.6)]
    tier(S, F, top, y(17.0), y(25.0), set(range(10)), parapet=0.5)
    mast(f, F(-8, 1.5), y(24.5), y(30.0), r=0.05)
    canopy(S, F, y)
    name_plate(S, F(-17.8, -27.3), F(-26.2, -36.7), y)
    for u, v in ((3, 5), (-6, -4), (8, -6)):
        f.box(F.at(u, v, y(25.1)), (2.4, 1.2, 1.8), yaw=F.heading, color=(196, 196, 190), mat=PAINT)
    hull = [(30.3, 56.4), (-29.0, 56.4), (-29.0, 40.0), (-13.8, 22.8), (-26.4, 9.9), (-26.4, -9.9), (-13.8, -22.8), (-29.0, -40.0), (-29.0, -56.4), (30.3, -56.4), (30.2, -40.5), (20.8, -21.0), (20.8, 21.0), (30.2, 40.5)]
    S.place("sj-hospital", "St. Jude Children’s Research Hospital", "Danny Thomas opened the hospital on 4 February 1962. No family receives a bill for treatment, travel, housing or food.", [F(*p) for p in hull], g, y(25))


def bridge_window(b, a, c, y, dark=False):
    """Six red-framed panes bent round a blank panel like a bridge, the hospital's most typical window."""
    a, c = np.asarray(a, float), np.asarray(c, float)
    t = (c - a) / np.linalg.norm(c - a)
    m = (a + c) / 2
    n = out_of(t)
    at = lambda s, k, o: up(m + t * s + n * o, y + k)

    def pane(s0, s1, k0, k1, cols, rows):
        b.flat([at(s0, k0, 0.03), at(s1, k0, 0.03), at(s1, k1, 0.03), at(s0, k1, 0.03)], [(0, 1, 2, 3)], color=(24, 26, 30) if dark else (52, 116, 176), mat=MATTE if dark else GLASS)
        if dark:
            return
        for i in range(cols + 1):
            s = s0 + (s1 - s0) * i / cols
            b.beam(at(s, k0, 0.05), at(s, k1, 0.05), 0.09, 0.09, up=(n[0], 0, -n[1]), color=FRAME, mat=PAINT)
        for j in range(rows + 1):
            k = k0 + (k1 - k0) * j / rows
            b.beam(at(s0, k, 0.05), at(s1, k, 0.05), 0.09, 0.09, up=(0, 1, 0), color=FRAME, mat=PAINT)

    if dark:
        return pane(-0.7, 0.7, -1.0, 1.0, 1, 1)
    pane(-1.9, -0.95, -1.4, 0.35, 1, 2)
    pane(0.95, 1.9, -1.4, 0.35, 1, 2)
    pane(-1.9, 1.9, 0.35, 1.35, 4, 1)


def name_plate(S, a, c, y):
    """The hospital's sign by the drive: child and name on a cream slab in front of a red-framed window."""
    b, f = S.main, S.fine
    a, c = np.asarray(a, float), np.asarray(c, float)
    t = (c - a) / np.linalg.norm(c - a)
    m, n = (a + c) / 2, out_of(t)
    at = lambda s, k, o: up(m + t * s + n * o, y(k))
    b.flat([at(-3.2, 2.6, 0.04), at(3.2, 2.6, 0.04), at(3.2, 6.0, 0.04), at(-3.2, 6.0, 0.04)], [(0, 1, 2, 3)], color=(40, 74, 78), mat=GLASS)
    for s in (-3.2, -1.6, 0.0, 1.6, 3.2):
        b.beam(at(s, 2.6, 0.06), at(s, 6.0, 0.06), 0.1, 0.1, up=(n[0], 0, -n[1]), color=FRAME, mat=PAINT)
    for k in (2.6, 4.9, 6.0):
        b.beam(at(-3.2, k, 0.06), at(3.2, k, 0.06), 0.1, 0.1, color=FRAME, mat=PAINT)
    post(b, m - t * 1.35 + n * 0.1, m + t * 1.35 + n * 0.1, y(2.4), y(4.9), 0.12, 0.1, color=CREAM, mat=CONCRETE)
    r = (t[0], 0, -t[1])
    plate(f, child(0.95), at(0, 3.75, 0.23), r, depth=0.03, color=(190, 34, 40), mat=PAINT)
    f.text("St. Jude Children’s", at(0, 3.32, 0.23), right=r, cap=0.2, font="bitter", weight=700, depth=0.02, color=(40, 40, 42))
    f.text("Research Hospital", at(0, 2.96, 0.23), right=r, cap=0.2, font="bitter", weight=700, depth=0.02, color=(40, 40, 42))


def canopy(S, F, y):
    """Glass gable on tan posts over the drive, everything that is steel painted red."""
    b, f = S.main, S.fine
    u0, u1, w, e, r = -34.6, -26.4, 3.5, 4.4, 7.1
    red = {"color": (178, 34, 40), "mat": PAINT}
    pane = {"color": (74, 88, 92), "mat": GLASS}
    for s in (-1, 1):
        q = [F.at(u0, s * w, y(e)), F.at(u1, s * w, y(e)), F.at(u1, 0, y(r)), F.at(u0, 0, y(r))]
        b.flat(q, [(0, 1, 2, 3), (3, 2, 1, 0)], **pane)
        q = [F.at(u0, s * w, y(e - 1.2)), F.at(u1, s * w, y(e - 1.2)), F.at(u1, s * w, y(e)), F.at(u0, s * w, y(e))]
        b.flat(q, [(0, 1, 2, 3), (3, 2, 1, 0)], **pane)
        for k in range(7):
            u = u0 + (u1 - u0) * k / 6
            d = 0.42 if k == 0 else 0.11
            b.beam(F.at(u, s * w, y(e)), F.at(u, 0, y(r)), d, d, **red)
            b.beam(F.at(u, s * w, y(e - 1.2)), F.at(u, s * w, y(e)), d, d, up=(1, 0, 0), **red)
        for h, d in ((e - 1.2, 0.3), (e, 0.14)):
            b.beam(F.at(u0, s * w, y(h)), F.at(u1, s * w, y(h)), d, d, **red)
        for u in (u0 + 0.7, u0 + 5.0):
            b.box(F.at(u, s * (w - 0.6), y(1.3)), (1.0, 3.8, 1.0), yaw=F.heading, color=TAN, mat=CONCRETE)
    b.beam(F.at(u0, -w, y(e - 1.2)), F.at(u0, w, y(e - 1.2)), 0.42, 0.42, **red)
    b.beam(F.at(u0, 0, y(r)), F.at(u1, 0, y(r)), 0.16, 0.16, **red)
    # The gable's glass and its crossed bars.
    q = [F.at(u0 + 0.1, v, y(k)) for v, k in ((w, e - 1.2), (-w, e - 1.2), (-w, e), (0, r), (w, e))]
    b.flat(q, [(0, 1, 2, 3, 4), (4, 3, 2, 1, 0)], **pane)
    for s in (-1, 1):
        f.beam(F.at(u0, s * w, y(e - 1.0)), F.at(u0, -s * 1.4, y(r - 1.1)), 0.12, 0.12, **red)
        f.beam(F.at(u0, s * 1.7, y(e - 1.1)), F.at(u0, s * 1.7, y(r - 1.4)), 0.10, 0.10, up=(1, 0, 0), **red)
    for u in (u0 + 2.6, u0 + 6.2):
        f.box(F.at(u, 0, y(e - 0.9)), (0.6, 0.1, 0.6), color=(255, 226, 186), mat=LAMP, light=1.3, prog=WITH_LAMPS)


def middle(S):
    """Low roofs between the hospital and the research blocks, and the tower that carries the name."""
    H = S.frame(1590, 905, 19)
    g = level(71.0)
    b, f = S.on(g)
    y = lambda k: g + k
    pat = b.glazing(bay=4.2, storey=4.6, w=2.6, h=2.0, recess=0.15, mull=(1.3, 0), bar=0.06, frame=(120, 118, 114), glass=(40, 66, 76), mirror=0.4, blinds=0.4, use=HOSPITAL, seed=0.81)

    def low(box, h, part=0, wall=ROSE, color=ROOF, holes=()):
        r = H.rect(*box) if len(box) == 4 and not isinstance(box[0], tuple) else [H(*p) for p in box]
        q = ccw(r)
        front(b, [*q, q[0]], g - 1.5, y(h), part=part, rows=1 if part else None, color=wall, mat=CONCRETE)
        roof(b, q, y(h - 0.6), parapet=0.6, wall=wall, color=color, holes=[ccw([H(*p) for p in k]) for k in holes])

    low((-38, -28, -20, 10), 10.0, pat, CREAM)
    low((-26, 44, -11, 75), 5.0, pat)
    low((-20, 22, 36, 65), 5.4, pat)
    low((7, 33, 24, 52), 9.8)
    low((9, -27, 36, 33), 5.0)
    low((-26, -72, 10, -36), 5.4, pat)
    low((-14, -60, -3, -53), 9.3)
    low((14, -42, 35, -27), 4.8)
    low((31, -50, 37, -30), 7.6, pat)
    low((117, -9, 123.5, 0), 6.0, pat)
    for u, v in ((13.5, 25), (23.5, 25), (13.5, 15.5), (23.5, 15.5)):
        q = [H.at(u + du, v + dv, y(5.1)) for du, dv in ((2.7, 0), (0, 2.7), (-2.7, 0), (0, -2.7))]
        b.flat([*q, H.at(u, v, y(7.0))], [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4)], color=(34, 58, 84), mat=GLASS)
    # The cafe: a wide low roof with a ridge and a round end.
    ring = [(36, 30), (62, 30), (71, 37.5), (76, 48), (76, 57), (71.5, 65), (64, 70), (54, 71), (36, 71)]
    q = ccw([H(*p) for p in ring])
    glass = b.glazing(bay=2.2, storey=4.6, w=2.1, h=3.6, recess=0.1, mull=(1.05, 1.2), bar=0.06, frame=(120, 40, 44), glass=(30, 46, 52), mirror=0.3, blinds=0.1, use=HOSPITAL, seed=0.22, level=0.03, cool=0.2)
    front(b, [*q, q[0]], g - 1.5, y(4.6), part=glass, rows=1, **PINK)
    front(b, [*q, q[0]], y(4.6), y(5.5), **PINK)
    lid(b, grow(q, 0.8), y(5.5), color=ROOF)
    ridge = [H.at(43, 38, y(7.9)), H.at(64, 61, y(7.9))]
    p = [H.at(u, v, y(5.6)) for u, v in ((37, 44), (49, 32), (72, 57), (60, 69))]
    b.flat([p[1], p[2], ridge[1], ridge[0]], [(0, 1, 2, 3)], color=ROOF)
    b.flat([p[3], p[0], ridge[0], ridge[1]], [(0, 1, 2, 3)], color=ROOF)
    b.flat([p[0], p[1], ridge[0]], [(0, 1, 2)], color=ROOF)
    b.flat([p[2], p[3], ridge[1]], [(0, 1, 2)], color=ROOF)
    # Old curved passage to the laboratories.
    a = [H(*p) for p in smooth([(-60.0, 43.0), (-55.0, 58.0), (-47.5, 71.0), (-41.0, 80.0)], 5.0)]
    c = [H(*p) for p in smooth([(-53.5, 41.0), (-48.5, 55.0), (-41.5, 67.0), (-35.5, 75.0)], 5.0)]
    for line in (a[::-1], c):
        front(b, line, g - 1.5, y(9.6), part=glass, rows=2, **PINK)
        front(b, line, y(9.6), y(10.0), **PINK)
    for end in ((a[0], c[0]), (c[-1], a[-1])):
        front(b, end, g - 1.5, y(10.0), **PINK)
    roof(b, a + c[::-1], y(9.6), parapet=0.4, wall=ROSE)
    equipment(f, H.rect(-18, 24, 6, 63), y(4.8), seed=8, density=0.9)
    equipment(f, H.rect(10, -26, 35, 12), y(4.4), seed=9, density=0.6, big=False)
    name_tower(S, H, g, y)
    for id, name, r in (("sj-kay-cafe", "Kay Kafe", [H(*p) for p in ring]),):
        S.place(id, name, "The campus dining hall, where patients, families, doctors and visitors eat together.", r, g, y(8))
    for box in ((-38, -28, 36, 10), (-26, 44, -11, 75), (-20, 22, 36, 65), (9, -27, 36, 33), (-26, -72, 37, -27)):
        S.clear(H.rect(*box))


def north_end(S, H, y):
    """The blank end wall of the tower: the praying child on a paler panel, a deep recess below it, the tower's name."""
    b, f = S.main, S.fine
    right = (-H.u[0], 0, H.u[1])
    at = lambda s, h: H.at(5.6 - s, 22.0, y(h))
    panel = shapely.box(-5.2, -3.0, 5.2, 11.9)
    plate(b, panel, at(12.0, 18.7), right, depth=0.03, color=(230, 216, 204), mat=CONCRETE)
    plate(b, child(11.4), at(11.6, 18.7), right, depth=0.05, color=(112, 34, 44), mat=PAINT)
    plate(b, shapely.box(-4.5, 0.4, 4.5, 11.6), at(13.0, 0.0), right, depth=0.03, color=(74, 62, 58), mat=CONCRETE, ao=0.35)
    plate(b, shapely.box(-4.5, 0.4, -3.6, 11.6), at(13.0, 0.0), right, depth=0.05, color=(150, 134, 122), mat=CONCRETE, ao=0.6)
    for k, words in enumerate(("Richard C. Shadyac", "ALSAC Tower")):
        f.text(words, at(20.8, 10.9 - 0.85 * k), right=right, cap=0.5, font="eb-garamond", weight=700, depth=0.04, color=(70, 58, 56), mat=PAINT)


def name_tower(S, H, g, y):
    """Slab of eight floors with steel frames along both long sides of its roof and the hospital's name below them."""
    b, f = S.main, S.fine
    curtain = b.glazing(bay=1.65, storey=4.52, w=1.65, h=4.52, recess=0.0, mull=(0, 1.507), bar=0.05, frame=(150, 158, 156), glass=(44, 70, 74), mirror=0.45, blinds=0.35, use=OFFICE, seed=0.66)
    end = b.glazing(bay=4.2, storey=4.1, w=1.7, h=1.8, recess=0.2, mull=(0.85, 0), bar=0.07, frame=(110, 108, 104), glass=(44, 66, 78), mirror=0.4, blinds=0.4, use=OFFICE, seed=0.41)
    r = [H(9.0, -29.5), H(9.0, 16.0), H(5.6, 16.0), H(5.6, 22.0), H(-20.0, 22.0), H(-20.0, 16.0), H(-23.0, 16.0), H(-23.0, -29.5), H(-20.0, -29.5), H(-20.0, -36.0), H(5.6, -36.0), H(5.6, -29.5)]
    cream = {"color": WALL, "mat": CONCRETE}
    for i in range(12):
        a, c = r[i], r[(i + 1) % 12]
        if i in (0, 6):
            # One sheet of glass between two solid ends, the wider one to the south.
            u = 9.0 if i == 0 else -23.0
            q = [H(u, v) for v in ((-29.5, -24.6, 13.0, 16.0) if i == 0 else (16.0, 13.0, -24.6, -29.5))]
            front(b, [a, c], g - 1.5, y(8.9), **cream)
            for k in range(3):
                front(b, [q[k], q[k + 1]], y(8.9), y(31.5), part=curtain if k == 1 else 0, rows=5, **cream)
            front(b, [a, c], y(31.5), y(38.2), **cream)
        else:
            front(b, [a, c], g - 1.5, y(1.2), **cream)
            front(b, [a, c], y(1.2), y(34.0), part=end if i in (3, 9) else 0, rows=8, **cream)
            front(b, [a, c], y(34.0), y(34.9), **cream)
    inner = [H(5.6, -36), H(5.6, 22), H(-20, 22), H(-20, -36)]
    roof(b, r, y(34.0), parapet=0.9, wall=WALL, color=(70, 74, 80))
    white = {"color": (236, 236, 232), "mat": PAINT}
    for u0, u1 in ((5.0, 9.0), (-23.0, -19.0)):
        back = u0 if u0 > 0 else u1
        b.beam(H.at(back, -29.5, y(37.9)), H.at(back, 16.0, y(37.9)), 0.45, 0.5, **white)
        wall = u1 if u0 > 0 else u0
        inside = sorted((wall - np.sign(wall) * 0.35, wall - np.sign(wall) * 0.02))
        b.prism(shapely.Polygon(H.rect(inside[0], -29.5, inside[1], 16.0)), y(34.0), y(38.2), color=(214, 208, 196), mat=CONCRETE, ao=0.8)
        for k in range(11):
            v = -29.5 + 45.5 * k / 10
            b.beam(H.at(u0, v, y(37.9)), H.at(u1, v, y(37.9)), 0.4, 0.45, **white)
            b.box(H.at(back, v, y(36.0)), (0.35, 3.6, 0.35), yaw=H.heading, **white)
            if k < 10 and k % 2 == 0:
                v1 = v + 4.55
                b.beam(H.at(u0, v, y(37.95)), H.at(u1, v1, y(37.95)), 0.28, 0.3, **white)
                b.beam(H.at(u1, v, y(37.95)), H.at(u0, v1, y(37.95)), 0.28, 0.3, **white)
    for u, sign in ((9.0, 1), (-23.0, -1)):
        right = (H.v[0] * sign, 0, -H.v[1] * sign)
        for words, wide, base, gap in ((NAME, 32.9, 35.0, 0.05), ("Danny Thomas, Founder", 15.7, 32.5, 0.1)):
            cap = wide / text_length(words, 1.0, "bitter", 700, gap)
            b.text(words, H.at(u, -6.0, y(base)), right=right, cap=cap, font="bitter", weight=700, spacing=gap * cap, depth=0.3, **LETTERS)
    north_end(S, H, y)
    equipment(f, inner, y(34.0), seed=31, density=0.8)
    for u in (-16, 0):
        f.box(H.at(u, 19.5, y(35.3)), (4.0, 2.4, 3.6), yaw=H.heading, color=(226, 224, 216), mat=PAINT)
    S.place("sj-alsac-tower", "Richard C. Shadyac ALSAC Tower", "Eight floors in the middle of the campus. The hospital’s name stands in red letters on both long sides.", r, g, y(38))


def research(S):
    """Danny Thomas Research Center: a square block with stepped corners and a row of glass pyramids in its roof."""
    H = S.frame(1590, 905, 19)
    g = level(71.0)
    b, f = S.on(g)
    y = lambda k: g + k
    # The laboratories of the long sides empty in the evening, the rooms at the corners work through the night.
    punched = b.glazing(bay=2.9, storey=4.6, w=1.5, h=1.9, recess=0.25, mull=(0, 0), bar=0.07, frame=(110, 108, 104), glass=(34, 74, 92), mirror=0.5, blinds=0.35, use=OFFICE, seed=0.19)
    ribbon = b.glazing(bay=2.4, storey=4.6, w=2.4, h=1.7, recess=0.25, mull=(1.2, 0), bar=0.06, frame=(110, 108, 104), glass=(34, 74, 92), mirror=0.5, blinds=0.35, use=HOSPITAL, seed=0.29)
    wide = b.glazing(bay=6.4, storey=4.6, w=4.5, h=2.2, recess=0.25, mull=(2.25, 1.1), bar=0.06, frame=(70, 84, 90), glass=(30, 82, 108), mirror=0.55, blinds=0.35, use=OFFICE, seed=0.39)
    core = [(56, -35), (104, -35), (104, -24), (112, -24), (112, 11), (104, 11), (104, 22), (56, 22), (56, 11), (45, 11), (45, -24), (56, -24)]
    q = [H(*p) for p in core]
    for i in range(12):
        a, c = q[i], q[(i + 1) % 12]
        lng = i in (0, 3, 6, 9)
        front(b, [a, c], g - 1.5, y(0.8), **PINK)
        front(b, [a, c], y(0.8), y(28.4), part={0: wide, 6: wide, 3: punched, 9: punched}.get(i, 0), rows=6, **PINK)
        front(b, [a, c], y(28.4), y(30.9), **PINK)
        if lng:
            ledge(b, [a, c], y(28.2), y(28.6), 0.25, **PINK)
    roof(b, q, y(30.0), parapet=0.9, wall=ROSE, holes=[H.rect(69, -11.5, 90, -1.5)])
    for r in ([(56, 11), (56, 22), (48, 22), (45, 18.5), (45, 11)], [(104, 22), (104, 11), (115.5, 11), (115.5, 18.5), (112, 22)], [(45, -24), (45, -31), (49, -35), (56, -35), (56, -24)], [(104, -24), (104, -35), (112, -35), (115.5, -31.5), (115.5, -24)]):
        p = ccw([H(*k) for k in r])
        front(b, [*p, p[0]], g - 1.5, y(1.2), **PINK)
        front(b, [*p, p[0]], y(1.2), y(24.2), part=ribbon, rows=5, **PINK)
        front(b, [*p, p[0]], y(24.2), y(25.6), **PINK)
        roof(b, p, y(24.8), parapet=0.8, wall=ROSE)
    # Pyramids of blue glass over the hall.
    steel = {"color": (150, 84, 74), "mat": PAINT}
    front(b, [*ccw(H.rect(69, -11.5, 90, -1.5)), ccw(H.rect(69, -11.5, 90, -1.5))[0]], y(30.0), y(30.8), **steel)
    for k in range(4):
        u0, u1 = 69 + k * 5.25, 69 + (k + 1) * 5.25
        a, c, d, e = (H.at(u, v, y(30.8)) for u, v in ((u0, -11.5), (u1, -11.5), (u1, -1.5), (u0, -1.5)))
        m0, m1 = H.at((u0 + u1) / 2, -9.3, y(32.9)), H.at((u0 + u1) / 2, -3.7, y(32.9))
        b.flat([a, c, d, e, m0, m1], [(0, 1, 4), (1, 2, 5, 4), (2, 3, 5), (3, 0, 4, 5)], color=(52, 104, 136), mat=GLASS)
        for p, r in ((a, m0), (c, m0), (d, m1), (e, m1), (m0, m1)):
            b.beam(p, r, 0.16, 0.16, **steel)
    for u0, v0 in ((52, 3.5), (94, 3.5), (52, -22.5), (94, -22.5)):
        r = H.rect(u0, v0, u0 + 10.5, v0 + 7.0)
        front(b, [*r, r[0]], y(30.0), y(31.2), color=(224, 198, 186), mat=CONCRETE)
        lid(b, r, y(31.2), color=(222, 200, 188))
        for i in range(3):
            for j in range(2):
                f.lathe([(0.75, 0), (0.75, 0.9), (0.55, 0.9)], center=H.at(u0 + 1.8 + i * 3.0, v0 + 1.8 + j * 3.4, y(31.2)), sides=10, color=(150, 152, 152), mat=PAINT)
    for k in range(18):
        for v in (1.0, -14.0):
            f.box(H.at(53.5 + k * 3.0, v, y(30.35)), (0.6, 0.7, 0.6), yaw=H.heading, color=(140, 140, 138), mat=PAINT)
    # Red canopy along the walk on the south side.
    ledge(b, [H(47, -36.2), H(74, -36.2)], y(3.4), y(3.8), 3.2, color=(196, 40, 52), mat=PAINT)
    for k in range(6):
        f.tube([H.at(48 + k * 5, -39.0, g - 0.3), H.at(48 + k * 5, -39.0, y(3.4))], 0.09, sides=6, color=RED, mat=PAINT)
    S.place("sj-dtrc", "Danny Thomas Research Center", "Laboratories round a glass-roofed hall, named after the hospital’s founder.", H.rect(45, -35, 115.5, 22), g, y(33))


def pinkel(S):
    """Donald P. Pinkel Research Tower: tan frames round large windows, louvred plant floors, a round east end."""
    H = S.frame(1590, 905, 19)
    g = level(70.1)
    b, f = S.on(g)
    y = lambda k: g + k
    upper = b.glazing(bay=6.6, storey=4.6, w=4.5, h=2.35, recess=0.3, mull=(2.25, 1.17), bar=0.06, frame=(56, 74, 84), glass=(24, 92, 122), mirror=0.6, blinds=0.35, use=OFFICE, seed=0.55)
    narrow = b.glazing(bay=6.6, storey=5.95, w=4.6, h=1.25, lift=0.9, recess=0.3, mull=(1.53, 0), bar=0.05, frame=(56, 74, 84), glass=(24, 92, 122), mirror=0.6, blinds=0.35, use=HOSPITAL, seed=0.65)
    small = b.glazing(bay=3.3, storey=5.95, w=1.25, h=1.35, lift=0.9, recess=0.3, bar=0.05, frame=(56, 74, 84), glass=(24, 92, 122), mirror=0.6, blinds=0.35, use=HOSPITAL, seed=0.75)
    shop = b.glazing(bay=6.6, storey=5.6, w=4.8, h=4.3, lift=-0.3, recess=0.5, mull=(1.6, 2.1), bar=0.07, frame=(60, 80, 84), glass=(40, 78, 80), mirror=0.3, blinds=0.0, use=HOSPITAL, seed=0.85, level=0.03)
    stone = {"color": (206, 176, 154), "mat": CONCRETE}
    dark = {"color": (186, 154, 134), "mat": CONCRETE}
    u0, u1, vs, vn = 137.0, 187.0, -31.0, 20.0

    def long_side(a, c):
        """Seven bays: the outer two flat with small windows, the inner five deep between pilasters with louvres."""
        a, c = np.asarray(a, float), np.asarray(c, float)
        at = lambda k: a + (c - a) * k / 7.0
        front(b, [a, c], y(37.0), y(50.8), part=upper, rows=3, cols=7, **stone)
        front(b, [a, c], y(50.8), y(52.6), **stone)
        for i, k in ((0, 1), (6, 7)):
            front(b, [at(i), at(k)], g - 1.5, y(1.2), **stone)
            front(b, [at(i), at(k)], y(1.2), y(30.95), part=small, rows=5, cols=2, **stone)
            front(b, [at(i), at(k)], y(30.95), y(37.0), **stone)
        front(b, [at(1), at(6)], g - 1.5, y(0.2), **stone)
        front(b, [at(1), at(6)], y(0.2), y(6.0), part=shop, rows=1, cols=5, **dark)
        front(b, [at(1), at(6)], y(6.0), y(29.8), part=narrow, rows=4, cols=5, color=(222, 198, 180), mat=CONCRETE)
        front(b, [at(1), at(6)], y(29.8), y(37.0), color=(150, 128, 112), mat=CORRUGATED, ao=0.8)
        t = (c - a) / np.linalg.norm(c - a)
        for k in range(1, 7):
            post(b, at(k) - t * 0.95, at(k) + t * 0.95, g - 1.0, y(37.0), 0.55, **dark)
        ledge(b, [at(1), at(6)], y(36.3), y(37.2), 0.55, **dark)
        for k in range(1, 7):
            post(b, at(k) - t * 0.4, at(k) + t * 0.4, y(37.2), y(52.6), 0.18, **stone)

    long_side(H(u1, vn), H(u0, vn))
    long_side(H(u0, vs), H(u1, vs))
    for a, c in ((H(u0, vn), H(u0, 0.0)), (H(u0, -11.0), H(u0, vs))):
        front(b, [a, c], g - 1.5, y(1.2), **stone)
        front(b, [a, c], y(1.2), y(37.0), part=small, rows=6, **stone)
        front(b, [a, c], y(37.0), y(50.8), part=upper, rows=3, **stone)
        front(b, [a, c], y(50.8), y(52.6), **stone)
    ring = [H(u0, vs), H(u1, vs), H(u1, vn), H(u0, vn)]
    core = H.rect(u0, -20.5, 188.0, 10.5)
    roof(b, ring, y(51.8), parapet=0.8, wall=stone["color"], holes=[grow(core, -0.2)])
    # Plant floor over the middle, two rows of cooling towers sunk between louvred walls beside it.
    front(b, [*core, core[0]], y(51.0), y(58.6), **stone)
    roof(b, core, y(57.9), parapet=0.7, wall=stone["color"])
    for v0, v1, line in ((10.5, 19.6, (H(178.8, 19.6), H(144.6, 19.6))), (-30.6, -20.5, (H(144.6, -30.6), H(178.8, -30.6)))):
        r = H.rect(144.6, v0, 178.8, v1)
        front(b, [*r, r[0]], y(51.8), y(58.4), color=(196, 158, 122), mat=CORRUGATED)
        a, c = (np.asarray(p, float) for p in line)
        t = (c - a) / np.linalg.norm(c - a)
        for k in range(6):
            p = a + (c - a) * k / 5
            p = p + t * (0.8 if k == 0 else -0.8 if k == 5 else 0)
            post(b, p - t * 0.8, p + t * 0.8, y(51.0), y(58.9), 0.3, **dark)
        ledge(b, [a, c], y(58.0), y(58.9), 0.3, 0.2, rear=True, **dark)
        inner = H.rect(145.4, v0 + 0.8, 178.0, v1 - 0.8)
        roof(b, r, y(56.0), parapet=2.4, thick=0.8, wall=(206, 178, 158), color=(146, 146, 142), holes=[])
        m = (v0 + v1) / 2
        for u in (151.0, 164.5):
            fans(b, H, u, m - 4.0, u + 7.6, m + 4.0, y(56.1), 2, 1, r=1.95, h=1.6)
        f.box(H.at(160.8, m, y(56.9)), (3.6, 1.5, 6.2), yaw=H.heading, color=(200, 200, 194), mat=PAINT)
    # Spine: a higher strip that also bridges to the research center, three rows of hooded vents on it.
    r = H.rect(123.5, -11.0, 190.0, 0.0)
    front(b, [*r, r[0]], y(51.0), y(61.2), **stone)
    front(b, [H(137, 0), H(123.5, 0), H(123.5, -11), H(137, -11)], g - 1.5, y(51.0), part=small, rows=8, **stone)
    roof(b, r, y(60.6), parapet=0.6, wall=stone["color"])
    for i in range(16):
        for j in range(3):
            f.box(H.at(139.5 + i * 2.85, -3.0 - j * 1.9, y(60.95)), (0.9, 0.7, 0.8), yaw=H.heading, color=(110, 96, 84), mat=PAINT)
    # Low parts on both sides.
    for box, h in (((123, -25, 137, -11), 6.0), ((123, 0, 137, 12), 6.0), ((145, -35, 178, -31), 5.9), ((145, -40, 164, -35), 4.8)):
        r = H.rect(*box)
        front(b, [*r, r[0]], g - 1.5, y(h), part=0, **stone)
        roof(b, r, y(h - 0.5), parapet=0.5, wall=stone["color"])
    f.box(H.at(171, -38.0, y(1.6)), (7.0, 2.6, 2.4), yaw=H.heading, color=(38, 128, 118), mat=PAINT)
    round_end(S, H, g, y, stone, dark)
    hull = [(u0, vs), (u1, vs), (191, -20), (195.5, -5), (195.5, 3), (190, 12), (u1, vn), (u0, vn), (123.5, 0), (123.5, -11)]
    S.place("sj-pinkel", "Donald P. Pinkel Research Tower", "The hospital’s main research tower, 61 metres to the top of its spine. Since 2017 it bears the name of Donald Pinkel, the first director.", [H(*p) for p in hull], g, y(61), also=[H.rect(123, -40, 178, 12)])


def round_end(S, H, g, y, stone, dark):
    """East end: four ribbons of green glass bent round a bow above a blank stone drum."""
    b = S.main
    line = [H(*p) for p in smooth([(187.0, -21.0), (191.2, -17.0), (194.2, -11.0), (195.6, -4.5), (195.2, 2.0), (192.6, 8.0), (187.0, 13.0)], 2.6)]
    glass = b.glazing(bay=1.5, storey=4.6, w=1.5, h=3.0, recess=0.1, mull=(0, 0), bar=0.07, frame=(24, 70, 84), glass=(16, 84, 92), mirror=0.6, blinds=0.2, use=HOSPITAL, seed=0.12)
    tall = b.glazing(bay=4.4, storey=5.8, w=2.0, h=1.6, recess=0.25, mull=(1.0, 0), bar=0.06, frame=(56, 74, 84), glass=(24, 92, 122), mirror=0.6, blinds=0.35, use=HOSPITAL, seed=0.5)
    front(b, line, g - 1.5, y(4.0), **stone)
    front(b, line[::2] + ([line[-1]] if len(line) % 2 == 0 else []), y(4.0), y(33.0), part=tall, rows=5, **stone)
    front(b, line, y(33.0), y(51.4), part=glass, rows=4, **stone)
    front(b, line, y(51.4), y(52.6), **stone)
    lid(b, line + [H(187.0, 13.0), H(187.0, -21.0)], y(52.2), color=ROOF)
    for a, c in ((H(187, -31), H(187, -21)), (H(187, 13), H(187, 20))):
        front(b, [a, c], g - 1.5, y(52.6), **stone)


def plant(S):
    """Energy plant beside the railway: a row of five cooling cells with their fans stands on the roof behind a low screen."""
    H = S.frame(1590, 905, 19)
    g = level(70.0)
    b, f = S.on(g)
    y = lambda k: g + k
    pink, louvre = {"color": (206, 176, 158), "mat": CONCRETE}, {"color": (214, 196, 178), "mat": CORRUGATED}
    r = [H(*p) for p in ((133, -72), (165, -72), (168, -69), (168, -56), (165, -53), (133, -53), (130, -56), (130, -69))]
    front(b, [*r, r[0]], g - 1.5, y(11.8), **pink)
    front(b, [*r, r[0]], y(11.8), y(15.4), **louvre)
    ledge(b, [r[4], r[5]], y(11.4), y(12.0), 0.5, color=(150, 52, 62), mat=PAINT)
    roof(b, r, y(13.0), parapet=2.4, thick=0.4, wall=louvre["color"], color=(120, 120, 116), mat=CORRUGATED)
    cells = H.rect(131.2, -67.6, 167.4, -57.0)
    front(b, [*cells, cells[0]], y(13.0), y(18.2), **louvre)
    lid(b, cells, y(18.2), color=(150, 148, 142))
    for k in range(5):
        c = H.at(134.8 + k * 7.25, -62.6, y(18.2))
        b.lathe([(2.9, 0), (2.9, 1.7), (2.65, 2.1), (2.5, 2.1), (2.35, 1.2)], center=c, sides=18, color=(206, 208, 204), mat=PAINT)
        b.lathe([(2.4, 1.0), (0, 1.0)], center=c, sides=18, color=(40, 42, 44))
        for i in range(6):
            a = i * np.pi / 3 + k * 0.4
            d = np.array([np.cos(a), 0, np.sin(a)])
            b.beam(np.add(c, (0, 1.5, 0)), np.add(c, d * 2.3 + (0, 1.5, 0)), 0.75, 0.06, color=(226, 226, 222), mat=PAINT)
    more = []
    for q, h in ((H.rect(147, -77.6, 160.4, -72), 12.8), (H.rect(160.4, -77.6, 168.4, -69), 6.8)):
        front(b, [*q, q[0]], g - 1.5, y(h), **pink)
        roof(b, q, y(h - 0.6), parapet=0.6, wall=pink["color"])
        more.append(q)
    S.place("sj-energy-plant", "St. Jude energy plant", "Central plant of the campus, with five big cooling fans on its roof.", r, g, y(20.4), also=more)
def build(S):
    care(S)
    middle(S)
    research(S)
    pinkel(S)
    plant(S)
