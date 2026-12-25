"""The two glass towers of 2025 in the west of the St. Jude campus and the glazed links between them and the hospital."""
import re

import numpy as np
import shapely

from kit import *  # noqa: F403

BLUE = (30, 68, 86)  # seen with the sky in it this gives the deep blue of the photographs
FRAME = (46, 62, 78)
LINE = (226, 212, 202)
FLOOR = 4.6


def curtain(b, use, seed, storey=FLOOR, mull=2.3, bay=3.0, level=None):
    """Blue coated glass from edge to edge: only thin dark joints every metre and a half. bay: the width of a room behind it."""
    return b.glazing(bay=bay, storey=storey, w=bay, h=storey, recess=0.0, mull=(1.5 if bay > 1.5 else 0, mull), bar=0.04, frame=FRAME, glass=BLUE, mirror=0.86, blinds=0.25, use=use, seed=seed, level=level)


def tower(S, F, box, turned, piers, ground, z, floors, seed):
    """One tower on its base. box: the precast plane; turned: which corner is curved glass ('se' or 'sw').

    piers: (v0, v1) of the two precast piers that cut the long sides in three. z: heights of the parts above the ground:
    foot of the lower band, foot and head of the glass, head of the upper band. floors: from the lowest up, L where the
    light stays on through the night, the rest have a few dim lamps. Neither tower is open yet; which floors those are is invented.
    """
    b, _ = S.on(ground)
    u0, v0, u1, v1 = box
    y = lambda h: ground + h
    band0, g0, g1, band1 = (y(k) for k in z)
    stone = {"color": PALE, "mat": CONCRETE}
    corner = {"se": 1, "sw": 0}[turned]
    inner = [(u0 + 0.35, v0 + 0.35), (u1 - 0.35, v0 + 0.35), (u1 - 0.35, v1 - 0.35), (u0 + 0.35, v1 - 0.35)]
    glass = [F(*p) for p in rounded(inner, {corner: 6.0}, 1.5)]
    runs = [(k.start(), k.end(), {"use": HOSPITAL} if k.group()[0] == "L" else {"use": CIVIC, "level": 0.005}) for k in re.finditer("L+|[^L]+", floors)]
    rooms, bent = ([curtain(b, seed=seed + 0.017 * k, bay=bay, **light) for k, (_, _, light) in enumerate(runs)] for bay in (3.0, 1.5))
    n = len(glass)
    for i in range(n):
        p, q = np.array(glass[i]), np.array(glass[(i + 1) % n])
        for (k0, k1, _), part in zip(runs, rooms if np.hypot(*(q - p)) > 2.5 else bent):
            b.wall((p[0], -p[1]), (q[0], -q[1]), g0 + k0 * (g1 - g0) / 10, g0 + k1 * (g1 - g0) / 10, part=part, rows=k1 - k0, color=PALE)
    # The precast frame keeps its sharp corner above and below the curved glass, so both bands need an underside.
    rect = F.rect(u0, v0, u1, v1)
    b.prism(shapely.Polygon(ccw(rect)), band0, g0, bottom=True, ao=1.0, **stone)
    b.prism(shapely.Polygon(ccw(rect)), g1, band1, bottom=True, top=False, **stone)
    # Piers at the corners and between the parts of the long sides, spandrels between pairs of floors at their ends.
    free = "s" + turned[1]
    (a0, a1), (c0, c1) = piers
    sides = {
        "e": (lambda s: F(u1 - 0.35, s), [v0, v0 + 2.2, a0, a1, c0, c1, v1 - 2.2, v1]),
        "w": (lambda s: F(u0 + 0.35, -s), [-v1, -v1 + 2.2, -c1, -c0, -a1, -a0, -v0 - 2.2, -v0]),
    }
    for side, (at, s) in sides.items():
        curved = side == free[1]
        south_first = side == "e"
        ends = [(s[1], s[2]), (s[5], s[6])]
        solid = [(s[0], s[1]), (s[2], s[3]), (s[4], s[5]), (s[6], s[7])]
        if curved:
            solid.pop(0 if south_first else 3)
            ends.pop(0 if south_first else 1)
        for p, q in solid:
            post(b, at(p), at(q), g0, g1, 0.35, **stone)
        for p, q in ends:
            spandrels(b, at(p), at(q), g0, g1, stone)
        # Curtain wall in the middle: a pale line at every floor.
        for k in range(1, 10):
            ledge(b, [at(s[3]), at(s[4])], g0 + k * FLOOR - 0.1, g0 + k * FLOOR + 0.1, 0.12, color=LINE, mat=PAINT)
    at = lambda s: F(-s, v1 - 0.35)
    post(b, at(-u1), at(-u1 + 2.2), g0, g1, 0.35, **stone)
    post(b, at(-u0 - 2.2), at(-u0), g0, g1, 0.35, **stone)
    spandrels(b, at(-u1 + 2.2), at(-u0 - 2.2), g0, g1, stone)
    # The south front is one sheet of glass, tied by pale lines every second floor that follow the curve.
    line = [F(*p) for p in rounded(inner, {corner: 6.0}, 1.5)]
    if turned == "se":
        post(b, F(u0, v0 + 0.35), F(u0 + 2.0, v0 + 0.35), g0, g1, 0.35, **stone)
        run = line[: line.index(min(line, key=lambda q: abs(np.dot(np.subtract(q, F(u1 - 0.35, v0 + 6.35)), F.v)) + abs(np.dot(np.subtract(q, F(u1 - 0.35, v0 + 6.35)), F.u)))) + 1]
        run = run + [F(u1 - 0.35, a0)]
        run[0] = F(u0 + 2.0, v0 + 0.35)
    else:
        post(b, F(u1 - 2.2, v0 + 0.35), F(u1, v0 + 0.35), g0, g1, 0.35, **stone)
        k = line.index(min(line, key=lambda q: np.hypot(*np.subtract(q, F(u0 + 6.35, v0 + 0.35))))) + 1
        run = [F(u0 + 0.35, a0)] + line[:k] + [F(u1 - 2.2, v0 + 0.35)]
    for k in range(1, 5):
        for d in (-0.16, 0.16):
            ledge(b, run, g0 + 2 * k * FLOOR + d - 0.09, g0 + 2 * k * FLOOR + d + 0.09, 0.14, color=LINE, mat=PAINT)
    return b


