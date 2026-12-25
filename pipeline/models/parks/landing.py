"""Beale Street Landing of 2014: lawn roof over an open hall, red drum with its ramp, raised islands, long steps.

Masses follow the relief of 2017 (ground_detail/hall.py), details photographs by the architects and lighting designers.
The floating dock is a mesh of its own (moving.py), because it rides on the river.
"""
import hall
import roof_lamps

from .kit import *
from .pavilions import cafe_set, curve as bend
from .play import stand

CONC, CONC_DARK = (184, 178, 166), (150, 146, 138)
RED, RED_DARK = OXBLOOD, (74, 24, 28)
RED_LIT = (108, 20, 25)  # the same paint where red lamps shine on it after dark: purer, or the light would look pink
GALV = (150, 154, 156)
LAMP_WARM = (255, 206, 146)
LINING = (226, 220, 206)  # the ceiling and the back walls of the hall, plain concrete painted white; daylight reaches it only from below
AMBER = (255, 158, 58)
PANELS = [((140, 30, 34), 9), ((96, 26, 32), 5), ((34, 36, 62), 4), ((46, 28, 40), 2), ((178, 84, 40), 1), ((190, 146, 52), 1)]
PICTURE = (-60.0, -620.0, 200.0, -350.0)


def section(side, u):
    """Edge, inward direction and heights at a station. side: 0 river, 1 street."""
    r, s, h = hall.edges(u)
    v = s if side else r
    inward = -hall.V if side else hall.V
    low = hall.beside(side, u)
    lip = min(1.55, 0.60 * max(h - low, 0.05))
    return hall.at(u, v), inward, h, lip, low


def roof(b, f, site):
    """The concrete rim that curves down to the glass, with lawn and soffit where the hall below is hollow."""
    insets = np.array([0.0, 0.16, 0.6, 1.4, 2.6])
    falls = np.array([1.0, 0.76, 0.42, 0.15, 0.0])
    q = lambda p, inward, inset, y: site.p(*(p + inward * inset), y - NAVD)
    for side in (0, 1):
        lo, hi = hall.STREET_SIDE if side else hall.RIVER_SIDE
        us = np.unique(np.round(np.concatenate([np.arange(-78, 64, 3.0), [lo + 3.5, hall.HALL[1] - 1.0]]), 2))
        rim, rail = [], []
        for u in us:
            p, inward, h, lip, low = section(side, u)
            rim.append([q(p, inward, i, h + 0.05 - lip * k) for i, k in zip(insets, falls)])
            if h - low > 0.9:
                rail.append((*np.subtract(p + inward * 2.45, (site.e, site.n)), h - NAVD - site.y + 0.05))
        cloth(b, rim, color=CONC, mat=CONCRETE, uv=np.array([[(u + 80, 4 + k) for k in range(5)] for u in us]).reshape(-1, 2))
        railing(f, rail[::1], h=1.07, post=3.0, kind="cables", color=GALV)
        for u0, u1 in zip(us, us[1:]):
            a, c = section(side, u0), section(side, u1)
            hollow = lo + 3.4 <= (u0 + u1) / 2 <= hall.HALL[1] - 0.9
            foot = lambda s: s[2] + 0.05 - s[3] - 0.24 if hollow else s[4] - 0.7
            v = [q(a[0], a[1], 0, foot(a)), q(c[0], c[1], 0, foot(c)), q(c[0], c[1], 0, c[2] + 0.05 - c[3]), q(a[0], a[1], 0, a[2] + 0.05 - a[3])]
            quad(b, v if side else v[::-1], uv=[(u0 + 80, 0), (u1 + 80, 0), (u1 + 80, 3), (u0 + 80, 3)][:: 1 if side else -1], color=CONC, mat=CONCRETE, ao=0.95 if hollow else (0.7, 0.7, 0.95, 0.95) if side else (0.95, 0.95, 0.7, 0.7))
        # Small amber lamps on the rim
        for u in np.arange(-54, 56, 13.0):
            p, inward, h, lip, low = section(side, u)
            x, y, z = q(p, inward, 2.0, h + 0.20)
            yaw = np.radians(32.5)
            b.box((x, y, z), (0.34, 0.24, 0.24), yaw=yaw, color=(60, 60, 60), mat=PAINT)
            b.box((x, y, z), (0.36, 0.14, 0.20), yaw=yaw, color=AMBER, mat=LAMP, light=2.2, prog=WITH_LAMPS)
    lawn(b, site)
    ceiling(b, site)
    front(b, f, site)


