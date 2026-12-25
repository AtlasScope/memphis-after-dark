"""Inspiration4 Advanced Research Center: ribbons of green glass round a curved front, over a colonnade with a red band."""
import numpy as np
import shapely

from kit import *  # noqa: F403

PINK = (222, 198, 182)
STOREY = 4.6
BASE = 2 * STOREY
JOINT, BAY = 33.0, 11.1  # metres along the west front: the dark joint, and the piers that are counted from it


def bands(b, line, y0, floors, pat, storey=STOREY, sill=1.05, head=3.45, out=0.22, color=PINK, last=None, **kw):
    """Ribbon windows between precast bands that stand a hand's breadth in front of the glass. pat: one pattern, or one a floor."""
    top = y0 + floors * storey
    each = pat if isinstance(pat, (list, tuple)) else None
    for k in range(floors if each else 1):
        front(b, line, y0 + k * storey, y0 + (k + 1) * storey if each else top, part=each[k % len(each)] if each else pat, rows=1 if each else floors, color=(70, 84, 82), mat=PAINT)
    for k in range(floors + 1):
        lo = y0 if k == 0 else y0 + (k - 1) * storey + head
        hi = top + (last or 0) if k == floors else y0 + k * storey + sill
        ledge(b, line, lo, hi, out, back=0.05, rear=k == floors and bool(last), color=color, mat=CONCRETE, **kw)
    return b


def ribbon(b, use=HOSPITAL, storey=STOREY, seed=0.4, glass=(30, 88, 76), frame=(22, 58, 62), mirror=0.42, bay=3.0, cool=0.9):
    return b.glazing(bay=bay, storey=storey, w=bay, h=storey, recess=0.0, mull=(bay / 2, 0), bar=0.05, frame=frame, glass=glass, mirror=mirror, blinds=0.62, use=use, seed=seed, cool=cool)