def spandrels(b, p, q, g0, g1, stone):
    """Precast between window groups two floors high, and the pale line that halves each group."""
    for k in range(6):
        m = g0 + 2 * k * FLOOR
        lo, hi = max(g0, m - 1.15), min(g1, m + 1.15)
        ledge(b, [p, q], lo, hi, 0.35, **stone)
    for k in range(5):
        m = g0 + (2 * k + 1) * FLOOR
        ledge(b, [p, q], m - 0.12, m + 0.12, 0.10, color=LINE, mat=PAINT)


def crown(S, F, walls_box, box, ground, h0, h1, h2, well=None, seed=3):
    """Plant floor set back in the dark under a wide flat roof with a metal edge. well: an open pit with cooling towers."""
    b, f = S.main, S.fine
    u0, v0, u1, v1 = box
    y0, y1, y2 = ground + h0, ground + h1, ground + h2
    lid(b, F.rect(*walls_box), y0 - 0.02, color=(120, 118, 114), ao=0.35)
    dark = [(u0 + 2.6, v0 + 2.6), (u1 - 2.6, v0 + 2.6), (u1 - 2.6, v1 - 2.6), (u0 + 2.6, v1 - 2.6)]
    front(b, [F(*p) for p in dark + dark[:1]], y0, y1, color=(34, 35, 38), mat=CLADDING, ao=0.5)
    taupe = {"color": (128, 114, 106), "mat": CLADDING, "ao": 0.75}
    w, d = u1 - u0, v1 - v0
    for a, c in ((F(u0 + w * 0.2, v0 + 1.3), F(u1 - w * 0.2, v0 + 1.3)), (F(u1 - 1.3, v0 + d * 0.16), F(u1 - 1.3, v1 - d * 0.16)), (F(u1 - w * 0.2, v1 - 1.3), F(u0 + w * 0.2, v1 - 1.3)), (F(u0 + 1.3, v1 - d * 0.16), F(u0 + 1.3, v0 + d * 0.16))):
        post(b, a, c, y0, y1, 0.0, 1.3, **taupe)
    rim = F.rect(*box)
    hole = [F.rect(*well)] if well else []
    lid(b, rim, y2, hole, color=(228, 227, 222))
    g = shapely.Polygon(ccw(rim))
    b.prism(g, y1, y1 + 0.02, bottom=True, top=False, color=(92, 92, 90), mat=PAINT, ao=0.45)
    # The edge: ribbed metal, a little deeper than it is thick.
    front(b, [*ccw(rim), ccw(rim)[0]], y1, y2, color=(146, 146, 138), mat=CORRUGATED)
    if well:
        a0, c0, a1, c1 = well
        r = ccw(hole[0])
        for p, q in zip(r, np.roll(r, -1, 0)):
            b.wall((q[0], -q[1]), (p[0], -p[1]), y2 - 3.4, y2, color=(150, 152, 150), mat=CORRUGATED, ao=0.7)
        lid(b, r, y2 - 3.4, color=(70, 72, 74), ao=0.6)
        fans(b, F, a0 + 5.5, c0 + 1.4, a1 - 1.6, c1 - 1.4, y2 - 3.3, 4, 1, r=2.6, h=2.3)
        for k in range(5):
            v = c0 + 1.2 + (c1 - c0 - 2.4) * k / 4
            f.beam(F.at(a0, v, y2 - 0.4), F.at(a1, v, y2 - 0.4), 0.25, 0.35, color=(196, 198, 196), mat=PAINT)
    keep = hole + ([F.rect(u0 + 3, v0 + 3, u0 + 9, v1 - 3)] if well else [])
    equipment(f, rim, y2, seed=seed, density=0.35, keep=keep, big=False)


