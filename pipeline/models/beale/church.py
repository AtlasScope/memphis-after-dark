"""East end of the street: First Baptist Church, Ida B. Wells Plaza and the red house called The Palace."""
import numpy as np
import shapely
from shapely import affinity

import arch
import statues
from kit import *
from kit import BLACK, LIT, SITE
from mesh_format import BRICK, CONCRETE, GLASS, LAMP, MATTE, METAL, PAINT, PLANTING, STONE, WAREHOUSE, WITH_LAMPS, WOOD
from neon import Sign
from south import disc_, lantern

WHITE_WASH, SHADE, OLIVE = (198, 193, 180), (186, 181, 168), (120, 116, 84)
STAINED = ((62, 74, 120), (120, 52, 58), (150, 118, 60), (58, 98, 92))


def leaded(fr, shape, out=-0.12):
    """Stained glass as dark lights between lead bars; at night a lamp in the nave gives it a faint colour."""
    x0, y0, x1, y1 = shape.bounds
    fr.sheet(fr.m, shape, out, color=(44, 46, 60), mat=GLASS)
    n, m = max(2, int((x1 - x0) / 0.32)), max(2, int((y1 - y0) / 0.4))
    for i in range(n):
        for j in range(m):
            cell = rect(x0 + (x1 - x0) * i / n + 0.02, y0 + (y1 - y0) * j / m + 0.02, x0 + (x1 - x0) * (i + 1) / n - 0.02, y0 + (y1 - y0) * (j + 1) / m - 0.02).intersection(shape)
            if cell.area > 0.004 and cell.geom_type == "Polygon":
                fr.sheet(fr.f, cell, out + 0.012, color=STAINED[(i * 5 + j * 3 + i * j) % 4], mat=GLASS, light=0.0035, prog=WITH_LAMPS)