def lawn(b, site):
    """Grass over everything that is hollow underneath, a finger above the ground it joins."""
    def strip(us, lo, hi, n):
        w = np.linspace(0, 1, n)
        en = np.array([[hall.at(u, lo(u) + (hi(u) - lo(u)) * t) for t in w] for u in us])
        y = np.array([[hall.edges(u)[2] + 0.055 - NAVD] * n for u in us])
        g = np.array([[site.p(*en[i, j], y[i, j]) for j in range(n)] for i in range(len(us))])
        cloth(b, g, color=lawn_color(en.reshape(-1, 2), PICTURE), mat=TURF)

    strip(np.linspace(hall.HALL[0] - 2.6, hall.HALL[1] + 2.6, 13), lambda u: hall.edges(u)[0] + 2.58, lambda u: hall.edges(u)[1] - 2.58, 8)
    for side, (lo, hi) in ((0, hall.RIVER_SIDE), (1, hall.STREET_SIDE)):
        s = 1 if side == 0 else -1
        strip(np.linspace(lo - 2.2, hall.HALL[0] - 2.6, 14), lambda u: hall.edges(u)[side] + s * 2.58, lambda u: hall.edges(u)[side] + s * 7.0, 3)


def ceiling(b, site):
    """Soffit with the bright line behind the rim and small lamps let into it."""
    def under(us, lo, hi, n, sides):
        g, glow, ao = [], [], []
        for u in us:
            h = hall.edges(u)[2]
            lip = section(0, u)[3]
            for t in np.linspace(0, 1, n):
                v = lo(u) + (hi(u) - lo(u)) * t
                g.append(site.p(*hall.at(u, v), h - lip - 0.17 - NAVD))
                near = min([abs(v - hall.edges(u)[s]) for s in sides])
                ao.append(0.86 + 0.14 * np.exp(-near / 2.2))
                glow.append(0.00045 + 0.0012 * np.exp(-near / 1.7))  # thrown back by the floor, and the bright line at the rim
        cloth(b, np.array(g).reshape(len(us), n, 3), flip=True, color=LINING, mat=CONCRETE, uv=np.array([[(u + 60, 40 + 3 * k) for k in range(n)] for u in us]).reshape(-1, 2), ao=np.array(ao), light=np.array(glow))

    r, s = lambda u: hall.edges(u)[0], lambda u: hall.edges(u)[1]
    under(np.linspace(6.6, hall.HALL[1] - 1.0, 9), lambda u: r(u) + 0.02, lambda u: s(u) - 0.02, 9, (0, 1))
    under(np.linspace(hall.RIVER_SIDE[0] + 3.4, 6.6, 14), lambda u: r(u) + 0.02, lambda u: r(u) + 4.4, 3, (0,))
    under(np.linspace(hall.STREET_SIDE[0] + 3.4, 6.6, 11), lambda u: s(u) - 4.4, lambda u: s(u) - 0.02, 3, (1,))
    for side, u0 in ((0, hall.RIVER_SIDE[0] + 4), (1, hall.STREET_SIDE[0] + 4)):
        us = np.linspace(u0, hall.HALL[1] - 2.5, 20)
        for a, c in zip(us, us[1:]):
            v = []
            for u, i in ((a, 0.50), (a, 0.64), (c, 0.64), (c, 0.50)):
                p, inward, h, lip, _ = section(side, u)
                v.append(site.p(*(p + inward * i), h - lip - 0.18 - NAVD))
            n = np.cross(np.subtract(v[1], v[0]), np.subtract(v[2], v[0]))
            quad(b, v if n[1] < 0 else v[::-1], color=LAMP_WARM, mat=LAMP, light=0.8, prog=WITH_LAMPS)
    for u, v in roof_lamps.ceiling():
        x, y, z = site.p(*hall.at(u, v), roof_lamps.soffit(u) - 0.015 - NAVD)
        for size, h, look in ((0.13, 0.0, dict(color=(70, 72, 74), mat=PAINT)), (0.09, 0.004, dict(color=(255, 240, 218), mat=LAMP, light=1.2, prog=WITH_LAMPS))):
            quad(b, [(x - size, y - h, z - size), (x + size, y - h, z - size), (x + size, y - h, z + size), (x - size, y - h, z + size)], **look)