def build(S):
    F = S.frame(1845, 1017, -17.2)
    g = level(69.7)
    b, f = S.on(g)
    y = lambda k: g + k
    top = BASE + 6 * STOREY
    # Laboratories go dark in the evening, two of the floors stay lit all night.
    lab, night = ribbon(b, OFFICE), ribbon(b, HOSPITAL, seed=0.47)
    pat = [lab, night, lab, lab, night, lab]
    west = smooth([(-66.5, 35.4), (-71.5, 32.4), (-74.9, 27), (-76, 20), (-75, 13.5), (-71.5, 6), (-67.2, -2.5), (-60.8, -13.3), (-53.3, -24), (-45, -35), (-37.3, -45)], 3.0)
    W = [F(*p) for p in west]
    bands(b, W, y(BASE), 6, pat, last=1.2)
    for k in range(6):  # the lowest part of every ribbon is a darker pane
        ledge(b, W, y(BASE + k * STOREY + 1.05), y(BASE + k * STOREY + 1.62), 0.04, color=(14, 46, 50), mat=GLASS)
    # A dark upright joint where the round north end meets the long front.
    p, t = along(W, JOINT)
    post(b, p - t * 0.5, p + t * 0.5, y(BASE), y(top), 0.02, color=(16, 44, 48), mat=PAINT)
    post(b, p - t * 0.16, p + t * 0.16, y(BASE), y(top + 1.2), 0.30, color=(70, 52, 48), mat=PAINT)

    # South end: one sheet of glass from the canopy to the roof, closed by a thin precast wall and covered by a flat cap.
    curtain = b.glazing(bay=1.5, storey=STOREY, w=1.5, h=STOREY, recess=0.0, mull=(0, 2.3), bar=0.045, frame=(34, 58, 62), glass=(28, 54, 60), mirror=0.6, blinds=0.1, use=HOSPITAL, seed=0.71)
    s0, s1 = F(-37.3, -45), F(-31.4, -52.2)
    front(b, [s0, s1], y(BASE), y(top + 1.0), part=curtain, rows=6, color=(40, 60, 64), mat=PAINT)
    front(b, [s1, s0], y(top), y(top + 1.0), color=(40, 60, 64), mat=PAINT)
    post(b, F(-31.9, -51.6), F(-30.7, -53.0), g - 1.5, y(top + 1.2), 0.4, 0.5, rear=True, color=PINK, mat=CONCRETE)
    e = np.subtract(s1, s0) / np.hypot(*np.subtract(s1, s0))
    teal_ = {"color": (18, 52, 62), "mat": PAINT}
    post(b, np.add(s0, e * -0.7), np.add(s0, e * 0.7), y(BASE), y(top + 0.6), 0.55, **teal_)
    ledge(b, [np.add(s0, e * -0.7), np.add(s1, e * 1.0)], y(top - 0.2), y(top + 0.35), 1.7, 0.2, **teal_)

    # Two lab slabs, one storey taller for the plant, joined in the north-east.
    high = top + 4.4
    north = [(-70.0, 9.0), (22, 9.0), (24.7, 35.7), (-66.5, 35.7)]
    diag = [(-30.7, -52.2), (34.4, -7.2), (47.6, 7.2), (24.7, 35.7), (11, 16), (-39.5, -28.0)]
    for line in ([(24.7, 35.7), (-66.5, 35.7)], [(47.6, 7.2), (24.7, 35.7)], [(-30.7, -52.2), (34.4, -7.2)], [(34.4, -7.2), (47.6, 7.2)]):
        q = [F(*p) for p in line]
        front(b, q, g - 1.5, y(1.2), color=PINK, mat=CONCRETE)
        bands(b, q, y(0.0), 8, pat, last=0.0)
        front(b, q, y(top), y(high), color=PINK, mat=CONCRETE)
        louvre(b, q, y(top + 1.1), y(high - 0.9))
    for ring in (north, diag):
        q = [F(*p) for p in ring]
        front(b, [*ccw(q), ccw(q)[0]], y(top - 0.5), y(high), color=PINK, mat=CONCRETE)
        roof(b, q, y(high - 0.7), parapet=0.7, wall=PINK)
    # Caps over both ends of the front: thin roofs on posts, with an open trellis on the round one.
    cap(b, F, [(-41.0, -44.5), (-33.8, -53.4), (-24.6, -46.8), (-31.8, -37.6)], y(high - 0.2), y(high + 0.5))
    cap(b, F, [(-73.5, 10.0), (-62.0, 9.5), (-62.0, 31.0), (-71.8, 28.5)], y(high - 0.2), y(high + 0.5))
    for k in range(7):
        v = 9.5 + k * 2.9
        x = float(np.interp(v, [9.5, 14, 20, 27], [-73.0, -74.6, -75.2, -74.2]))
        b.beam(F.at(x, v, y(high - 0.5)), F.at(-64, v, y(high - 0.5)), 0.22, 0.4, color=(236, 230, 222), mat=PAINT)
        if k % 2 == 0:
            b.box(F.at(x + 0.6, v, y((top + high) / 2)), (0.55, high - top, 0.55), yaw=F.heading, color=PINK, mat=CONCRETE)
    # Roof terrace of the curved front and its glass balustrade.
    inner = [F(*p) for p in ((-61.0, 9.0), (-52.0, -7.5), (-43.5, -20.0), (-36.0, -30.0))]
    deck = W + [F(-31.4, -52.2)] + inner[::-1]
    lid(b, deck, y(top), color=(190, 176, 170), ao=0.9)
    rail = [(*q, y(top + 1.2)) for q in W[::3]] + [(*W[-1], y(top + 1.2))]
    railing(f, rail, h=0.55, post=2.4, kind="glass", color=(170, 176, 176))
    for u, v in ((-67.5, 5.0), (-65.0, 0.5), (-60.0, -8.5)):
        f.box(F.at(u, v, y(top + 0.4)), (3.6, 0.8, 1.6), yaw=F.heading + 1.05, color=(120, 122, 80), mat=PLANTING)

    # Behind it the atrium's glass comes down in steps to the court.
    teal = b.glazing(bay=2.4, storey=9.6, w=2.4, h=9.6, recess=0.0, mull=(1.2, 1.2), bar=0.09, frame=(190, 206, 204), glass=(16, 62, 70), mirror=0.5, blinds=0.0, use=HOSPITAL, seed=0.2, level=0.012)
    low = [F(*p) for p in ((-49.5, 9.0), (-44.0, -3.0), (-37.5, -14.0), (-31.0, -23.0))]
    for i in range(3):
        v = [up(inner[i + 1], y(top - 0.6)), up(inner[i], y(top - 0.6)), up(low[i], y(top - 9.0)), up(low[i + 1], y(top - 9.0))]
        n = np.cross(np.subtract(v[1], v[0]), np.subtract(v[2], v[0]))
        n /= np.linalg.norm(n)
        n = n if n[1] > 0 else -n
        w = float(np.linalg.norm(np.subtract(v[1], v[0])))
        cells = round(w / 2.4)
        order = [(0, 1, 2), (0, 2, 3)] if np.cross(np.subtract(v[1], v[0]), np.subtract(v[2], v[0])) @ n > 0 else [(0, 2, 1), (0, 3, 2)]
        b.add(v, np.tile(n, (4, 1)), order, uv=[(0, 9.6), (cells * 2.4, 9.6), (cells * 2.4, 0), (0, 0)], part=teal, color=(200, 206, 204), mat=PAINT)
    front(b, low[::-1], y(10), y(top - 9.0), part=teal, color=(200, 206, 204), mat=PAINT)
    court = [F(*p) for p in ((-49.5, 9.0), (-31.0, -23.0), (11, 16), (5, 9.0))]
    lid(b, court, y(10), color=ROOF, ao=0.7)
    for line in ([(-70, 9.0), (8, 9.0)], [(16, 19), (-39.5, -28.0)]):
        bands(b, [F(*p) for p in line], y(BASE), 6, pat)
    for u, v0, v1, w in ((-30.0, -14.0, 8.4, 9.0), (-4.0, 0.5, 8.4, 10.0)):
        skylight(b, F, u, v0, v1, w, y(10.0))

    colonnade_base(S, F, W + [s1], g, curtain)
    sign(S, W, y)
    vivarium(S, F, g, y, pat)
    hull = [*west, (-30.7, -52.2), (34.4, -7.2), (57.1, -42.5), (95.8, -13.0), (69.5, 21.2), (47.6, 7.2), (24.7, 35.7)]
    S.place("sj-inspiration4", "Inspiration4 Advanced Research Center", "Laboratories of St. Jude, opened in 2021 and named after the first all-civilian flight to orbit, which raised money for the hospital that year.", [F(*p) for p in hull], g, y(high))