def base(S, F, box, ground, h, bay, use, seed, out=0.0, lift=-1.1, sides="nesw", light=None):
    """Two tall storeys behind a precast grid: openings eight metres wide and ten high, divided by dark bars."""
    b = S.main
    u0, v0, u1, v1 = box
    p = b.glazing(bay=bay, storey=h, w=bay - 1.9, h=h - 3.2, lift=lift + 0.5, recess=0.7, mull=(1.5, 2.3), bar=0.045, frame=(52, 50, 54), glass=(30, 42, 50), mirror=0.45, blinds=0.1, use=use, seed=seed, level=0.024)
    r = [F(u0, v0), F(u1, v0), F(u1, v1), F(u0, v1)]
    for k, s in enumerate("senw"):
        a, c = r[k], r[(k + 1) % 4]
        b.wall((a[0], -a[1]), (c[0], -c[1]), ground - 1.5, ground, color=PALE, mat=CONCRETE)
        b.wall((a[0], -a[1]), (c[0], -c[1]), ground, ground + h, part=p if s in sides else 0, rows=1, color=PALE, mat=CONCRETE)
    return b


def office_tower(S, F, ground):
    """Clinical Office Building on Third Street."""
    b, f = S.on(ground)
    box = (-56.7, -42.8, -14.7, 48.5)
    pod = (-64.4, -42.8, -14.7, 54.2)
    tower(S, F, box, "se", ((-17.0, -12.4), (20.2, 24.8)), ground, (22.3, 25.2, 71.2, 74.4), "..L.LL..L.", 0.31)
    crown(S, F, box, (-54.5, -41.5, -18.5, 47.0), ground, 74.4, 76.7, 78.0, seed=11)
    base(S, F, pod, ground, 13.4, 8.3, CIVIC, 0.12)
    y = lambda k: ground + k
    glass = curtain(b, CIVIC, 0.52, storey=4.6)
    q = F.rect(*pod)
    front(b, [*q, q[0]], y(13.4), y(18.0), part=glass, rows=1, color=PALE)
    front(b, [*q, q[0]], y(18.0), y(18.5), color=(196, 192, 186), mat=PAINT)
    roof(b, q, y(18.0), parapet=0.5, color=(196, 194, 188), wall=(196, 192, 186), mat=PAINT)
    q = F.rect(box[0] - 0.2, box[1] - 0.35, box[2] + 0.35, box[3] + 0.2)
    slab_edge(b, q, y(18.1), y(18.9))
    q = F.rect(box[0] + 0.7, box[1] + 0.7, box[2] - 0.7, box[3] - 0.7)
    front(b, [*q, q[0]], y(18.9), y(22.3), part=glass, rows=1, color=PALE)
    # The hospital's name in red over Third Street.
    t = {"font": "bitter", "weight": 700, "depth": 0.18, "side": (120, 24, 30), "color": (214, 38, 44), "mat": LAMP, "light": 0.10, "prog": WITH_LAMPS}
    west = (-F.v[0], 0, F.v[1])
    b.text("St. Jude Children’s Research Hospital", F.at(box[0], 4.0, y(72.0)), right=west, cap=1.55, curve=3, **t)
    S.place("sj-office-tower", "Clinical Office Building, St. Jude", "Fifteen stories of offices for the people who run the clinics. It is due to open in 2027, together with the outpatient tower beside it.", F.rect(*pod), ground, y(78))