def front(b, f, site):
    """Glass on three sides of the hall's southern half, plain concrete beyond it, raking walls at the ends."""
    floor = hall.FLOOR - NAVD
    # The seed is chosen so that every room behind the glass is a lobby and none a shop: the hall is let for events
    pane = b.glazing(bay=4.4, storey=5.6, w=4.34, h=5.5, recess=0.05, mull=(0, 2.2), bar=0.05, frame=GALV, glass=(38, 46, 50), mirror=0.12, blinds=0.0, use=CIVIC, shop=True, level=0.022, cool=0.1, seed=0.869)
    top = lambda u: hall.edges(u)[2] - section(0, u)[3] - 0.12 - NAVD
    b.ground = floor - site.y

    def run(line, make):
        for k, ((p0, h0), (p1, h1)) in enumerate(zip(line, line[1:])):
            make(p0, p1, min(h0, h1) + 0.35, k)

    def glass(p0, p1, y, k):
        a, c = site.p(*p0, 0), site.p(*p1, 0)
        n = max(1, round(np.hypot(c[0] - a[0], c[2] - a[2]) / 1.5))
        y0, y1 = floor - site.y, y - site.y
        # One wide pane per bend of the wall, counted along the run, because two of them together show one room
        quad(b, [(a[0], y0, a[2]), (c[0], y0, c[2]), (c[0], y1, c[2]), (a[0], y1, a[2])], uv=[(4.4 * k, 0), (4.4 * (k + 1), 0), (4.4 * (k + 1), 5.6), (4.4 * k, 5.6)], part=pane, color=(120, 122, 122), mat=METAL, ao=0.8)
        for k in range(n + 1):
            x, z = a[0] + (c[0] - a[0]) * k / n, a[2] + (c[2] - a[2]) * k / n
            t = np.array([c[0] - a[0], c[2] - a[2]]) / max(np.hypot(c[0] - a[0], c[2] - a[2]), 1e-6)
            o = np.array([-t[1], t[0]])
            b.beam((x + o[0] * 0.12, floor - site.y, z + o[1] * 0.12), (x + o[0] * 0.12, y - site.y - 0.3, z + o[1] * 0.12), 0.05, 0.24, up=(o[0], 0, o[1]), color=GALV, mat=METAL)

    def solid(p0, p1, y, k):
        a, c = site.p(*p0, 0), site.p(*p1, 0)
        b.wall((a[0], a[2]), (c[0], c[2]), floor - site.y - 0.2, y - site.y, color=LINING, mat=CONCRETE, ao=0.75, light=lit(LINING, 0.3))

    sw, rw = 2.4, 2.7  # how far the glass stands back on the street side and on the river side
    street = lambda u, i=sw: (hall.at(u, hall.edges(u)[1] - i), top(u))
    river = lambda u, i=rw: (hall.at(u, hall.edges(u)[0] + i), top(u))
    run([street(u) for u in np.linspace(-14.5, 7.0, 6)], glass)
    run([(hall.at(7.0, v), top(7.0)) for v in np.linspace(hall.edges(7.0)[1] - sw, hall.edges(7.0)[0] + rw, 5)], glass)
    run([river(u) for u in np.linspace(7.0, -25.0, 9)], glass)
    run([street(u, 3.6) for u in (-24.5, -19.0, -14.5)], solid)
    run([(hall.at(-14.5, hall.edges(-14.5)[1] - i), top(-14.5)) for i in (3.6, sw)], solid)
    run([river(u, 3.9) for u in (-25.0, -30.0, -35.5)], solid)
    run([(hall.at(-25.0, hall.edges(-25.0)[0] + i), top(-25.0)) for i in (rw, 3.9)], solid)

    # Raking ends: the opening is wider at its foot than under the roof
    def rake(u_top, u_foot, u_back, v0, v1):
        sign = 1 if u_foot > u_top else -1
        n = max(1, int(abs(v1 - v0) / 4))
        vs = np.linspace(v0, v1, n + 1)
        for a, c in zip(vs, vs[1:]):
            v = [site.p(*hall.at(u_foot, a), floor - 0.1), site.p(*hall.at(u_foot, c), floor - 0.1), site.p(*hall.at(u_top, c), top(u_top) + 0.1), site.p(*hall.at(u_top, a), top(u_top) + 0.1)]
            quad(b, v if sign * (v1 - v0) < 0 else v[::-1], color=LINING, mat=CONCRETE, ao=0.72, uv=[(a + 40, 0), (c + 40, 0), (c + 40, 4), (a + 40, 4)] if sign * (v1 - v0) < 0 else [(a + 40, 4), (c + 40, 4), (c + 40, 0), (a + 40, 0)], light=lit(LINING, 0.3))
        for v, out in ((v0, -1), (v1, 1)):
            ring = [site.p(*hall.at(u_top, v), top(u_top) + 0.1), site.p(*hall.at(u_foot, v), floor - 0.1), site.p(*hall.at(u_back, v), floor - 0.1), site.p(*hall.at(u_back, v), top(u_back) + 0.1)]
            quad(b, ring, both=True, color=CONC, mat=CONCRETE, ao=0.85)

    n = hall.HALL[1]
    rake(n - 5.0, n - 1.4, n + 1.2, hall.edges(n - 3)[0] + 0.04, hall.edges(n - 3)[1] - 0.04)
    s = hall.STREET_SIDE[0]
    rake(s + 5.0, s + 1.6, s - 1.0, hall.edges(s + 3)[1] - 4.0, hall.edges(s + 3)[1] - 0.04)
    s = hall.RIVER_SIDE[0]
    rake(s + 5.5, s + 1.6, s - 1.0, hall.edges(s + 3)[0] + 0.04, hall.edges(s + 3)[0] + 4.4)
    b.ground = None
    rng = np.random.default_rng(2014)
    for u in (11.0, 14.6, 18.2, 21.8, 25.4):
        for v in (-6.5, -2.5, 1.8):
            e, nn = hall.at(u + rng.uniform(-0.5, 0.5), v + rng.uniform(-0.5, 0.5))
            place(f, cafe_set((62, 64, 66)), e, nn, floor + 0.05, rng.uniform(0, 360), site)