def church(bl):
    """Two square towers and a gable with one great round window, brick under white plaster, 1869 to 1885."""
    b, f = bl.m, bl.f
    y = 18.42
    bl.ground(y)
    o = np.array([1019.3, -651.9])
    u, v = np.array([0.9938, -0.1115]), np.array([0.1115, 0.9938])
    P = lambda a, c: o + u * a + v * c
    W, D = 19.2, 29.6
    kw = {"color": WHITE_WASH, "mat": MATTE}
    trim = {"color": SHADE, "mat": STONE}
    ring = [P(0, 0), P(0, -D), P(W, -D), P(W, 0)]
    bl.plans.append(np.array(ring))
    eave, ridge = 14.0, 19.3
    # Long sides: six bays between flat piers, three rows of windows
    sides = [Front(bl, P(0, 0), P(0, -D), y), Front(bl, P(W, -D), P(W, 0), y)]
    for k, g in enumerate(sides):
        L = g.length
        n = 7
        xs = [(i + 0.5) * L / n for i in range(n)]
        low = [sash(g, x, 1.2, 1.05, 2.4, rise=0.16, lights=(2, 4), frame=(196, 192, 180), hood="seg", sill=0.08, trim=SHADE, depth=0.3, level=0.006, mat=STONE) for i, x in enumerate(xs) if not (k == 0 and i == 1)]
        main = [sash(g, x, 5.5, 1.1, 3.6, rise=0.22, lights=(1, 1), frame=OLIVE, hood="seg", sill=0.1, trim=SHADE, depth=0.32, level=0.006, blinds=0.0, mat=STONE) for x in xs]
        top = [arched(x, 1.0, 10.45, 11.75, 0.14) for x in xs]
        holes = [*low, *main, *top]
        if k == 0:
            holes.append(rect(xs[1] - 0.55, -0.2, xs[1] + 0.55, 2.35))
            g.box(b, xs[1] - 0.52, xs[1] + 0.52, 0.0, 2.3, -0.3, -0.2, color=(150, 36, 52), mat=PAINT)
            for d in (-0.24, 0.24):
                for h in (0.3, 1.25):
                    g.box(f, xs[1] + d - 0.17, xs[1] + d + 0.17, h, h + 0.75, -0.2, -0.18, color=(134, 30, 46), mat=PAINT)
        g.wall(-SUNK, eave, holes, 0.3, **kw)
        for h in top:
            leaded(g, h)
        for i in range(n + 1):
            x = min(max(i * L / n, 0.3), L - 0.3)
            g.box(b, x - 0.3, x + 0.3, -1.0, 12.9, 0, 0.14, **kw)
        g.band(4.35, 0.3, 0.2, **trim)
        g.band(0.0, 0.55, 0.1, **kw)
        g.band(9.9, 0.16, 0.08, **trim)
        g.dentils(12.95, 0.2, 0.16, 0.16, 0.42, **trim)
        g.moulding(b, [(0, 0), (0.2, 0.02), (0.24, 0.2), (0.42, 0.34), (0.42, 0.5), (0, 0.55)], 13.15, **trim)
    # Roof and the plain rear gable
    m = W / 2
    top = lambda a, c, h: arch.up(np.array(bl.rel([P(a, c)])[0]), y + h)
    slate = {"color": (86, 95, 105), "mat": MATTE}
    b.flat([top(-0.4, 0.4, eave - 0.1), top(-0.4, -D - 0.3, eave - 0.1), top(m, -D - 0.3, ridge), top(m, 0.4, ridge)], [(0, 1, 2, 3)], **slate)
    b.flat([top(W + 0.4, -D - 0.3, eave - 0.1), top(W + 0.4, 0.4, eave - 0.1), top(m, 0.4, ridge), top(m, -D - 0.3, ridge)], [(0, 1, 2, 3)], **slate)
    rear = Front(bl, P(0, -D), P(W, -D), y)
    holes = [arched(x, 1.2, 5.5, 9.0, 0.6) for x in (4.6, 9.6, 14.6)]
    rear.sheet(b, shapely.Polygon([(0, -SUNK), (W, -SUNK), (W, eave), (m, ridge + 0.1), (0, eave)]).difference(shapely.union_all(holes)), 0.0, both=True, thick=0.35, **kw)
    for h in holes:
        rear.sheet(b, h, -0.2, color=(44, 46, 60), mat=GLASS)
    # Front bay between the towers with its gable wall
    out = 5.35
    c0, c1 = 5.1, 14.4
    bay = Front(bl, P(c1, out), P(c0, out), y)
    B = bay.length
    h0, h1 = 18.95, 21.35
    circle_ = disc_big(B / 2, 14.6, 1.75)
    portals = [arched(B / 2 + d, 1.5, 1.75, 5.2, 0.75) for d in (-2.55, 0.0, 2.55)]
    tall = [arched(B / 2 + d, 1.15, 7.0, 11.2, 0.57) for d in (-2.55, 0.0, 2.55)]
    shape = shapely.Polygon([(0, -SUNK), (B, -SUNK), (B, h0), (B / 2, h1), (0, h0)])
    holes = [circle_, *portals, *tall]
    bay.sheet(b, shape.difference(shapely.union_all(holes)), 0.0, both=True, thick=0.4, **kw)
    LIT.append((bay, holes, WHITE_WASH, False, 0.0, h0))
    leaded(bay, circle_, -0.25)
    for r0, r1, d in ((1.75, 2.05, 0.14), (2.05, 2.25, 0.07)):
        bay.sheet(b, disc_big(B / 2, 14.6, r1).difference(disc_big(B / 2, 14.6, r0)), d, thick=d, **trim)
    for a in np.linspace(0, np.pi, 5)[:-1]:
        bay.beam(f, (B / 2 - 1.75 * np.cos(a), 14.6 - 1.75 * np.sin(a), -0.17), (B / 2 + 1.75 * np.cos(a), 14.6 + 1.75 * np.sin(a), -0.17), 0.09, 0.09, **trim)
    bay.sheet(f, disc_big(B / 2, 14.6, 0.62).difference(disc_big(B / 2, 14.6, 0.5)), -0.12, thick=0.1, **trim)
    for h in tall:
        leaded(bay, h, -0.25)
        hooded(bay, h, trim)
    for h in portals:
        hooded(bay, h, trim, 0.26)
        x0, y0, x1, _ = h.bounds
        bay.sheet(b, h, -0.3, color=(92, 44, 40), mat=WOOD)
        for d in (0.27, 0.73):
            for q in (2.0, 3.0):
                x = x0 + (x1 - x0) * d
                bay.box(f, x - 0.24, x + 0.24, q, q + 0.8, -0.3, -0.27, color=(78, 36, 34), mat=WOOD)
        bay.sheet(f, h.intersection(rect(x0, 4.3, x1, 6)), -0.28, color=(110, 86, 58), mat=GLASS, light=0.02, prog=WITH_LAMPS)
        bay.beam(f, ((x0 + x1) / 2, 1.75, -0.28), ((x0 + x1) / 2, 4.3, -0.28), 0.03, 0.03, color=(40, 22, 20), mat=PAINT)
    bay.band(6.2, 0.26, 0.16, **trim)
    bay.band(12.05, 0.18, 0.1, **trim)
    for s0, y0, s1, y1 in ((0, h0, B / 2, h1), (B, h0, B / 2, h1)):
        bay.beam(b, (s0, y0 + 0.02, -0.15), (s1, y1 + 0.02, -0.15), 0.62, 0.2, **trim)
        bay.beam(b, (s0, y0 - 0.38, 0.05), (s1, y1 - 0.38, 0.05), 0.12, 0.16, **trim)
        for t in np.linspace(0.04, 0.96, 14):
            bay.box(f, s0 + (s1 - s0) * t - 0.08, s0 + (s1 - s0) * t + 0.08, y0 + (y1 - y0) * t - 0.72, y0 + (y1 - y0) * t - 0.48, 0, 0.1, **trim)
    lid = [top(c0, out, h0), top(c0, 0.2, h0 - 1.0), top((c0 + c1) / 2, 0.2, h1 - 0.9), top((c0 + c1) / 2, out, h1)]
    b.flat(lid, [(3, 2, 1, 0), (0, 1, 2, 3)], **slate)
    lid = [top(c1, out, h0), top(c1, 0.2, h0 - 1.0), top((c0 + c1) / 2, 0.2, h1 - 0.9), top((c0 + c1) / 2, out, h1)]
    b.flat(lid, [(3, 2, 1, 0), (0, 1, 2, 3)], **slate)
    # Steps from both sides up to a landing before the three doors
    st = {"color": (170, 166, 154), "mat": CONCRETE}
    bay.box(b, B / 2 - 3.6, B / 2 + 3.6, -1.0, 1.7, 0, 1.7, skip=(), **st)
    n = 10
    for k in range(n):
        for d in (-1, 1):
            x0, x1 = sorted((B / 2 + d * (3.6 + 0.3 * k), B / 2 + d * (3.6 + 0.3 * (k + 1))))
            bay.box(b, x0, x1, -1.0, 1.7 * (1 - (k + 1) / (n + 1)), 0.1, 1.6, skip=(), **st)
    w0 = [(B / 2 - 6.6, 0.15), (B / 2 - 3.6, 1.7), (B / 2 + 3.6, 1.7), (B / 2 + 6.6, 0.15)]
    for (x0, y0), (x1, y1) in zip(w0, w0[1:]):
        for h in (0.95, 0.5):
            bay.beam(f, (x0, y0 + h, 1.64), (x1, y1 + h, 1.64), 0.045, 0.045, color=BLACK, mat=PAINT)
        for t in np.linspace(0, 1, 5):
            bay.beam(f, (x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, 1.64), (x0 + (x1 - x0) * t, y0 + (y1 - y0) * t + 0.95, 1.64), 0.03, 0.03, color=BLACK, mat=PAINT)
    # Towers: a battered foot, a moulded offset, medallions, louvred openings, a low cap
    for a0, a1 in ((0.6, 5.1), (14.4, 18.95)):
        p = [P(a0, out), P(a0, 0.5), P(a1, 0.5), P(a1, out)]
        bl.plans.append(np.array(p))
        for i in range(4):
            g = Front(bl, p[i], p[(i + 1) % 4], y)
            T = g.length
            front = i == 3
            inner = (i == 2 and a0 < 6) or (i == 0 and a0 > 6)
            y0 = 12.0 if i == 1 or inner else -SUNK
            t = T / 2
            bell = arched(t, 1.5, 15.3, 18.6, 0.75)
            lowdoor = [sash(g, t, 1.6, 0.95, 2.3, rise=0.18, frame=OLIVE, hood="seg", sill=0.08, trim=SHADE, depth=0.3, level=0.006, mat=STONE)] if y0 < 0 else []
            mid = [arched(t, 0.95, 10.0 - 3.0, 9.0, 0.47)] if front else []
            g.wall(y0, 20.3, [bell, *lowdoor, *mid], 0.35, **kw)
            for h in mid:
                leaded(g, h)
            g.sheet(b, bell, -0.3, color=(58, 58, 60), mat=PAINT)
            for k in range(13):
                g.beam(f, (t - 0.72, 15.4 + 0.24 * k, -0.1), (t + 0.72, 15.4 + 0.24 * k, -0.1), 0.14, 0.03, color=(150, 146, 134), mat=PAINT)
            hooded(g, bell, trim)
            if y0 < 0:
                for x in (0.0, T - 0.5):
                    g.box(b, x, x + 0.5, -1.0, 5.4, 0, 0.28, **kw)
                g.dentils(5.35, 0.22, 0.28, 0.2, 0.42, **trim)
                g.moulding(b, [(0, 0), (0.36, 0.0), (0.4, 0.14), (0.4, 0.3), (0.05, 1.9)], 5.57, -0.05, T + 0.05, **trim)
            g.moulding(b, [(0, 0), (0.12, 0.05), (0.2, 0.16), (0.3, 0.24), (0.3, 0.42), (0.02, 0.52)], 9.55, -0.1, T + 0.1, **trim)
            if front or not inner:
                g.sheet(f, disc_big(t, 12.6, 0.78).difference(disc_big(t, 12.6, 0.6)), 0.08, thick=0.08, **trim)
                g.sheet(f, disc_big(t, 12.6, 0.42).difference(disc_big(t, 12.6, 0.34)), 0.05, thick=0.05, **trim)
            g.band(14.3, 0.22, 0.14, **trim)
            g.dentils(19.1, 0.24, 0.16, 0.18, 0.4, **trim)
            g.moulding(b, [(0, 0), (0.24, 0.0), (0.28, 0.2), (0.46, 0.34), (0.46, 0.52), (0.0, 0.56)], 19.35, -0.2, T + 0.2, **trim)
            for x in (0.0, T - 0.55):
                g.box(b, x, x + 0.55, 10.1, 19.1, 0, 0.1, **kw)
        q = arch.ccw(bl.rel(p))
        eaves, c = arch.grow(q, 0.1), q.mean(0)
        for i in range(4):
            e0, e1 = eaves[i], eaves[(i + 1) % 4]
            s0, s1 = c + (e0 - c) * 0.45, c + (e1 - c) * 0.45
            b.flat([arch.up(e0, y + 20.3), arch.up(e1, y + 20.3), arch.up(s1, y + 20.85), arch.up(s0, y + 20.85)], [(0, 1, 2, 3)], **kw)
        b.flat([arch.up(c + (e - c) * 0.45, y + 20.85) for e in eaves], [(0, 1, 2, 3)], color=(70, 72, 76), mat=MATTE)
    # Bell-shaped lamp on the corner of the west tower, light over the doors
    g = Sign("church_lamps", "church", "dusk")
    g.floor = y
    fr = Front(bl, P(5.1, out), P(0.6, out), y)
    for q in (fr.world(4.2, 3.9, 0.75), bay.world(B / 2 - 3.85, 5.0, 0.5), bay.world(B / 2 + 3.85, 5.0, 0.5)):
        c = q - np.array([bl.origin[0], 0, -bl.origin[1]])
        f.lathe([(0.0, 0.34), (0.05, 0.3), (0.09, 0.14), (0.2, 0.0), (0.17, 0.0)], center=c, sides=10, color=BLACK, mat=PAINT)
        g.tube([q + [0, 0.0, 0]], "bulb", 0.07)
        g.lamp(q - [0, 0.06, 0], 1500, "bulb", face=np.array([0.0, -1.0, 0.0]))
    fr.beam(f, (4.2, 4.3, 0.75), (4.2, 4.5, 0.0), 0.03, 0.03, color=BLACK, mat=PAINT)
    # Church board on the lawn beside the tower
    s = Front(bl, np.array([1041.2, -650.4]), np.array([1038.9, -650.1]), 18.2)
    s.box(b, 0, 2.3, 0.7, 1.9, -0.1, 0.1, color=(60, 44, 38), mat=WOOD, skip=())
    s.box(b, 0.1, 2.2, 0.78, 1.82, 0.1, 0.11, color=(214, 210, 198), mat=PAINT)
    for x in (0.1, 2.1):
        s.box(b, x - 0.08, x + 0.08, -0.5, 2.0, -0.12, 0.12, color=(60, 44, 38), mat=WOOD, skip=())
    s.text(f, 1.15, 1.5, "FIRST BAPTIST CHURCH", 0.13, "cinzel", out=0.112, depth=0.0, weight=700, color=(40, 36, 40), mat=PAINT)
    s.text(f, 1.15, 1.2, "BEALE STREET", 0.15, "cinzel", out=0.112, depth=0.0, weight=700, color=(110, 36, 40), mat=PAINT)
    bl.place("church", "First Baptist Church, Beale Street", "Built from 1869 to 1885 by a congregation of freed people, one of the first brick churches in the South raised by and for African Americans; Ida B. Wells edited her newspaper here.", ring=np.array([P(0.6, out), P(0, -D), P(W, -D), P(18.95, out)]), top=21.0)