def louvre(b, line, y0, y1):
    ledge(b, line, y0, y1, 0.06, color=(176, 158, 146), mat=CORRUGATED)


def cap(b, F, ring, y0, y1):
    """A flat roof that stands out over the wall below."""
    b.prism(shapely.Polygon(ccw([F(*p) for p in ring])), y0, y1, bottom=True, color=(226, 208, 194), mat=CONCRETE)


def skylight(b, F, u0, v0, v1, w, y):
    """Glass roof cut into triangles by white steel."""
    n = max(1, int(round((v1 - v0) / (w * 0.95))))
    d = (v1 - v0) / n
    white = {"color": (236, 236, 232), "mat": PAINT}
    front(b, [*F.rect(u0, v0, u0 + w, v1), F(u0, v0)], y, y + 1.6, **white)
    for k in range(n):
        a, c = v0 + k * d, v0 + (k + 1) * d
        q = [F.at(u0, a, y + 1.6), F.at(u0 + w, a, y + 1.6), F.at(u0 + w, c, y + 1.6), F.at(u0, c, y + 1.6)]
        m = np.mean(q, 0) + (0, 1.7, 0)
        b.flat([*q, m], [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4)], color=(70, 110, 140), mat=GLASS)
        for p in q:
            b.beam(p, m, 0.28, 0.28, **white)
        b.beam(q[0], q[1], 0.5, 0.5, **white)
    b.beam(q[3], q[2], 0.5, 0.5, **white)