def tower(b, f, site):
    """Lift tower on the roof, clad in long panels of red, blue and a few of yellow."""
    rng = np.random.default_rng(21)
    colors, weight = [c for c, _ in PANELS], np.array([w for _, w in PANELS], float)
    y0, y1 = 79.4 - NAVD - site.y, 86.75 - NAVD - site.y
    ring = [hall.at(u, v) for u, v in ((-3.25, -3.5), (3.25, -3.5), (3.25, 3.5), (-3.25, 3.5))]
    pts = [site.p(e, n, 0) for e, n in ring]
    c = np.mean([(p[0], p[2]) for p in pts], 0)
    rows = 14
    for k in range(4):
        a, d = np.array([pts[k][0], pts[k][2]]), np.array([pts[(k + 1) % 4][0], pts[(k + 1) % 4][2]])
        t = (d - a) / np.linalg.norm(d - a)
        o = np.array([-t[1], t[0]])
        if np.dot(o, (a + d) / 2 - c) < 0:
            a, d, t = d, a, -t
        L = np.linalg.norm(d - a)
        for r in range(rows):
            h0, h1 = y0 + (y1 - y0) * r / rows, y0 + (y1 - y0) * (r + 1) / rows
            s = 0.0
            while s < L - 0.01:
                e = min(L, s + rng.uniform(0.8, 2.6))
                if L - e < 0.7:
                    e = L
                col = colors[rng.choice(len(colors), p=weight / weight.sum())]
                g = 0.012
                p, q = a + t * (s + g), a + t * (e - g)
                quad(b, [(p[0], h0 + g, p[1]), (q[0], h0 + g, q[1]), (q[0], h1 - g, q[1]), (p[0], h1 - g, p[1])], color=np.array(col) * rng.uniform(0.9, 1.1), mat=PAINT)
                s = e
    b.prism(shapely.Polygon(site.ring(ring)).buffer(-0.03), y0 - 1, y1 - 0.02, color=(26, 20, 24), mat=MATTE, top=False)
    b.prism(shapely.Polygon(site.ring(ring)), y1 - 0.12, y1 + 0.02, color=(120, 40, 42), mat=PAINT)
    b.prism(shapely.Polygon(site.ring(ring)).buffer(-0.35), y1 + 0.02, y1 + 0.05, color=(150, 148, 144), mat=MATTE)
    x, _, z = site.p(*hall.at(1.8, 2.0), 0)
    b.tube([(x, y1, z), (x, y1 + 1.9, z)], 0.03, sides=5, color=GALV, mat=METAL)
    # Name on the two sides seen from Beale Street, a plain setting of the three words under a pitched mark
    for u, v, right in ((3.30, 0.0, hall.V * -1), (0.0, 3.55, hall.U)):
        e, n = hall.at(u, v)
        rt = np.array([right[0], 0, -right[1]])
        at = np.array(site.p(e, n, 0)) * [1, 0, 1]
        for k, word in enumerate(("Beale", "Street", "Landing")):
            f.text(word, tuple(at + rt * 0.25 + np.array([0, y1 - 1.75 - 0.72 * k, 0])), right=tuple(rt), cap=0.46, font="archivo-black", align="left", depth=0.05, color=(236, 236, 232), mat=LIGHTBOX, light=0.012, prog=WITH_LAMPS)
        m = lambda s, y: tuple(at + rt * s + np.array([0, y1 - 3.2 + y, 0]) + np.array([o_ for o_ in ((hall.U[0], 0, -hall.U[1]) if v == 0 else (hall.V[0], 0, -hall.V[1]))]) * 0.05)
        for tri in ([(-2.5, 0), (-1.95, 0), (-1.15, 1.75), (-1.15, 2.2)], [(-1.15, 2.2), (-1.15, 1.75), (-0.42, 0.62), (-0.10, 0.62)], [(-1.75, 0.0), (-0.10, 0.0), (-0.10, 0.34), (-1.60, 0.34)]):
            quad(f, [m(*t) for t in tri], both=True, color=(236, 236, 232), mat=LIGHTBOX, light=0.012, prog=WITH_LAMPS)
    deck = [(29.6, -521.9), (38.4, -513.6), (43.8, -514.5), (46.7, -517.0), (53.0, -521.1), (48.0, -527.8), (42.1, -533.2), (34.6, -527.8)]
    lift = 79.95 - NAVD - site.y
    b.prism(shapely.Polygon(site.ring(deck)), lift - 0.9, lift, color=CONC_DARK, mat=CONCRETE)
    edge = [(*np.subtract(p, (site.e, site.n)), lift) for p in (deck[4], deck[3], deck[2], deck[1], deck[0], deck[7], deck[6], deck[5])]
    railing(f, edge, h=1.07, post=1.8, kind="cables", color=GALV)


# Middle of the trough bridge with its floor, metres east, north and NAVD88, and the ramp of the drum behind it: middle,
# inner and outer radius, turns, fall per turn, height of its start. Floors from the lidar of 2017.
TROUGH = [(23.7, -497.5, 71.5), (22.6, -489.0, 71.0), (21.0, -478.0, 70.8), (18.6, -466.0, 70.72), (17.5, -461.6, 70.5)]
DRUM = (11.0, -462.3, 4.05, 8.75, 5.5, 2.4, 70.47)