def disc_big(x, y, r):
    a = np.linspace(0, 2 * np.pi, 33)[:-1]
    return shapely.Polygon([(x + r * np.cos(t), y + r * np.sin(t)) for t in a])


def hooded(fr, h, trim, w=0.2):
    """Label moulding round the head of an opening, with small stops."""
    x0, y0, x1, y1 = h.bounds
    spring = y1 - (x1 - x0) / 2 if (x1 - x0) < 3 else y1
    ring = h.buffer(w, quad_segs=6).difference(h).intersection(rect(x0 - 2, min(spring, y1 - 0.25) - 0.15, x1 + 2, y1 + 2))
    fr.sheet(fr.m, ring, 0.12, thick=0.12, **trim)
    for x in (x0 - w / 2, x1 + w / 2):
        fr.box(fr.f, x - w * 0.75, x + w * 0.75, min(spring, y1 - 0.25) - 0.4, min(spring, y1 - 0.25) - 0.15, 0, 0.15, **trim)
    fr.box(fr.m, x0 - 0.15, x1 + 0.15, y0 - 0.16, y0, 0, 0.14, **trim)


def palace(bl):
    """The last brick front of the block east of Fourth Street, painted red, with white windows and ivy."""
    S = SITE["palace"]
    red, white, black = (164, 70, 64), (212, 210, 202), (32, 32, 34)
    b, f = bl.m, bl.f
    mass(bl, "palace", 9.1, 9.55, red, coping=(180, 176, 166), back=red, roof_color=(206, 206, 202))
    rooftop(bl, "palace", 9.1, 131, 1.4)
    fr = Front.of(bl, "palace")
    L = fr.length
    xs = [1.75, L / 2, L - 1.75]
    up = [sash(fr, x, 5.1, 2.0, 2.25, pair=2, lights=(1, 1), frame=white, sill=0.1, trim=white, hood="flat", level=0.006) for x in xs]
    spans = [(0.6, 3.1), (L / 2 - 1.5, L / 2 + 1.5), (L - 3.1, L - 0.6)]
    fr.shops(9.55, up, spans, 3.05, red, worn=0.3)
    kw = {"glass": (0.75, 2.5), "door_color": (60, 40, 36)}
    shopfront(fr, *spans[0], 3.05, [("W", 1.0), ("W", 1.0)], "street", "dark", white, **kw)
    shopfront(fr, *spans[1], 3.05, [("W", 0.7), ("DD", 1.6), ("W", 0.7)], "street", "dark", white, **kw)
    shopfront(fr, *spans[2], 3.05, [("W", 1.0), ("W", 1.0)], "street", "dark", white, **kw)
    fr.box(b, L / 2 - 2.1, L / 2 + 2.1, 3.2, 3.75, 0, 0.12, color=black, mat=PAINT)
    # Dark cornice on paired brackets
    dark = {"color": (46, 40, 38), "mat": PAINT}
    fr.band(7.95, 0.12, 0.08, **dark)
    fr.moulding(b, [(0, 0), (0.1, 0.0), (0.12, 0.1), (0.55, 0.2), (0.6, 0.36), (0, 0.42)], 8.75, -0.05, L + 0.05, **dark)
    for x in np.linspace(0.3, L - 0.3, 14):
        fr.moulding(f, [(0.0, 0), (0.12, 0.08), (0.18, 0.4), (0.44, 0.62), (0.44, 0.72), (0, 0.74)], 8.05, x - 0.07, x + 0.07, **dark)
    # Ivy over the west wall
    west = Front.of(bl, "palace", 2)
    rng = np.random.default_rng(8)
    for _ in range(150):
        x = rng.uniform(2.0, 9.5) if rng.random() < 0.7 else rng.uniform(0.8, 13.0)
        h = 9.4 * rng.random() ** 0.8
        r = rng.uniform(0.35, 0.85)
        blob = shapely.Polygon([(x + r * rng.uniform(0.7, 1.15) * np.cos(t), max(-0.2, h + r * rng.uniform(0.7, 1.2) * np.sin(t))) for t in np.linspace(0, 2 * np.pi, 9)[:-1]]).buffer(0)
        g = blob.intersection(rect(0.1, -0.2, west.length - 0.1, 9.5))
        west.sheet(f, g, rng.uniform(0.05, 0.16), color=tuple(int(c * rng.uniform(0.75, 1.15)) for c in (72, 84, 44)), mat=PLANTING)
    for x in (3.0, 7.5, 12.0, 17.0):
        west.box(f, x - 0.1, x + 0.1, 3.6, 3.85, 0, 0.16, color=black, mat=PAINT)
    bl.place("palace", "Red brick house, east of Fourth Street", "The one old front left on its side of the block; the clubs and theaters that stood around it were cleared in the 1970s.", top=9.5)