def colonnade_base(S, F, line, g, curtain):
    """Ground floor two storeys high, set back behind precast piers under a red band that follows the front."""
    b, f = S.main, S.fine
    y = lambda k: g + k
    back = b.glazing(bay=3.0, storey=7.8, w=2.8, h=6.9, recess=0.1, mull=(1.4, 2.3), bar=0.05, frame=(50, 58, 60), glass=(36, 48, 50), mirror=0.15, blinds=0.0, use=HOSPITAL, seed=0.05, level=0.03, cool=0.35)
    p = np.asarray(line, float)
    e = np.gradient(p, axis=0)
    n = np.stack([e[:, 1], -e[:, 0]], 1) / np.linalg.norm(e, axis=1, keepdims=True)
    inside = [tuple(q) for q in p - n * 4.6]
    front(b, inside, g - 1.0, y(0.2), color=TAN, mat=CONCRETE)
    # The passage ends against the gable of the laboratories in the north and behind the thin wall in the south.
    front(b, [F(-66.5, 35.7), inside[0]], g - 1.0, y(8.0), color=(206, 196, 186), mat=CONCRETE, ao=0.7)
    front(b, [inside[-1], line[-1]], g - 1.0, y(8.0), color=(206, 196, 186), mat=CONCRETE, ao=0.7)
    front(b, inside[::2] + inside[-1:], y(0.2), y(8.0), part=back, rows=1, color=(150, 132, 120), mat=CONCRETE, ao=0.7)
    for i in range(len(p) - 1):
        b.flat([up(inside[i], y(8.0)), up(inside[i + 1], y(8.0)), up(p[i + 1], y(8.0)), up(p[i], y(8.0))], [(0, 1, 2, 3)], color=(206, 196, 186), ao=0.5)
    ledge(b, line, y(8.0), y(BASE), 0.25, back=0.1, color=PINK, mat=CONCRETE)
    ledge(b, line, y(7.05), y(8.0), 0.06, back=0.3, color=RED, mat=PAINT)
    ln = length(line)
    tan = {"color": (208, 178, 156), "mat": CONCRETE}
    for s in np.arange(JOINT - 2 * BAY, ln - 7.0, BAY):
        q, t = along(line, s)
        post(b, q - t * 0.95, q + t * 0.95, g - 1.0, y(8.0), 0.34, 1.0, **tan)
        if s + BAY < ln - 4:
            q, t = along(line, s + BAY / 2)
            post(b, q - t * 0.6 - out_of(t) * 3.4, q + t * 0.6 - out_of(t) * 3.4, g - 1.0, y(8.0), 0.3, 0.8, **tan)
            r = q - out_of(t) * 1.6
            f.box(up(r, y(7.95)), (0.45, 0.08, 0.45), color=(255, 226, 190), mat=LAMP, light=1.4, prog=WITH_LAMPS)
    # Main door at the south end behind a round red drum on four piers.
    q, t = along(line, ln - 4.5)
    c = q + out_of(t) * 1.6
    b.lathe([(5.3, 0.0), (5.3, 1.7), (5.75, 1.7), (5.75, 2.15), (0.0, 2.2)], center=up(c, y(6.7)), sides=36, color=(178, 30, 38), mat=PAINT)
    b.lathe([(0.0, 0.0), (5.3, 0.0)], center=up(c, y(6.7)), sides=36, color=(222, 214, 204), ao=0.7)
    turn = float(np.degrees(np.arctan2(*out_of(t)[::-1])))
    drum = arc(c, 5.32, turn - 62, turn + 62, 0.8)
    bent_text(b, "Advanced Research Center", drum, (length(drum) - text_length("Advanced Research Center", 0.42)) / 2, y(7.35), 0.42, depth=0.05, color=(240, 234, 226), mat=LAMP, light=0.12, prog=WITH_LAMPS)
    for k in (-58, -20, 20, 58):
        a = np.radians(turn + k)
        p = c + 4.5 * np.array([np.cos(a), np.sin(a)])
        b.box(up(p, y(2.9)), (0.95, 7.8, 0.95), yaw=-a, **tan)
    for k in range(6):
        a = np.radians(turn + 60 * k)
        f.lathe([(0.0, -0.05), (0.17, -0.05), (0.17, 0.0)], center=up(c + 2.8 * np.array([np.cos(a), np.sin(a)]), y(6.68)), sides=8, color=(255, 230, 196), mat=LAMP, light=4.0, prog=WITH_LAMPS)
    # Tables under red parasols on the lawn side of the door.
    for k in range(6):
        s, o = ln - 18 - k * 3.4, 4.2 + (k % 2) * 2.6
        q, t = along(line, s)
        q = q + out_of(t) * o
        f.beam(up(q, g), up(q, y(2.5)), 0.05, 0.05, up=(1, 0, 0), color=(210, 210, 206), mat=PAINT)
        f.lathe([(0.34, 0.9), (0.09, 2.7), (0.0, 2.75)], center=up(q, g), sides=8, color=(196, 30, 38))
        f.lathe([(0.0, 0.72), (0.55, 0.72), (0.55, 0.76), (0.0, 0.76)], center=up(q, g), sides=10, color=(170, 172, 172), mat=METAL)