def drum(b, f, site):
    """Red steel drum: a ramp winds down round a closed core, so that people can board at any height of the river."""
    e0, n0, r_in, r_out, turn, fall, start = DRUM
    per = 30
    P = lambda a, r, y: site.p(e0 + r * np.cos(a), n0 + r * np.sin(a), y - NAVD)
    b.tube([site.p(e0, n0, 55.0 - NAVD), site.p(e0, n0, 71.7 - NAVD)], r_in, sides=32, caps=False, color=RED_DARK, mat=PAINT, ao=0.55)
    ang = np.linspace(0, 2 * np.pi, 33)
    top = [P(a, r_in, 71.7) for a in ang[:-1]] + [P(0, 0, 71.72)]
    b.add(top, np.tile([0, 1.0, 0], (33, 1)), [(k, (k + 1) % 32, 32) for k in range(32)], color=(122, 52, 54), mat=PAINT)
    a = np.linspace(0, 2 * np.pi * turn, int(per * turn) + 1)
    y = start - fall * a / (2 * np.pi)
    n = len(a)
    rows = lambda *pairs: np.array([[P(a[i], r, y[i] + h) for r, h in pairs] for i in range(n)])
    # Small red lights stand inside the parapet: the ramp and the inner faces catch them, the outside only a trace
    trace = np.tile([0.13, 0.05], n) * lit(RED_LIT, 1.0)
    cloth(b, rows((r_in, 0), (r_out - 0.1, 0)), color=(116, 48, 46), mat=PAINT, light=np.tile([0.08, 0.30], n) * lit(RED_LIT, 1.0), ao=np.tile([0.45, 0.62], n) * np.repeat(np.where(a < 2 * np.pi, 1.4, 1.0), 2))
    cloth(b, rows((r_in, -0.28), (r_out - 0.1, -0.28)), flip=True, color=RED_DARK, mat=PAINT, ao=0.4)
    def ring_wall(r, lo, hi, out, color, **kw):
        nr = np.array([[np.cos(t), 0, -np.sin(t)] for t in a]) * out
        v = np.array([[P(a[i], r, y[i] + h) for h in (lo, hi)] for i in range(n)]).reshape(-1, 3)
        k = np.arange(n - 1) * 2
        tri = np.concatenate([np.stack([k, k + 2, k + 3], 1), np.stack([k, k + 3, k + 1], 1)])
        b.add(v, np.repeat(nr, 2, 0), tri if out > 0 else tri[:, ::-1], color=color, mat=PAINT, **kw)
    ring_wall(r_out, -0.36, 1.08, 1, RED_LIT, light=trace, ao=np.tile([0.72, 1.0], n))
    ring_wall(r_out - 0.10, 0.0, 1.08, -1, RED_LIT, ao=0.6, light=np.tile([0.45, 0.16], n) * lit(RED_LIT, 1.0))
    cloth(b, rows((r_out - 0.11, 1.08), (r_out + 0.01, 1.08)), color=(126, 46, 48), mat=PAINT)
    # Trough bridge from the terrace; it opens into the drum where the ramp begins
    line, ys = np.array(TROUGH)[:, :2], [p[2] for p in TROUGH]
    w = 1.75
    for (p, h0), (q, h1) in zip(zip(line, ys), zip(line[1:], ys[1:])):
        t = (q - p) / np.linalg.norm(q - p)
        s = np.array([t[1], -t[0]])
        L = lambda pt, o, h: site.p(*(pt + s * o), h - NAVD)
        quad(b, [L(p, -w, h0), L(p, w, h0), L(q, w, h1), L(q, -w, h1)], color=(120, 62, 60), mat=PAINT, ao=0.8)
        quad(b, [L(q, -w, h1 - 0.62), L(q, w, h1 - 0.62), L(p, w, h0 - 0.62), L(p, -w, h0 - 0.62)], color=RED_DARK, mat=PAINT, ao=0.5)
        for o in (-1, 1):
            out = [L(p, o * (w + 0.14), h0 - 0.66), L(q, o * (w + 0.14), h1 - 0.66), L(q, o * (w + 0.14), h1 + 1.1), L(p, o * (w + 0.14), h0 + 1.1)]
            inn = [L(p, o * w, h0), L(q, o * w, h1), L(q, o * w, h1 + 1.1), L(p, o * w, h0 + 1.1)]
            cap = [L(p, o * w, h0 + 1.1), L(q, o * w, h1 + 1.1), L(q, o * (w + 0.14), h1 + 1.1), L(p, o * (w + 0.14), h0 + 1.1)]
            quad(b, out if o > 0 else out[::-1], color=RED_LIT, mat=PAINT, light=lit(RED_LIT, 0.08))
            quad(b, inn[::-1] if o > 0 else inn, color=RED_LIT, mat=PAINT, ao=0.85, light=lit(RED_LIT, 0.3))
            quad(b, cap[::-1] if o < 0 else cap, color=(126, 46, 48), mat=PAINT)
    for e, n_ in ((22.3, -487.2), (19.9, -472.6)):
        b.tube([site.p(e, n_, ground((e, n_)) - 1.0), site.p(e, n_, 70.6 - NAVD)], 0.46, sides=14, caps=False, color=RED, mat=PAINT)