def slab_edge(b, ring, y0, y1, color=(206, 200, 192)):
    b.prism(shapely.Polygon(ccw(ring)), y0, y1, bottom=True, color=color, mat=PAINT)


def clinic_tower(S, F, ground):
    """Outpatient tower: the same dress, turned round, over a dark plant floor and a taller base."""
    b, f = S.on(ground)
    box = (16.5, -61.0, 58.0, 48.0)
    tower(S, F, box, "sw", ((-32.2, -28.0), (17.4, 21.6)), ground, (23.6, 26.5, 72.5, 75.8), ".LL..L..LL", 0.77)
    crown(S, F, box, (18.5, -60.0, 55.0, 46.5), ground, 75.8, 79.2, 80.8, well=(36.4, -17.5, 52.3, 8.5), seed=12)
    y = lambda k: ground + k
    glass = curtain(b, CIVIC, 0.18)
    q = F.rect(box[0] - 0.2, box[1] - 0.35, box[2] + 0.35, box[3] + 0.35)
    slab_edge(b, q, y(18.3), y(19.1))
    # Plant floor: dark teal louvres between lighter steel posts.
    q = [F(*p) for p in ((box[0] + 0.8, box[1] + 0.8), (box[2] - 0.8, box[1] + 0.8), (box[2] - 0.8, box[3] - 0.8), (box[0] + 0.8, box[3] - 0.8))]
    front(b, [*q, q[0]], y(19.1), y(23.6), color=(26, 52, 56), mat=CORRUGATED, ao=0.8)
    for a, c, n in zip(q, q[1:] + q[:1], (5, 12, 5, 12)):
        d = np.subtract(c, a)
        t = d / np.hypot(*d)
        for k in range(n + 1):
            m = np.add(a, d * k / n)
            post(b, m - t * 0.45, m + t * 0.45, y(19.1), y(23.6), 0.25, color=(58, 92, 96), mat=PAINT)
    # Glass from the ground to the ledge, with precast portals standing in front of it.
    low = F.rect(box[0], box[1], box[2], box[3])
    front(b, [*low, low[0]], ground - 1.5, y(0.4), color=PALE, mat=CONCRETE)
    front(b, [*low, low[0]], y(0.4), y(18.3), part=glass, rows=4, color=PALE)
    stone = {"color": PALE, "mat": CONCRETE}
    portal(b, F(box[0] + 18.0, box[1]), F(box[2] + 0.4, box[1]), ground, 13.9, 2, 1.1, stone)
    pod = (58.0, -36.0, 64.0, 44.0)
    base(S, F, pod, ground, 13.9, 8.0, CIVIC, 0.44, sides="nes")
    q = ccw(F.rect(*pod))
    front(b, [*q, q[0]], y(13.9), y(14.6), color=PALE, mat=CONCRETE)
    roof(b, q, y(13.9), parapet=0.7, color=(200, 198, 192), wall=PALE)
    portal(b, F(box[0], 40.0), F(box[0], -40.0), ground, 13.9, 9, 0.9, stone)
    # The child of the hospital's sign, high on the curved corner.
    c = child(6.2)
    k = np.sqrt(0.5)
    right = (F.u[0] * k - F.v[0] * k, 0, -(F.u[1] * k - F.v[1] * k))
    at = F.at(box[0] + 0.35 + 6.0 * (1 - k) - 0.35, box[1] + 0.35 + 6.0 * (1 - k) - 0.35, y(64.0))
    plate(b, c, at, right, depth=0.45, side=(120, 24, 30), color=(214, 38, 44), mat=LAMP, light=0.10, prog=WITH_LAMPS)
    S.place("sj-clinic-tower", "Chili’s Clinical Center, outpatient tower", "Fifteen stories of clinics, about 265 feet tall. The first patients are expected in February 2027.", F.rect(box[0], box[1], pod[2], box[3]), ground, y(80.8))