def sign(S, W, y):
    """The name of the flight that paid for much of the building, its O a circled 4."""
    red = {"color": (206, 34, 40), "mat": LAMP, "light": 0.12, "prog": WITH_LAMPS, "side": (110, 22, 28)}
    k = BASE + 2 * STOREY - 0.72
    x = bent_text(S.main, "INSPIRATI", W, 52.0, y(k), 1.15, font="montserrat", weight=800, spacing=0.22, depth=0.16, off=0.22, **red)
    q, t = along(W, x + 0.75)
    at = up(q + out_of(t) * 0.22, y(k + 0.575))
    r = (t[0], 0, -t[1])
    ring = shapely.Point(0, 0).buffer(0.86, quad_segs=7).difference(shapely.Point(0, 0).buffer(0.70, quad_segs=7))
    plate(S.main, ring, at, r, depth=0.16, **red)
    S.main.text("4", up(q + out_of(t) * 0.22, y(k + 0.16)), right=r, cap=0.82, font="montserrat", weight=800, depth=0.16, **red)
    x = bent_text(S.main, "N", W, x + 1.75, y(k), 1.15, font="montserrat", weight=800, depth=0.16, off=0.22, **red)
    bent_text(S.main, "Advanced Research Center", W, x + 0.8, y(k), 1.15, font="open-sans", weight=700, spacing=0.05, depth=0.16, off=0.22, **red)


def vivarium(S, F, g, y, pat):
    """Lower east wing with the cooling towers of the whole block sunk in its roof."""
    b, f = S.main, S.fine
    ring = [(57.1, -42.5), (95.8, -13.0), (69.5, 21.2), (47.6, 7.2), (34.4, -7.2)]
    q = [F(*p) for p in ring]
    h = 15.5
    front(b, [q[4], q[0], q[1], q[2], q[3]], g - 1.5, y(h), color=PINK, mat=CONCRETE)
    bands(b, [q[1], q[2]], y(1.2), 3, pat, last=0.0)
    bands(b, [F(60.0, -40.3), F(94.0, -14.4)], y(5.8), 2, pat, last=0.0)
    pit = [(43.0, -18.3), (50.2, -8.5), (67.5, -30.0), (56.6, -38.6)]
    roof(b, q, y(h - 0.9), parapet=0.9, wall=PINK, holes=[[F(*p) for p in pit]])
    r = ccw([F(*p) for p in pit])
    for p, c in zip(r, np.roll(r, -1, 0)):
        b.wall((c[0], -c[1]), (p[0], -p[1]), y(h - 5.4), y(h - 0.9), color=(206, 186, 172), mat=CORRUGATED, ao=0.7)
    lid(b, r, y(h - 5.4), color=(70, 72, 74), ao=0.5)
    m = np.array([54.4, -23.9])
    d = np.array([17.0, -21.6]) / np.hypot(17.0, 21.6)
    H = S.frame(*np.add(F(*m), S.origin), -17.2 + float(np.degrees(np.arctan2(d[1], d[0]))))
    fans(b, H, -11.6, -4.6, 11.6, 4.6, y(h - 5.3), 2, 5, r=2.1, h=3.4)
    # Loading dock on the north-east side.
    q = [F(*p) for p in ((79.5, 8.2), (88.6, -3.6), (93.2, 0.0), (84.1, 11.8))]
    front(b, [*ccw(q), ccw(q)[0]], g - 1.0, y(8.2), color=(214, 184, 170), mat=CONCRETE)
    lid(b, q, y(8.2), color=ROOF)
    equipment(f, [F(*p) for p in ((60, 0), (72, -22), (92, -12), (69, 17))], y(h - 0.9), seed=5, density=0.5, big=False)