def wall_line(b, f, site, line, foot, top, thick=0.36, rail=True):
    """Upright concrete wall with a kerb and cables on it. The land it holds lies to the right of the line."""
    p = np.asarray(line, float)
    d = np.gradient(p, axis=0)
    d /= np.linalg.norm(d, axis=1, keepdims=True)
    right = np.stack([d[:, 1], -d[:, 0]], 1)
    back = p + right * thick
    foot = np.broadcast_to(foot, len(p))
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
    P = lambda q, y: site.p(*q, y - NAVD)
    for i in range(len(p) - 1):
        v = [P(p[i + 1], foot[i + 1]), P(p[i], foot[i]), P(p[i], top), P(p[i + 1], top)]
        uv = [(s[i + 1], 0), (s[i], 0), (s[i], top - foot[i]), (s[i + 1], top - foot[i + 1])]
        n = np.cross(np.subtract(v[1], v[0]), np.subtract(v[2], v[0]))
        o = np.array([-right[i][0], 0, right[i][1]])
        flip = np.dot(n, o) < 0
        quad(b, v[::-1] if flip else v, uv=uv[::-1] if flip else uv, color=CONC_DARK, mat=CONCRETE)
        w = [P(back[i], top - 1.2), P(back[i + 1], top - 1.2), P(back[i + 1], top), P(back[i], top)]
        n = np.cross(np.subtract(w[1], w[0]), np.subtract(w[2], w[0]))
        quad(b, w[::-1] if np.dot(n, o) > 0 else w, color=CONC, mat=CONCRETE)
        c = [P(p[i], top), P(p[i + 1], top), P(back[i + 1], top), P(back[i], top)]
        n = np.cross(np.subtract(c[1], c[0]), np.subtract(c[2], c[0]))
        quad(b, c[::-1] if n[1] < 0 else c, color=CONC, mat=CONCRETE)
    if rail:
        railing(f, [(*(q - (site.e, site.n)), top - NAVD - site.y) for q in (p + back) / 2], h=0.72, post=2.4, kind="cables", color=GALV)


def steps(b, site):
    """Long rows to sit on between the two promenades."""
    line = np.array(hall.STEPS)
    d = np.gradient(line, axis=0)
    d /= np.linalg.norm(d, axis=1, keepdims=True)
    side = np.stack([d[:, 1], -d[:, 0]], 1)
    for k in range(9):
        y = 69.08 + hall.RISE * (k + 1)
        a, c = line + side * (hall.RUN * k - 0.32), line + side * (hall.RUN * (k + 1) - 0.32)
        land = ground(c + side * 0.25) + NAVD
        for i in range(len(line) - 1):
            if max(land[i], land[i + 1]) > y + 0.02 and k > 3 or y > max(land[i], land[i + 1]) + 0.42:
                continue
            P = lambda q, h: site.p(*q, h - NAVD)
            toward(b, [P(a[i], y - hall.RISE - 0.05), P(a[i + 1], y - hall.RISE - 0.05), P(a[i + 1], y), P(a[i], y)], (-side[i][0], 0, side[i][1]), color=(150, 145, 136), mat=CONCRETE, ao=(0.6, 0.6, 1, 1))
            toward(b, [P(a[i], y), P(a[i + 1], y), P(c[i + 1], y), P(c[i], y)], (0, 1, 0), color=CONC, mat=CONCRETE)


def island(b, f, site, ring, level, rim, gaps, seed):
    """A raised island: battered timber skirt, thick white rim. gaps: plans where people walk in, without a rim."""
    p = hall.smoothed(ring)
    if shapely.Polygon(p).exterior.is_ccw:
        p = p[::-1]
    n = len(p)
    d = np.roll(p, -1, 0) - np.roll(p, 1, 0)
    d /= np.linalg.norm(d, axis=1, keepdims=True)
    inner = np.stack([d[:, 1], -d[:, 0]], 1)  # clockwise ring: right is inside
    if not shapely.Polygon(p).contains(shapely.Point(p[0] + inner[0] * 0.3)):
        inner = -inner
    s = np.r_[0, np.cumsum(np.linalg.norm(np.roll(p, -1, 0) - p, axis=1))]
    out = ground(p - inner * 2.2) + NAVD
    foot = np.minimum(out, level) - 0.7
    P = lambda q, y: site.p(*q, y - NAVD)
    white = (206, 203, 194)
    for i in range(n):
        j = (i + 1) % n
        mid = shapely.Point((p[i] + p[j]) / 2)
        open_ = any(shapely.Polygon(g).contains(mid) for g in gaps)
        top = level + 0.04 if open_ else rim
        lean = lambda k: p[k] + inner[k] * min(0.12 * (level - foot[k]), 0.7)
        v = [P(lean(j), foot[j]), P(lean(i), foot[i]), P(p[i] + inner[i] * 0.05, level - 0.22), P(p[j] + inner[j] * 0.05, level - 0.22)]
        hgt = level - 0.22 - min(foot[i], foot[j])
        uv = [(0, s[i + 1]), (0, s[i]), (hgt, s[i]), (hgt, s[i + 1])]
        o = np.array([-inner[i][0], 0, inner[i][1]])
        def face(v, uv=None, **kw):
            m = np.cross(np.subtract(v[1], v[0]), np.subtract(v[2], v[0]))
            flip = np.dot(m, kw.pop("way", o)) < 0
            quad(b, v[::-1] if flip else v, uv=None if uv is None else uv[::-1] if flip else uv, **kw)
        if level - 0.22 > foot[i] + 0.8:
            face(v, uv, color=(104, 74, 54), mat=WOOD, ao=0.85)
        face([P(p[i], level - 0.22), P(p[j], level - 0.22), P(p[j], top), P(p[i], top)], color=white, mat=CONCRETE)
        w = 0.42
        up_ = np.array([0, 1.0, 0])
        face([P(p[i], top), P(p[j], top), P(p[j] + inner[j] * w, top), P(p[i] + inner[i] * w, top)], color=white, mat=CONCRETE, way=up_)
        if not open_:
            face([P(p[i] + inner[i] * w, level - 0.1), P(p[j] + inner[j] * w, level - 0.1), P(p[j] + inner[j] * w, top), P(p[i] + inner[i] * w, top)], color=white, mat=CONCRETE, way=-o)
        if level - foot[i] > 2.0:  # amber line under the rim
            face([P(p[i] - inner[i] * 0.012, level - 0.20), P(p[j] - inner[j] * 0.012, level - 0.20), P(p[j] - inner[j] * 0.012, level - 0.13), P(p[i] - inner[i] * 0.012, level - 0.13)], color=AMBER, mat=LAMP, light=0.55, prog=WITH_LAMPS)