def portal(b, a, c, ground, h, bays, out, stone):
    """Precast frame in front of a glass wall: a beam on broad posts, with a rail between the two storeys."""
    a, c = np.asarray(a, float), np.asarray(c, float)
    d = c - a
    ln = float(np.hypot(*d))
    t = d / ln
    ledge(b, [a, c], ground + h - 2.9, ground + h, out, **stone)
    for k in range(bays + 1):
        s = np.clip(ln * k / bays, 0.95, ln - 0.95)
        post(b, a + t * (s - 0.95), a + t * (s + 0.95), ground - 1.0, ground + h - 2.9, out, **stone)
    ledge(b, [a, c], ground + 4.9, ground + 5.3, out * 0.5, color=(70, 72, 80), mat=PAINT)


def links(S, F, ground):
    """Glazed bridge to the care center, and the low curved wing with the red canopy that leads to the old hospital."""
    b, f = S.on(ground)
    y = lambda k: ground + k
    side = b.glazing(bay=1.5, storey=4.2, w=1.5, h=3.4, recess=0.1, mull=(0, 1.7), bar=0.05, frame=(70, 74, 80), glass=(44, 62, 78), mirror=0.35, blinds=0.0, use=HOSPITAL, level=0.02, seed=0.6)
    u0, u1, v0, v1 = 58.0, 80.5, 20.6, 24.8
    for p, q in ((F(u0, v0), F(u1, v0)), (F(u1, v1), F(u0, v1))):
        front(b, [p, q], y(14.2), y(18.4), part=side, rows=1, color=(186, 184, 180), mat=PAINT)
    front(b, [F(u1, v0), F(u1, v1)], y(14.2), y(18.4), color=(186, 184, 180), mat=PAINT)
    b.prism(shapely.Polygon(ccw(F.rect(u0, v0 - 0.15, u1, v1 + 0.15))), y(13.5), y(14.2), bottom=True, color=(190, 188, 184), mat=PAINT)
    b.prism(shapely.Polygon(ccw(F.rect(u0, v0 - 0.3, u1, v1 + 0.3))), y(18.4), y(18.9), bottom=True, color=(214, 212, 206), mat=PAINT)
    for u in (66.5, 74.0):
        for v in (v0 + 0.4, v1 - 0.4):
            b.box(F.at(u, v, y(6.0)), (0.7, 15.2, 0.7), yaw=F.heading, color=(196, 180, 168), mat=CONCRETE)
    # Low wing: world points read from the steel standing in June 2025 and the published view of the finished plaza.
    line = S.local(PLANS["low_wing"]["south"])
    back = S.local(PLANS["low_wing"]["north"])
    ring = line + back[::-1]
    soft = b.glazing(bay=3.0, storey=9.0, w=3.0, h=7.6, lift=-0.4, recess=0.2, mull=(1.5, 2.5), bar=0.05, frame=(80, 80, 84), glass=(38, 54, 66), mirror=0.3, blinds=0.1, use=HOSPITAL, level=0.024, seed=0.9)
    front(b, line, ground - 1.0, y(9.0), part=soft, rows=1, color=PALE, mat=CONCRETE)
    for wall in (back[::-1], [back[0], line[0]], [line[-1], back[-1]]):
        front(b, wall, ground - 1.0, y(9.8), color=PALE, mat=CONCRETE)
    front(b, line, y(9.0), y(9.8), color=PALE, mat=CONCRETE)
    roof(b, ring, y(9.0), parapet=0.8, wall=PALE)
    ledge(b, line, y(4.3), y(5.0), 3.4, color=RED, mat=PAINT)
    ledge(b, line, y(9.0), y(9.8), 0.25, color=PALE, mat=CONCRETE)
    n = int(length(line) / 7.0)
    for k in range(n + 1):
        p, t = along(line, min(k * 7.0 + 1.0, length(line) - 0.5))
        q = p + out_of(t) * 3.0
        b.tube([up(q, ground - 0.5), up(q, y(4.3))], 0.22, sides=8, color=RED, mat=PAINT, caps=False)
        f.box(up(p + out_of(t) * 1.7, y(4.26)), (0.5, 0.06, 0.5), color=(255, 232, 200), mat=LAMP, light=0.8, prog=WITH_LAMPS)


def build(S):
    F = S.frame(1405, 1057, -18.0)
    office_tower(S, F, level(69.0))
    clinic_tower(S, F, level(69.6))
    links(S, F, level(70.2))