def wells_plaza(bl):
    """Paving with red squares, a planted bed with the bronze, four small roofs and the memorial wall. Opened on 16 July 2026."""
    b, f = bl.m, bl.f
    ground = bl.floor
    flat = lambda e, n: float(ground(e, n))
    y = 19.05
    bl.ground(y)
    P = shapely.Polygon
    square = P([(968.2, -647.5), (971.0, -642.4), (977.0, -640.0), (999.6, -642.9), (999.8, -656.0), (996.5, -671.5), (975.0, -675.6), (967.4, -670.6)])
    bed = P([(980.6, -643.3), (996.6, -645.2), (996.6, -650.2), (991.0, -656.2)])
    level = lambda e, n: flat(e, n) + 0.05
    spots, k = [], 0
    for i in range(12):
        for j in range(14):
            q = np.array([968.0, -640.0]) + i * np.array([2.9, -0.36]) + j * np.array([-0.32, -2.6])
            if (i * 7 + j * 11 + i * j) % 5 < 2:
                c = affinity.rotate(rect(q[0] - 1.3, q[1] - 1.15, q[0] + 1.3, q[1] + 1.15), -7)
                if square.buffer(-0.6).contains(c) and not c.intersects(bed.buffer(0.6)):
                    spots.append(c)
                    k += 1
    red = shapely.union_all(spots)
    paved(f, bl, square.difference(red).difference(bed), level, 2.2, color=(182, 176, 162), mat=CONCRETE)
    paved(f, bl, red, lambda e, n: flat(e, n) + 0.056, 1.6, color=(140, 80, 66), mat=BRICK)
    # Raised bed with a low wall
    q = arch.ccw(bl.rel(np.array(bed.exterior.coords)[:-1]))
    b.prism(P(q), y - 0.8, y + 0.42, color=(168, 162, 148), mat=CONCRETE)
    b.prism(P(arch.grow(q, -0.3)), y + 0.3, y + 0.47, color=(70, 56, 42), mat=MATTE)
    rng = np.random.default_rng(3)
    inside = P(arch.grow(q, -0.6))
    x0, y0, x1, y1 = inside.bounds
    for _ in range(170):
        e, n = rng.uniform(x0, x1), rng.uniform(y0, y1)
        if not inside.contains(shapely.Point(e, n)) or np.hypot(e - (989.2 - bl.origin[0]), n - (-648.4 - bl.origin[1])) < 1.9:
            continue
        r = rng.uniform(0.25, 0.5)
        color = ((66, 82, 40), (92, 100, 46), (126, 122, 62), (52, 70, 38))[int(rng.integers(0, 4))]
        f.lathe([(r * 0.7, 0.0), (r, r * 0.35), (r * 0.75, r * 0.8), (0, r)], center=(e, y + 0.44, -n), sides=6, color=color, mat=PLANTING)
    # White block and the bronze, looking to the crossing with Fourth Street
    c = np.array([989.2, -648.4]) - bl.origin
    d = np.array([-0.9, 0.44])
    d /= np.hypot(*d)
    s = np.array([-d[1], d[0]])
    block = lambda w, z: P([c + d * z + s * w, c - d * z + s * w, c - d * z - s * w, c + d * z - s * w])
    b.prism(block(1.35, 1.1), y, y + 1.55, color=(206, 204, 196), mat=STONE)
    b.prism(block(1.42, 1.17), y + 1.55, y + 1.66, color=(206, 204, 196), mat=STONE)
    statues.stand(b, "lady", (*c, y + 1.66), d, 1.78, 3400)
    g = Sign("wells_lamps", "street", "dusk")
    g.floor = y + 0.45
    for a, w in ((2.4, -1.5), (2.4, 1.5), (0.4, 2.3)):
        q = c + d * a + s * w
        aim = np.array([c[0], y + 3.4, -c[1]]) - [q[0], y + 0.6, -q[1]]
        aim /= np.linalg.norm(aim)
        f.tube([(q[0], y + 0.4, -q[1]), (q[0], y + 0.62, -q[1])], 0.03, sides=5, color=BLACK, mat=METAL)
        f.tube([np.array([q[0], y + 0.62, -q[1]]), np.array([q[0], y + 0.62, -q[1]]) + aim * 0.24], 0.075, sides=8, color=BLACK, mat=METAL)
        g.tube([np.array([q[0] + bl.origin[0], y + 0.62, -(q[1] + bl.origin[1])]) + aim * 0.25], "bulb", 0.05)
        g.lamp(np.array([q[0] + bl.origin[0], y + 0.62, -(q[1] + bl.origin[1])]) + aim * 0.3, 900, "bulb", face=aim)
    # Four small roofs on dark frames, a table under each
    for e, n in ((995.5, -659.0), (992.0, -663.0), (987.5, -666.5), (983.5, -670.0)):
        q = np.array([e, n]) - bl.origin
        g0 = flat(e, n)
        r = affinity.rotate(rect(-1.55, -1.55, 1.55, 1.55), 38)
        p = np.array(r.exterior.coords)[:-1]
        p = arch.ccw(p + q)
        for i in range(4):
            b.flat([arch.up(p[i], g0 + 2.65), arch.up(p[(i + 1) % 4], g0 + 2.65), arch.up(q, g0 + 3.55)], [(0, 1, 2), (2, 1, 0)], color=(176, 148, 116))
            t = q + (p[i] - q) * 0.9
            b.tube([(t[0], g0 - 0.2, -t[1]), (t[0], g0 + 2.7, -t[1])], 0.05, sides=6, color=(44, 42, 42), mat=METAL)
            b.beam(arch.up(p[i], g0 + 2.63), arch.up(p[(i + 1) % 4], g0 + 2.63), 0.05, 0.08, color=(44, 42, 42), mat=METAL)
        b.lathe([(0.34, 0), (0.06, 0.04), (0.06, 0.7), (0.55, 0.72), (0.55, 0.77), (0, 0.77)], center=(q[0], g0 + 0.05, -q[1]), sides=12, color=(150, 146, 136), mat=CONCRETE)
    for e, n in ((973.5, -650.0), (974.8, -655.5), (972.0, -661.5), (979.5, -659.0), (977.0, -667.0), (984.0, -660.5)):  # round seats
        q = np.array([e, n]) - bl.origin
        b.lathe([(0.38, 0), (0.45, 0.05), (0.45, 0.38), (0.4, 0.44), (0, 0.44)], center=(q[0], flat(e, n) + 0.03, -q[1]), sides=16, color=(190, 186, 174), mat=CONCRETE)
    # White pylon with a round head and dark panels
    fr = Front(bl, np.array([971.2, -646.3]), np.array([972.35, -645.75]), flat(971.8, -646.0))
    W = fr.length
    outline = arched(W / 2, W, -0.4, 3.45, W / 2, 14)
    fr.sheet(b, outline, 0.16, both=True, thick=0.32, color=(212, 212, 208), mat=PAINT)
    for k, col in enumerate(((40, 40, 44), (96, 52, 44), (40, 60, 78))):
        fr.sheet(f, rect(0.16, 0.75 + 0.8 * k, W - 0.16, 1.45 + 0.8 * k), 0.166, color=col, mat=PAINT)
    fr.text(f, W / 2, 2.98, "IDA B. WELLS", 0.1, "league-gothic", out=0.166, depth=0.0, color=(40, 40, 44), mat=PAINT)
    # Dark brick wall towards the church; at its end a pier with a form of bent steel rods, a stand-in for the memorial there
    fr = Front(bl, np.array([1001.5, -644.6]), np.array([1000.0, -657.8]), flat(1000.8, -650.0) - 0.1)
    W = fr.length
    brick = (78, 48, 42)
    fr.box(b, 0, W, -0.8, 1.42, -0.32, 0.0, color=brick, mat=BRICK, skip=())
    fr.box(b, -0.05, W, 1.42, 1.54, -0.38, 0.06, color=(150, 142, 128), mat=STONE, skip=())
    fr.box(b, W - 2.3, W - 1.0, -0.8, 1.48, -0.5, 0.16, color=(140, 118, 84), mat=BRICK, skip=())
    fr.box(b, W - 2.35, W - 0.95, 1.48, 1.6, -0.55, 0.21, color=(150, 142, 128), mat=STONE, skip=())
    fr.box(f, W - 2.08, W - 1.22, 0.2, 1.36, 0.16, 0.18, color=(34, 32, 30), mat=METAL)
    fr.sheet(f, rect(W - 2.08, 0.2, W - 1.22, 1.36).difference(rect(W - 2.05, 0.23, W - 1.25, 1.33)), 0.186, color=(160, 128, 66), mat=METAL)
    for k in range(9):
        fr.box(f, W - 1.98, W - 1.32, 1.18 - 0.1 * k, 1.2 - 0.1 * k, 0.18, 0.184, color=(150, 120, 64), mat=METAL)
    base = W - 1.65
    path = np.array([(0.0, 0.0), (0.06, 0.9), (-0.06, 1.7), (-0.36, 2.3), (-0.85, 2.62), (-1.4, 2.5), (-1.75, 2.1)])
    t0 = np.linspace(0, 1, len(path))
    t1 = np.linspace(0, 1, 15)
    line = np.stack([np.interp(t1, t0, path[:, 0]), np.interp(t1, t0, path[:, 1])], 1)
    line = np.vstack([line[:1], (line[:-2] + 2 * line[1:-1] + line[2:]) / 4, line[-1:]])
    for ringr, m in ((1.0, 15), (0.55, 8)):
        for k in range(m):
            pts = []
            for j, (sx, sy) in enumerate(line):
                q = j / (len(line) - 1)
                r = (0.62 * (1 - q) ** 2.2 + 0.13) * ringr
                a = 2 * np.pi * k / m + 1.6 * q
                tan = line[min(j + 1, len(line) - 1)] - line[max(j - 1, 0)]
                tan = tan / np.hypot(*tan)
                off = np.array([tan[1], -tan[0]]) * r * np.cos(a)
                pts.append(fr.at(base + sx + off[0], 1.6 + sy + off[1], -0.17 + r * 0.55 * np.sin(a)))
            (b if ringr == 1.0 and k % 2 == 0 else f).tube(pts, 0.036, sides=4, color=(66, 42, 32), mat=METAL)
    bl.place("wells_plaza", "Ida B. Wells Plaza", "Opened on 16 July 2026 around the bronze of the journalist that was put up in 2021, beside the church where she edited the Free Speech. Figure and memorial here are stand-ins in place and size.", ring=np.array(square.exterior.coords)[:-1], top=1.0)


def build(bl):
    for make in (church, palace, wells_plaza):
        t = [sum(len(i) for i in b.i) for b in (bl.m, bl.f)]
        make(bl)
        u = [sum(len(i) for i in b.i) for b in (bl.m, bl.f)]
        print(f"  {make.__name__:<14} {u[0] - t[0]:>7} main {u[1] - t[1]:>7} fine")