def round_table(color=(196, 92, 40)):
    """Low disc on a stem, orange, as on both islands."""
    b = MeshBuilder("disc")
    b.lathe([(0.10, 0), (0.09, 0.40), (0.62, 0.42), (0.62, 0.47), (0, 0.47)], sides=16, color=color, mat=PAINT)
    return b


def pole(h, arm=0.5):
    """Slim galvanised pole with one flat head, along the promenades."""
    b = MeshBuilder("pole")
    b.tube([(0, 0, 0), (0, h, 0)], [0.07, 0.045], sides=7, color=GALV, mat=METAL)
    b.beam((0, h - 0.05, 0.05), (0, h - 0.05, -arm), 0.16, 0.06, caps=True, color=(90, 92, 94), mat=PAINT)
    b.box((0, h - 0.085, -arm * 0.62), (0.14, 0.012, 0.34), color=(255, 226, 186), mat=LAMP, light=10.0, prog=WITH_LAMPS)
    return b


def plant_room(b, f, site):
    """Machine for the hall on a slab at the foot of the terrace wall, with a stair beside it."""
    fr = Frame(-13.6, -550.6, 140.0)
    y = 70.35 - NAVD - site.y
    r = lambda *v: site.ring(fr.rect(*v))
    b.prism(shapely.Polygon(r(-2.6, -2.6, 2.6, 2.6)), y - 2.4, y, color=CONC_DARK, mat=CONCRETE)
    b.prism(shapely.Polygon(r(-1.5, -1.3, 1.5, 1.3)), y, y + 1.75, color=(158, 156, 150), mat=CORRUGATED)
    railing(f, [(*np.subtract(p, (site.e, site.n)), y) for p in (fr(-2.5, 2.5), fr(-2.5, -2.5), fr(2.5, -2.5))], h=1.07, post=1.7, kind="solid", color=GALV)


def furnish(b, f, site):
    """What stands on the islands and along the promenades."""
    for e, n in ((57.5, -484.0), (78.2, -466.2), (98.4, -450.0), (117.2, -436.2), (137.2, -422.2)):
        stand(b, pole(6.2), site, e, n, -41, 0.04)
    for e, n, h in ((29.2, -504.2, 3.9), (21.8, -514.8, 3.9), (16.8, -523.2, 3.9), (3.4, -541.0, 3.9), (151.8, -374.2, 4.6), (168.8, -376.8, 4.6), (140.8, -394.8, 4.6), (113.2, -424.8, 4.5), (90.6, -437.2, 3.2)):
        lvl = hall.NORTH_LEVEL if e > 138 else hall.SOUTH_LEVEL if e > 88 else hall.FLOOR
        place(b, pole(h, 0.35), e, n, lvl - NAVD, 200, site)
    south, north = hall.SOUTH_LEVEL - NAVD, hall.NORTH_LEVEL - NAVD
    for e, n in ((93.6, -422.2), (95.4, -419.0), (97.4, -416.6)):
        place(b, round_table(), e, n, south + 0.05, 0, site)
    for e, n in ((151.8, -380.6), (154.4, -380.0), (163.4, -384.0), (165.2, -386.0)):
        place(b, round_table(), e, n, ground((e, n)), 0, site)
    # Low curved wall between the green and the blue half of the round
    line = shapely.get_coordinates(shapely.LineString(bend([(100.6, -424.6), (103.2, -422.9), (105.6, -420.4), (108.2, -418.4), (110.4, -416.4)])))
    d = np.gradient(line, axis=0)
    d /= np.linalg.norm(d, axis=1, keepdims=True)
    o = np.stack([d[:, 1], -d[:, 0]], 1) * 0.24
    ring = np.concatenate([line - o, (line + o)[::-1]])
    b.prism(shapely.Polygon(site.ring(ring)).buffer(0), south - site.y, south - site.y + 0.45, color=(212, 210, 202), mat=CONCRETE)
    # Rock to climb, and a pergola of dark posts by the round
    for k, (e, n, r, h) in enumerate(((115.2, -418.6, 2.9, 1.9), (117.2, -417.0, 2.2, 1.3), (113.8, -420.6, 1.9, 1.1))):
        boulder(b, site.p(e, n, south + h * 0.32), (r * 1.5, h * 1.35, r), 60 + k, color=(116, 104, 92))
    posts = [(98.6, -429.0), (100.8, -430.3), (103.0, -430.6), (105.4, -430.0), (107.6, -428.6)]
    for e, n in posts:
        b.beam(site.p(e, n, south), site.p(e, n, south + 2.75), 0.11, 0.11, up=(1, 0, 0), color=(40, 36, 34), mat=PAINT)
    for (e, n), (g, m) in zip(posts, posts[1:]):
        b.beam(site.p(e, n, south + 2.75), site.p(g, m, south + 2.75), 0.14, 0.18, color=(40, 36, 34), mat=PAINT)
    b.beam(site.p(94.0, -437.2, south + 1.35), site.p(97.4, -434.2, south + 0.15), 0.55, 0.05, color=(30, 30, 32), mat=PAINT)
    boulder(b, site.p(93.2, -437.8, south + 0.5), (2.2, 1.5, 1.8), 66, color=(120, 108, 94))
    # Short white benches on an arc round the larger bed
    for k in range(9):
        t = np.radians(150 + k * 17)
        e, n = 162.6 + 7.2 * np.sin(t), -385.4 + 5.6 * np.cos(t)
        x, y, z = site.p(e, n, max(ground((e, n)), north) + 0.22)
        b.box((x, y, z), (1.5, 0.44, 0.42), yaw=t, color=(210, 208, 200), mat=CONCRETE)


def meander(b, site):
    """Two leaning lattice masts of stainless steel on waving concrete feet: a stand-in for the wind sculpture of 2014."""
    for e, n, seed, h in ((165.0, -404.0, 1, 11.9), (169.5, -400.5, 2, 10.6)):
        rng = np.random.default_rng(seed)
        y = 70.35 - NAVD
        for k in range(3):
            a = k * 2 * np.pi / 3 + 0.4 * seed
            foot = []
            for t in np.linspace(0, 1, 7):
                r = 1.25 - 0.75 * t + 0.16 * np.sin(t * 7 + k)
                foot.append(site.p(e + r * np.cos(a + 0.35 * np.sin(t * 5)), n + r * np.sin(a + 0.35 * np.sin(t * 5)), y - 0.3 + 3.3 * t))
            b.tube(foot, [0.17, 0.16, 0.15, 0.15, 0.14, 0.13, 0.12], sides=8, color=(182, 176, 164), mat=CONCRETE)
        # Lattice: three chords that lean over each other, tied by rungs
        chords = []
        for k in range(3):
            a = k * 2 * np.pi / 3 + 0.4 * seed
            pts = []
            for t in np.linspace(0, 1, 9):
                r = 0.46 * (1 - t) + 0.07
                sway = np.array([0.9 * np.sin(t * 2.6 + seed), 0.7 * np.sin(t * 3.4 + 2 * seed)]) * t
                pts.append(site.p(e + r * np.cos(a + t) + sway[0], n + r * np.sin(a + t) + sway[1], y + 2.9 + (h - 2.9) * t))
            chords.append(np.array(pts))
            b.tube(pts, 0.036, sides=5, color=(196, 200, 204), mat=METAL)
        for i in range(8):
            for k in range(3):
                b.beam(tuple(chords[k][i]), tuple(chords[(k + 1) % 3][i + 1]), 0.028, 0.028, color=(196, 200, 204), mat=METAL)


def build(site):
    b, f = MeshBuilder("landing"), MeshBuilder("landing-fine")
    roof(b, f, site)
    tower(b, f, site)
    drum(b, f, site)
    wall_line(b, f, site, hall.WALL[::-1], np.array(hall.BANK)[::-1] - 1.0, hall.FLOOR + 0.42)
    wall_line(b, f, site, hall.CORNER[:-1][::-1], 68.3, hall.FLOOR + 0.42)
    steps(b, site)
    island(b, f, site, hall.SOUTH_ISLAND, hall.SOUTH_LEVEL, 70.0, [[(101.5, -437.5), (103.0, -433.5), (113.0, -425.0), (117.5, -424.5), (110.0, -433.0)]], 1)
    island(b, f, site, hall.NORTH_ISLAND, hall.NORTH_LEVEL, 71.2, [[(158.5, -402.5), (157.5, -399.5), (167.0, -392.0), (170.5, -393.0), (163.0, -401.0)]], 2)
    plant_room(b, f, site)
    furnish(b, f, site)
    meander(b, site)
    return b, f
