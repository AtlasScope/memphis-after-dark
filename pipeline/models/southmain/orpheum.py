"""The Orpheum of 1928 with its marquee and the tall sign on the corner of Beale, and the Halloran Centre beside it.

Axes of the theatre: u from Front Street to Main Street along the auditorium, v towards Beale. Main Street cuts the front off
at a slant of thirteen degrees, so the front is a face of its own from A to B.
"""
from southmain.kit import *  # noqa: F403
from southmain.site import landmark

TAN = brick(160, 139, 110)
CREAM = stone(206, 197, 178)
GLAZED = {**paint(210, 202, 184), "mat": STONE}
RED, GOLD, BULB = paint(176, 32, 38), paint(226, 178, 72), (255, 206, 120)
ORANGE = (255, 90, 42)


def fan(cx, base, r0, r1, a0, a1, n, gap=0.35):
    """Feathers: thin wedges between two circles."""
    out = []
    for k in range(n):
        a = a0 + (a1 - a0) * (k + gap / 2) / n
        b = a0 + (a1 - a0) * (k + 1 - gap / 2) / n
        out.append(poly([(cx + r0 * np.cos(a), base + r0 * np.sin(a)), (cx + r1 * np.cos(a), base + r1 * np.sin(a)), (cx + r1 * 1.04 * np.cos((a + b) / 2), base + r1 * 1.04 * np.sin((a + b) / 2)), (cx + r1 * np.cos(b), base + r1 * np.sin(b)), (cx + r0 * np.cos(b), base + r0 * np.sin(b))]))
    return shapely.MultiPolygon([q for q in out if q.is_valid])


def shell(b, w, r):
    """Relief in the head of an arch: a shell between two scrolls."""
    for k in range(9):
        a = np.pi * (k + 0.5) / 9
        c, s = np.cos(a), np.sin(a)
        b.flat([(0, 0.02, 0.05), (0.62 * r * np.cos(a - 0.15), 0.62 * r * np.sin(a - 0.15), 0.02), (0.68 * r * c, 0.68 * r * s, 0.12), (0.62 * r * np.cos(a + 0.15), 0.62 * r * np.sin(a + 0.15), 0.02)], [(0, 1, 2), (0, 2, 3)], **(CREAM if k % 2 else tone(CREAM, 0.93)))
    for i in (-1, 1):
        t = np.linspace(0, 2.2 * np.pi, 14)
        q = 0.05 + 0.10 * r * (1 - t / t[-1]) * 1.6
        b.tube(np.stack([i * (0.66 * r + q * np.cos(t)), 0.16 * r + q * np.sin(t), np.full(14, 0.06)], 1), 0.045, sides=5, **CREAM)


def cartouche(b, r):
    """Oval shield in a wreath, with a bow above and a drop below."""
    t = np.linspace(0, 2 * np.pi, 17)
    b.tube(np.stack([0.72 * r * np.cos(t), r * np.sin(t), np.full(17, 0.06)], 1), 0.16 * r, sides=6, caps=False, **CREAM)
    o = np.stack([0.6 * r * np.cos(t[:-1]), 0.86 * r * np.sin(t[:-1]), np.full(16, 0.05)], 1)
    b.flat([(0, 0, 0.17), *o], [(0, 1 + k, 1 + (k + 1) % 16) for k in range(16)], **tone(CREAM, 0.96))
    b.box((0, r * 1.12, 0.09), (r * 0.7, r * 0.3, 0.16), **CREAM)
    b.box((0, -r * 1.16, 0.07), (r * 0.36, r * 0.36, 0.12), **CREAM)


def wing(p, f, s0, s1, windows, shops):
    """Street wing: glazed terracotta below, brick with ornate window heads above, a terracotta frieze on top."""
    g = f.sub(s0, s1)
    L = g.L
    frame = (44, 46, 48)
    opened(g, [(a, b, -2, 3.7) for a, b, _ in shops], -2.0, 4.35, 0.0, **GLAZED)
    for a, b, bays in shops:
        shopfront(g, a, b, 3.7, bays, frame=frame, stall=GLAZED, transom=0.85, lights=max(4, int((b - a) / 0.95)), depth=0.35, reveal=GLAZED, use=OFFICE)
    piers = [0.0, *[(shops[k][1] + shops[k + 1][0]) / 2 for k in range(len(shops) - 1)], L]
    g.blocks([(max(0, s - 0.32), min(L, s + 0.32), -1.5, 3.95) for s in piers], 0.1, faces="flr", **GLAZED)
    g.blocks([(max(0, s - 0.36), min(L, s + 0.36), -1.5, 0.75) for s in piers], 0.14, faces="flrt", **GLAZED)
    g.run([(0, 0), (0.08, 0.04), (0.08, 0.2), (0.2, 0.3), (0.2, 0.4), (0, 0.42)], 3.95, **GLAZED)
    holes = [(s - 0.62, s + 0.62, 5.75, 7.85) for s in windows]
    opened(g, holes, 4.35, 9.0, 0.2, **TAN)
    hung(g, holes, -0.2, (206, 198, 178), use=OFFICE, blinds=0.35)
    g.blocks([(0, L, 5.1, 5.24)], 0.06, faces="flrtb", **tone(TAN, 0.86))
    for a, b, c, d in holes:
        g.blocks([(a - 0.2, a, c, d), (b, b + 0.2, c, d)], 0.08, faces="flr", **CREAM)
        g.blocks([(a - 0.24, b + 0.24, d, d + 0.55)], 0.1, faces="flr", **CREAM)
        g.run([(0, 0), (0.12, 0.02), (0.2, 0.1), (0.2, 0.17), (0, 0.18)], d + 0.55, a - 0.3, b + 0.3, out=0.1, **CREAM)
        g.blocks([(a - 0.3, b + 0.3, c - 0.16, c)], 0.16, faces="flrtb", **CREAM)
        # Garland in the lintel.
        m, w = (a + b) / 2, b - a
        t = np.linspace(-1, 1, 11)
        g.d.tube(g.at(m + t * w * 0.44, d + 0.36 - 0.2 * np.abs(np.sin(t * np.pi)), 0.12), 0.045, sides=5, **tone(CREAM, 0.92))
        g.blocks([(m - 0.16, m + 0.16, d + 0.12, d + 0.46)], 0.16, 0.1, faces="flrtb", fine=True, **CREAM)
    g.blocks([(0, L, 9.0, 9.75)], 0.07, faces="flrb", **CREAM)
    g.studs(g.row(0.62), 0.24, 9.18, 9.52, 0.1, 0.07, **tone(CREAM, 0.94))
    g.run([(0, 0), (0.1, 0.02), (0.18, 0.12), (0.18, 0.24), (0, 0.26)], 9.72, out=0.07, **CREAM)
    r = Face(p.b, p.d, g.plan(L, -0.35), g.plan(0, -0.35))
    r.wall(0, L, 9.0, 9.98, **tone(TAN, 0.9))
    quads(p.b, [[g.at(0, 9.98, 0.07), g.at(L, 9.98, 0.07), g.at(L, 9.98, -0.35), g.at(0, 9.98, -0.35)]], **CREAM)
    return g


def bill(m, s0, s1, h0, h1, lines):
    """A board of diodes: the folds of a blue curtain, and lines of words [(text, s, h, cap, wide)...]. Bright enough to be read at noon."""
    n = max(6, int(round((s1 - s0) / 0.24)))
    s = np.linspace(s0, s1, n + 1)
    fold = 0.5 + 0.5 * np.sin(np.arange(n) * 1.9) * np.cos(np.arange(n) * 0.37)
    c = np.array([(24, 44, 150)]) + fold[:, None] * np.array([(92, 0, 40)])  # from blue to violet: at night only the hue still tells the folds apart
    foot = c * (1.0, 0.45, 0.85)
    mid = h0 + (h1 - h0) * 0.4
    P = lambda a, b: np.stack([m.at(s[:-1], np.full(n, a), 0.04), m.at(s[1:], np.full(n, a), 0.04), m.at(s[1:], np.full(n, b), 0.04), m.at(s[:-1], np.full(n, b), 0.04)], 1)
    for a, b, lo, hi in ((h0, mid, foot, c), (mid, h1, c, c * (0.86, 0.8, 0.94))):
        quads(m.b, P(a, b), color=np.stack([lo, lo, hi, hi], 1).reshape(-1, 3), mat=LIGHTBOX, light=0.5, prog=WITH_POWER)
    for words, x, h, cap, wide in lines:
        m.text(words, x, h, cap, 0.045, "barlow-condensed", weight=600, wide=wide, color=(250, 244, 226), light=5.0, prog=WITH_POWER, depth=0.0, curve=2)


def marquee(p, f, s0, s1):
    """Red box with a rim of bulbs and pictures in diodes on three sides, a fan of feathers on top, a coffered soffit."""
    out, lo, hi = 4.35, 3.95, 6.55
    a, c = f.plan(s0, 0), f.plan(s1, 0)
    e, g = f.plan(s0, out), f.plan(s1, out)
    faces = [p.face(e, g), p.face(g, c), p.face(a, e)]
    for k, m in enumerate(faces):
        L = m.L
        m.blocks([(0, L, lo + 0.16, hi)], 0.0, -0.4, faces="fbt", **RED)
        m.run([(0, 0), (0.1, 0.02), (0.16, 0.12), (0.06, 0.2), (0, 0.2)], lo + 0.02, caps=False, **paint(214, 206, 190))
        m.run([(0, 0), (0.08, 0.03), (0.08, 0.12), (0, 0.15)], hi - 0.1, caps=False, **RED)
        r0, r1 = (0.55, L - 0.55) if k == 0 else (0.45, L - 0.45)
        m.blocks([(r0, r1, lo + 0.62, hi - 0.42)], 0.03, faces="f", **BLACK)
        x0, x1, y0, y1 = r0 + 0.1, r1 - 0.1, lo + 0.72, hi - 0.52
        bill(m, x0, x1, y0, y1, [("LIVE ON STAGE", x0 + (x1 - x0) * 0.33, y0 + 0.31, 0.74, 6.0), ("ORPHEUM THEATRE", x0 + (x1 - x0) * 0.79, y0 + 0.78, 0.3, 3.6), ("203 SOUTH MAIN", x0 + (x1 - x0) * 0.79, y0 + 0.28, 0.3, 3.6)] if k == 0
             else [("LIVE ON", (x0 + x1) / 2, y0 + 0.76, 0.36, 2.6), ("STAGE", (x0 + x1) / 2, y0 + 0.24, 0.36, 2.6)])
        frame_of_brick(m, r0 - 0.2, r1 + 0.2, lo + 0.42, hi - 0.22, 0.17, 0.05, fine=False, **GOLD)
        S, H = np.arange(r0 - 0.1, r1 + 0.12, 0.21), np.arange(lo + 0.6, hi - 0.35, 0.21)
        pts = [(s, h) for h in (lo + 0.5, hi - 0.3) for s in S] + [(s, h) for s in (r0 - 0.115, r1 + 0.115) for h in H]
        bulbs(m, pts, 0.042, BULB, 3.0, out=0.06)
        rear_ = Face(p.b, p.d, m.plan(L, -0.4), m.plan(0, -0.4))
        rear_.wall(0, L, 5.1, hi, **paint(90, 40, 40))
    m = faces[0]
    ring = [a, e, g, c]
    lid(p.b, ring, 5.12, color=(120, 116, 110))
    # Soffit: cream coffers with a bulb in each.
    quads(p.b, [[up(a, lo + 0.04), up(c, lo + 0.04), up(g, lo + 0.04), up(e, lo + 0.04)]], color=(224, 216, 198), mat=PAINT, ao=0.75, light=0.005, prog=WITH_POWER)
    for s in np.arange(s0 + 0.5, s1, 1.02):
        p.d.beam(up(f.plan(s, 0.05), lo), up(f.plan(s, out - 0.05), lo), 0.08, 0.1, color=(206, 196, 176), mat=PAINT)
    for o in np.arange(0.35, out, 0.96):
        p.d.beam(up(f.plan(s0 + 0.05, o), lo), up(f.plan(s1 - 0.05, o), lo), 0.08, 0.1, color=(206, 196, 176), mat=PAINT)
    pips(p.d, [up(f.plan(s, o), lo) for s in np.arange(s0 + 1.01, s1 - 0.4, 1.02) for o in np.arange(0.83, out - 0.2, 0.96)], color=BULB)
    # The crest: feathers of gold on red, the name on a shield in the middle.
    L, c, y = m.L, m.L / 2, hi
    x = np.linspace(-1, 1, 41)
    top = y + 0.28 + 1.05 * np.exp(-(np.abs(x) / 0.62) ** 2.6) + 0.42 * np.exp(-(x / 0.2) ** 2) + 0.16 * np.exp(-((np.abs(x) - 0.86) / 0.09) ** 2)
    outline = poly([(c - 5.0, y), (c + 5.0, y), *zip(c + 5.0 * x[::-1], top[::-1])])
    m.sheet(outline, 0.02, -0.12, light=0.0004, prog=WITH_POWER, **RED)
    Face(p.b, p.d, m.plan(L, -0.12), m.plan(0, -0.12)).sheet(poly([(L - s, h) for s, h in outline.exterior.coords[:-1]]), 0.0, **paint(110, 34, 36))
    inner = outline.buffer(-0.1)
    feathers = [fan(c, y - 0.35, 0.9, 1.85, 0.30 * np.pi, 0.70 * np.pi, 9)] + [fan(c + i * 1.55, y - 1.2, 1.2, 2.45, *(((0.12, 0.5) if i > 0 else (0.5, 0.88)) * np.array(np.pi)), 9) for i in (-1, 1)] + [fan(c + i * 3.9, y - 0.5, 0.4, 0.98, 0.12 * np.pi, 0.88 * np.pi, 7) for i in (-1, 1)]
    shield = shapely.affinity.scale(shapely.Point(c, y + 0.52).buffer(1.0, quad_segs=8), 1.55, 0.46)
    gold = shapely.union_all(feathers).intersection(inner).difference(shield.buffer(0.09))
    m.sheet(gold, 0.05, light=0.0012, prog=WITH_POWER, **GOLD)
    m.sheet(shield, 0.1, 0.0, **paint(150, 24, 32))
    m.sheet(shield.difference(shield.buffer(-0.06)), 0.13, fine=True, **GOLD)
    m.text("Orpheum", c, y + 0.36, 0.44, 0.115, "yellowtail", fine=True, curve=3, color=(240, 194, 74), mat=PAINT, depth=0.05, light=0.01, prog=WITH_POWER)
    neon(m, "Orpheum", c, y + 0.36, 0.44, (255, 206, 96), 3.0, "yellowtail", out=0.18, tube=0.02)
    e_ = outline.buffer(-0.07).exterior
    bulbs(m, [e_.interpolate(d).coords[0] for d in np.arange(0.1, e_.length, 0.24) if e_.interpolate(d).y > y + 0.12], 0.036, BULB, 3.0, out=0.03)
    for k in (1, 2):  # small peaks over both ends
        n = faces[k]
        t = poly([(0.5, hi), (n.L - 0.5, hi), (n.L - 0.8, hi + 0.35), (n.L / 2 + 0.5, hi + 0.75), (n.L / 2, hi + 1.15), (n.L / 2 - 0.5, hi + 0.75), (0.8, hi + 0.35)])
        n.sheet(t, 0.02, -0.12, **RED)
        n.sheet(fan(n.L / 2, hi - 0.5, 0.75, 1.5, 0.2 * np.pi, 0.8 * np.pi, 9).intersection(t.buffer(-0.08)), 0.04, **GOLD)
    # Struts back to the wall.
    for s in (s0 + 2.2, s1 - 2.2):
        p.d.beam(up(f.plan(s, out - 0.8), hi), up(f.plan(s, 0.05), hi + 1.7), 0.07, 0.07, **IRON)


def corner_sign(p, at, turn):
    """ORPHEUM letter over letter, read from both ends of Main Street, on a pole and two struts."""
    t = np.radians(turn)
    d = np.array([np.cos(t), np.sin(t)])
    n = np.array([-d[1], d[0]])
    at = np.asarray(at, float)
    y0, y1, w, thick = 7.5, 21.2, 2.5, 0.75
    red = paint(150, 30, 28)
    outline = shapely.union_all([box(-w / 2, y0 + 0.75, w / 2, y1 - 1.7), box(-0.8, y0, 0.8, y1 - 0.8), box(-1.5, y0 + 1.0, 1.5, y0 + 1.7), box(-1.5, y1 - 2.4, 1.5, y1 - 1.9),
        *[shapely.Point(i * 1.1, y1 - 1.95).buffer(0.42, quad_segs=4) for i in (-1, 1)], shapely.Point(0, y1 - 1.15).buffer(0.8, quad_segs=5), poly([(-0.55, y1 - 0.6), (0.55, y1 - 0.6), (0, y1)]), *[shapely.Point(i * 0.85, y0 + 0.55).buffer(0.4, quad_segs=4) for i in (-1, 1)]]).buffer(0)
    inner = outline.buffer(-0.3)
    e = outline.buffer(-0.15).exterior
    ring = [e.interpolate(q).coords[0] for q in np.arange(0.0, e.length, 0.23)]
    words = "ORPHEUM"
    step = (y1 - 2.3 - (y0 + 1.15)) / len(words)
    for i in (-1, 1):  # both sides of the box
        a, c = at - i * d * w / 2 + i * -n * thick / 2, at + i * d * w / 2 + i * -n * thick / 2
        f = Face(p.b, p.d, a, c)
        f.sheet(shapely.affinity.translate(outline, w / 2, 0), 0.0, -thick / 2, side=BLACK | dict(light=0.0), light=0.0008, prog=WITH_POWER, **paint(226, 67, 30))
        f.sheet(shapely.affinity.translate(inner, w / 2, 0), 0.015, light=0.0004, prog=WITH_POWER, **red)
        bulbs(f, [(x + w / 2, y) for x, y in ring], 0.05, BULB, 3.0, out=0.0)
        for k, ch in enumerate(words):
            h = y1 - 2.3 - step * (k + 1) + 0.24
            f.text(ch, w / 2, h, step - 0.42, 0.02, "alfa-slab-one", color=(232, 222, 200), mat=PAINT, depth=0.07, side=(150, 60, 40), light=0.12, prog=WITH_POWER, curve=2)
            f.text(ch, w / 2, h, step - 0.42, 0.13, "alfa-slab-one", fine=True, line=0.035, color=ORANGE, mat=LAMP, light=4.0, prog=WITH_POWER, depth=0.02, curve=4)
        tubes(f, [(x + w / 2, y) for x, y in outline.buffer(-0.3).exterior.coords], ORANGE, 4.0, 0.03, 0.06, sides=4)
    foot = p.low(*at)
    p.b.tube([up(at, foot - 0.5), up(at, y0 + 1)], 0.19, sides=8, caps=False, **IRON)
    p.b.lathe([(0.42, 0), (0.42, 0.25), (0.24, 0.6)], center=up(at, foot), sides=8, **IRON)
    return at, d


def wash(x):
    """Light on the front from fittings that stand on the marquee and shine up; nothing below them."""
    h = x[:, 1] - 5.2
    return np.where(h < 0, 0.0, 0.0017 * np.exp(-np.maximum(h, 0) / 5.5))


@landmark("orpheum", "beale")
def orpheum(p):
    A, B = np.array([39.2, -16.3]), np.array([47.6, 20.3])
    f = p.face(A, B)
    L = f.L
    c0, c1 = 13.0, 26.3
    dark_roof, pale_roof = matte(113, 119, 120), matte(150, 150, 146)

    # Street wings, their roofs, and the south wing's blank side to the small square.
    wing(p, f, 0.0, c0, (1.9, 4.9, 8.0, 11.1), [(0.8, 5.9, [("g", 1.6), ("g", 1.6), ("d", 1.0)]), (6.9, 12.2, [("g", 1.6), ("g", 1.6), ("w", 0.9)])])
    wing(p, f, c1, L, (1.6, 4.25, 6.95, 9.6), [(0.7, 5.3, [("g", 1.6), ("g", 1.6), ("d", 1.0)]), (6.1, 10.7, [("g", 1.6), ("g", 1.6), ("d", 1.0)])])
    south = [(18.2, -14.5), (20.3, -14.5), (20.3, -16.4), tuple(A), f.plan(c0, 0), (23.0, -3.6), (21.7, -3.6)]
    north = [(24.6, 9.4), f.plan(c1, 0), tuple(B), (24.6, 20.35)]
    lid(p.b, south, 9.05, **dark_roof)
    lid(p.b, north, 9.1, **dark_roof)
    s = p.face((20.3, -16.4), A)
    s.wall(0, s.L, -2, 9.75, **TAN)
    s.blocks([(0, s.L, 9.75, 9.98)], 0.07, -0.35, faces="flrtb", **CREAM)
    s.blocks([(0, s.L, 4.0, 4.3)], 0.06, faces="flrt", **GLAZED)
    s.blocks([(k * s.L / 3 - 0.35, k * s.L / 3 + 0.35, -1.5, 9.7) for k in (1, 2)], 0.12, faces="flrt", **TAN)
    b_ = p.face((20.3, -14.5), (20.3, -16.4))
    b_.wall(0, b_.L, -2, 9.75, **TAN)
    p.face((18.2, -14.5), (20.3, -14.5)).wall(0, 2.1, -2, 9.75, **TAN)
    n = p.face(B, (22.3, 20.35))  # towards Beale: one shop window round the corner, then blind bays
    N = n.L
    opened(n, [(0.9, 4.6, -2, 3.7), (12.2, 13.6, -2, 2.6)], -2, 4.35, 0.3, **GLAZED)
    shopfront(n, 0.9, 4.6, 3.7, [("g", 1.6), ("g", 1.6)], frame=(44, 46, 48), stall=GLAZED, transom=0.85, lights=4, reveal=GLAZED, use=OFFICE)
    door(n, 12.2, 13.6, n.low(12.9) + 0.03, 2.6, -0.3, (60, 62, 60), leaves=2, solid=paint(92, 84, 72))
    holes = [(q - 0.62, q + 0.62, 5.75, 7.85) for q in (2.1, 5.2, 8.3, 11.4, 14.5)]
    opened(n, holes, 4.35, 9.0, 0.2, s1=N, **TAN)
    hung(n, holes, -0.2, (206, 198, 178), use=OFFICE)
    lintels(n, holes, CREAM, t=0.5)
    sills(n, holes, CREAM)
    n.blocks([(0, N, 9.0, 9.98)], 0.07, -0.35, faces="flrbt", **CREAM)
    n.run([(0, 0), (0.08, 0.04), (0.08, 0.2), (0.2, 0.3), (0.2, 0.4), (0, 0.42)], 3.95, **GLAZED)

    # The middle: three arches under a frieze and a parapet of balusters.
    g = f.sub(c0, c1, 0.35)
    W = g.L
    tan, cream_ = lit(TAN, wash), lit(CREAM, wash)
    for a, c in ((g.plan(0, -0.35), g.plan(0)), (g.plan(W), g.plan(W, -0.35))):
        p.face(a, c).wall(0, 0.35, -1.5, 9.98, **TAN)
    C = [W / 2 + k * 3.72 for k in (-1, 0, 1)]
    r = 1.12
    holes = [arch_shape(c, 2 * r, 6.3, 9.05, r, 10) for c in C]
    g.cut(holes, 4.35, 11.45, 0.35, **tan)
    for c, q in zip(C, holes):
        glass(g, c - r, c + r, 6.3, 9.0, -0.3, 4, 5, (58, 58, 56), use=OFFICE, bar=0.05, blinds=0.05)
        g.sheet(arch_shape(c, 2 * r, 9.0, 9.05, r, 10), -0.12, **cream_)
        g.hood(q, 0.34, 0.09, back=0.0, **cream_)
        g.hood(q.buffer(0.24), 0.14, 0.16, above=9.05, back=0.05, fine=True, **CREAM)
        g.blocks([(c - r, c + r, 8.92, 9.08)], -0.02, -0.3, faces="ftb", **CREAM)
    Stamp(shell, 2 * r, r).press(p.d, g, C, 9.1, -0.12)
    Stamp(cartouche, 0.46).press(p.b, g, [W / 2 + k * 3.72 for k in (-1.5, -0.5, 0.5, 1.5)], 10.35, 0.0)
    g.blocks([(0, W, 11.45, 11.62)], 0.06, faces="flrb", **cream_)
    g.blocks([(0, W, 11.62, 12.2)], 0.03, faces="flr", **cream_)
    g.studs(g.row(0.78), 0.3, 11.72, 12.08, 0.07, 0.03, **tone(CREAM, 0.94))
    crest(g, 12.2, "dentil", 0.09, tall=0.16, step=0.24, wide=0.13, look=CREAM)
    g.run([(0, 0), (0.16, 0.03), (0.3, 0.14), (0.42, 0.18), (0.42, 0.32), (0, 0.34)], 12.36, **cream_)
    solid = [(0, 1.7), (W / 2 - 3.72 / 2 - 0.55 - 0, W / 2 - 3.72 / 2 + 0.55), (W / 2 + 3.72 / 2 - 0.55, W / 2 + 3.72 / 2 + 0.55), (W - 1.7, W)]
    g.blocks([(a, b, 12.7, 13.75) for a, b in solid], -0.02, -0.35, faces="flr", **cream_)
    g.blocks([(0, W, 12.7, 12.86)], 0.0, -0.36, faces="ft", **cream_)
    g.blocks([(-0.04, W + 0.04, 13.58, 13.8)], 0.06, -0.42, faces="flrtb", **cream_)
    Face(p.b, p.d, g.plan(W, -0.35), g.plan(0, -0.35)).blocks([(W - b, W - a, 12.6, 13.6) for a, b in solid], 0, faces="f", **TAN)
    Face(p.b, p.d, g.plan(W, -0.35), g.plan(0, -0.35)).wall(0, W, 10.7, 12.86, **tone(TAN, 0.9))
    post_ = Stamp(lambda b: b.lathe([(0.075, 0), (0.05, 0.08), (0.095, 0.28), (0.05, 0.55), (0.075, 0.72)], sides=7, **CREAM))
    for (_, a), (b, _) in zip(solid, solid[1:]):
        k = max(2, int((b - a) / 0.27))
        m = (a + b) / 2  # a solid pier in the middle of each opening
        post_.press(p.d, g, [s for s in a + (np.arange(k) + 0.5) * (b - a) / k if abs(s - m) > 0.22], 12.86, -0.18)
        g.blocks([(m - 0.2, m + 0.2, 12.86, 13.58)], -0.05, -0.3, faces="flr", **CREAM)
    # Its side walls and roof, up to the higher lobby behind.
    back = 31.2
    for a, c in ((g.plan(W, 0), None), (None, g.plan(0, 0))):
        q = a if a is not None else c
        v = q[1]
        w = p.face(q, (back, v + 0.0)) if a is not None else p.face((back, v), q)
        w.wall(0, w.L, 9.0, 13.6, **TAN)
        w.blocks([(0, w.L, 13.58, 13.8)], 0.05, -0.35, faces="flrtb", **CREAM)
        Face(p.b, p.d, w.plan(w.L, -0.35), w.plan(0, -0.35)).wall(0, w.L, 10.7, 13.6, **tone(TAN, 0.9))
    lid(p.b, [(back, g.plan(0)[1]), g.plan(0), g.plan(W), (back, g.plan(W)[1])], 10.8, **dark_roof)

    # Entrance under the marquee: four pairs of doors, the booth between them, posters at the sides.
    opened(g, [(1.35, W - 1.35, -2, 4.0)], -2, 4.35, 0.0, **GLAZED)
    y = g.low(W / 2)
    g.hollow(1.35, W - 1.35, -1.5, 4.0, 1.6, sides="lrt", **GLAZED)
    in_ = g.sub(0, W, -1.6)
    cream = (222, 212, 186)
    bw = 1.15
    m = W / 2
    spans = [(1.35, 1.35 + (m - bw - 1.35) / 2), (1.35 + (m - bw - 1.35) / 2, m - bw), (m + bw, m + bw + (m - bw - 1.35) / 2), (m + bw + (m - bw - 1.35) / 2, W - 1.35)]
    for a, b in spans:
        in_.wall(a, b, -1.5, y + 0.02, **CREAM)
        for a1, b1 in ((a + 0.08, (a + b) / 2 - 0.02), ((a + b) / 2 + 0.02, b - 0.08)):
            in_.wall(a1, b1, y + 0.02, y + 0.42, 0.02, **paint(*cream))
            glass(in_, a1, b1, y + 0.42, y + 2.2, 0.02, 3, 5, cream, use=SHOP, shop=True, bar=0.07, blinds=0.0)
        in_.blocks([((a + b) / 2 + q, (a + b) / 2 + q + 0.05, y + 0.9, y + 1.35) for q in (-0.14, 0.09)], 0.08, 0.03, faces="flrtb", fine=True, **metal(196, 160, 90))
        glass(in_, a, b, y + 2.2, 3.35, 0.0, 2, 1, (60, 58, 54), use=SHOP, shop=True, blinds=0.0)
    booth = g.sub(0, W, -0.75)
    marble = {**stone(66, 68, 72)}
    booth.blocks([(m - bw, m + bw, -1.5, y + 1.05)], 0, -0.85, faces="flrt", **marble)
    glass(booth, m - bw, m + bw, y + 1.05, y + 2.35, 0.0, 3, 1, (62, 58, 52), use=SHOP, shop=True)
    booth.blocks([(m - bw - 0.08, m + bw + 0.08, y + 2.35, y + 2.6)], 0.08, -0.85, faces="flrtb", **paint(150, 120, 60))
    quads(p.b, [[g.at(1.35, y + 0.02, 0.0), g.at(W - 1.35, y + 0.02, 0.0), g.at(W - 1.35, y + 0.02, -1.6), g.at(1.35, y + 0.02, -1.6)]], color=(120, 92, 80), mat=STONE, ao=0.6)
    quads(p.b, [[g.at(1.35, 3.98, -1.6), g.at(W - 1.35, 3.98, -1.6), g.at(W - 1.35, 3.98, 0.0), g.at(1.35, 3.98, 0.0)]], color=(216, 206, 184), ao=0.6, light=0.005, prog=WITH_POWER)
    board = g.sub(0, W, 0.05)  # amber letter board under the soffit
    board.blocks([(1.2, W - 1.2, 3.05, 3.95)], 0.12, 0.0, faces="flrtb", **RED)
    board.wall(1.32, W - 1.32, 3.17, 3.83, 0.13, color=(236, 186, 96), mat=PAINT, light=0.02, prog=WITH_POWER)
    for h in (3.24, 3.73):
        board.blocks([(1.32, W - 1.32, h, h + 0.03)], 0.145, 0.13, faces="ftb", fine=True, **BLACK)
    board.text("ENTERTAINING SINCE 1928", W / 2, 3.35, 0.3, 0.135, "archivo-black", fine=True, color=(24, 22, 20), mat=PAINT, depth=0.01, wide=6.4)
    for s in (0.68, W - 0.68):  # poster cases
        q = g.sub(0, W, 0.02)
        q.blocks([(s - 0.5, s + 0.5, y + 0.6, y + 2.7)], 0.1, faces="flrtb", **BLACK)
        q.sheet(shapely.affinity.scale(shapely.Point(s, y + 2.7).buffer(0.42, quad_segs=5).intersection(box(s - 1, y + 2.7, s + 1, y + 4)), 1, 0.8, origin=(s, y + 2.7)), 0.1, 0.0, fine=True, **BLACK)
        q.wall(s - 0.4, s + 0.4, y + 0.7, y + 2.6, 0.11, fine=True, color=(54, 50, 60), mat=PAINT, light=0.0008, prog=WITH_POWER)
        q.text("ORPHEUM", s, y + 1.85, 0.13, 0.115, "limelight", fine=True, color=(226, 206, 150), mat=PAINT, depth=0.004, wide=0.66)
        q.text("MEMPHIS", s, y + 1.62, 0.09, 0.115, "limelight", fine=True, color=(226, 206, 150), mat=PAINT, depth=0.004, wide=0.6)
    marquee(p, f, c0 + 0.1, c1 - 0.1)

    # Lobby block behind, with blank panels, and the chimney.
    lob = rect(24.0, -4.0, 31.2, 5.6)
    lid(p.b, lob, 21.3, **pale_roof)
    lob2 = rect(24.0, 5.6, 31.2, 14.7)
    lid(p.b, lob2, 17.7, **pale_roof)
    e = p.face((31.2, -4.0), (31.2, 14.7))
    e.wall(0, e.L, 9.0, 21.7, **TAN)
    e.blocks([(0, e.L, 21.7, 21.95)], 0.08, -0.35, faces="flrtb", **CREAM)
    e.blocks([(0, e.L, 20.4, 20.6)], 0.05, faces="flrtb", **CREAM)
    for a, b in ((14.4, 17.9),):
        frame_of_brick(e, a, b, 13.9, 20.0, 0.22, 0.05, fine=False, **CREAM)
        for k in range(4):  # lozenges of raised brick
            for j in range(2):
                diamonds(e, [a + (b - a) * (j + 0.5) / 2], 14.7 + k * 1.5, 0.6, 0.03, tone(TAN, 1.12))
    for a, c in (((24.0, -4.0), (31.2, -4.0)), ((31.2, 14.7), (24.0, 14.7))):
        w = p.face(a, c)
        w.wall(0, w.L, 9.0, 21.7, **TAN)
        w.blocks([(0, w.L, 21.7, 21.95)], 0.08, -0.35, faces="flrtb", **CREAM)
    for a, c in (((30.85, 14.35), (30.85, -3.65)), ((24.3, 14.35), (30.85, 14.35)), ((30.85, 5.6), (24.0, 5.6))):
        Face(p.b, p.d, a, c).wall(0, np.hypot(*np.subtract(a, c)), 17.7, 21.7, **tone(TAN, 0.88))
    ch = rect(23.6, 12.9, 25.8, 15.1)
    walls(p.b, ch, 17.0, 28.0, **TAN)
    house(p.b, grow(ch, 0.08), 28.0, 28.3, CREAM, (60, 60, 60))
    cone(p.b, (24.7, 14.0), [(0.62, 28.3), (0.62, 28.7), (0.95, 28.8), (0.95, 29.05), (0.3, 29.2), (0, 29.2)], 14, color=(26, 26, 27), mat=PAINT)

    # Auditorium under its low hipped roof, the stage house, and the part on Front Street.
    aud = rect(-13.6, -14.5, 23.8, 20.35)
    cut = ((18.2, -14.5), (21.7, -3.4))
    for a, c, bays in ((aud[0], cut[0], 5), (aud[2], aud[3], 6)):
        w = p.face(a, c)
        w.wall(0, w.L, -2, 23.0, **TAN)
        w.blocks([(0, w.L, 23.0, 23.35)], 0.1, -0.5, faces="flrtb", **CREAM)
        w.blocks([(0, w.L, 20.6, 20.85)], 0.06, faces="flrtb", **CREAM)
        w.blocks([(s - 0.45, s + 0.45, -1.5, 20.6) for s in np.linspace(0.45, w.L - 0.45, bays + 1)], 0.16, faces="flrt", **TAN)
        w.blocks([(0, w.L, 4.0, 4.3)], 0.19, faces="flrt", **CREAM)
        for k in range(bays):  # blind panels
            s = 0.45 + (w.L - 0.9) * (k + 0.5) / bays
            frame_of_brick(w, s - 2.1, s + 2.1, 6.0, 19.4, 0.2, 0.05, fine=False, **tone(TAN, 0.9))
        for s in (w.L * 0.24, w.L * 0.76):
            y = w.low(s)
            door(w, s - 0.95, s + 0.95, y + 0.04, y + 2.3, 0.03, solid=paint(96, 90, 82), leaves=2)
            canopy(w, s - 1.4, s + 1.4, y + 2.6, 1.0, 0.16, look=paint(70, 70, 70), lamps=1)
    for a, c in (cut, (cut[1], (23.8, -3.4)), ((23.8, -3.4), aud[2]), (aud[3], aud[0])):
        w = p.face(a, c)
        w.wall(0, w.L, 9.0, 23.0, **TAN)
        w.blocks([(0, w.L, 23.0, 23.35)], 0.1, -0.5, faces="flrtb", **CREAM)
    grey = matte(122, 126, 126)
    y0, y1 = 23.2, 27.1
    r0, r1 = (-6.5, 2.95), (12.0, 2.95)
    q = grow(aud, -0.5)
    P = lambda a, y: up(a, y)
    # The two slopes that meet over the cut corner end at the oblique wall, which rises to them.
    a_, m_, c_, e_ = (17.8, -14.0), (19.6, -8.45), (21.4, -2.9), (q[2][0], -2.9)
    p.b.flat([P(q[0], y0), P(a_, y0), P(m_, 24.48), P(r1, y1), P(r0, y1)], [(0, 1, 2, 3, 4)], **grey)
    p.b.flat([P(m_, 24.48), P(c_, 23.86), P(e_, y0), P(q[2], y0), P(r1, y1)], [(0, 1, 2, 3, 4)], **grey)
    p.b.flat([P(a_, 22.9), P(c_, 22.9), P(c_, 23.96), P(m_, 24.58), P(a_, 23.3)], [(0, 1, 2, 3, 4)], **CREAM)
    p.b.flat([P(c_, 22.9), P(e_, 22.9), P(e_, 23.3), P(c_, 23.96)], [(0, 1, 2, 3)], **CREAM)
    p.b.flat([P(q[2], y0), P(q[3], y0), P(r0, y1), P(r1, y1)], [(0, 1, 2, 3)], **grey)
    p.b.flat([P(q[3], y0), P(q[0], y0), P(r0, y1)], [(0, 1, 2)], **grey)
    cone(p.b, (4.0, 4.0), [(0.7, 26.6), (0.7, 27.5), (1.0, 27.6), (0.0, 28.0)], 12, **paint(120, 96, 80))
    fly = rect(-30.0, -14.6, -13.6, 20.4)
    roof(p.b, fly, 22.2, 22.75, wall=TAN, color=(150, 150, 146), coping=CREAM)
    for k, (a, c) in enumerate(zip(fly, np.roll(fly, -1, 0))):
        w = p.face(a, c)
        w.wall(0, w.L, -2 if k != 1 else 22, 22.75, **TAN)
        if k in (0, 2, 3):
            w.blocks([(0, w.L, 20.6, 20.85)], 0.06, faces="flrtb", **CREAM)
            w.blocks([(s - 0.45, s + 0.45, -1.5, 20.6) for s in np.linspace(0.45, w.L - 0.45, 4 if k != 3 else 7)], 0.16, faces="flrt", **TAN)
    ladder(p.face((-30.0, -14.6), (-13.6, -14.6)), 3.0, 3.6, 5.0, 21.0, 5.2, IRON)
    house(p.b, rect(-23.1, -2.1, -13.7, 7.7), 22.2, 28.3, TAN, (206, 202, 192))
    west = rect(-47.4, -20.3, -30.0, 20.4)
    roof(p.b, west, 9.5, 10.2, wall=TAN, color=(176, 176, 170), coping=CREAM)
    for k, (a, c) in enumerate(zip(west, np.roll(west, -1, 0))):
        w = p.face(a, c)
        if k == 1:
            w.wall(0, 5.8, -2, 10.2, **TAN)
            continue
        n = 5 if k == 3 else 3
        S = [w.L * (j + 0.5) / n for j in range(n)]
        ys = [w.low(s) for s in S]
        holes = [(s - 1.0, s + 1.0, 5.6, 7.6) for s in S] + [(s - 1.2, s + 1.2, y - 0.5, y + 2.9) for s, y in list(zip(S, ys))[1::2]]
        opened(w, holes, -3.0, 10.2, 0.2, **TAN)
        hung(w, holes[: len(S)], -0.2, (186, 178, 160), 2, use=OFFICE)
        sills(w, holes[: len(S)], CREAM)
        for a_, b_, c_, d_ in holes[len(S):]:
            w.wall(a_, b_, c_ + 0.4, d_, -0.2, color=(112, 104, 92), mat=CORRUGATED)
        w.blocks([(0, w.L, 4.5, 4.75)], 0.08, faces="flrtb", **CREAM)
    house(p.b, rect(-29.6, -19.8, -24.5, -14.6), -2, 3.2, TAN, (150, 150, 146))
    for u, v, w_, d_, y, t in ((-38, 6, 4.0, 2.4, 9.5, 11.2), (-37, -8, 3.0, 2.2, 9.5, 11.0), (-20, 13.5, 2.6, 2.0, 22.2, 23.9), (-21, -9, 3.0, 2.2, 22.2, 23.8), (30.0, 16.5, 2.4, 1.8, 9.1, 10.5), (29.0, -10.5, 2.6, 2.0, 9.05, 10.6)):
        unit(p, u, v, w_, d_, y, t)

    corner_sign(p, (49.75, 20.3), 0.0)
    for v, y0, y1 in ((17.4, 10.0, 14.6), (20.0, 10.0, 16.4)):  # struts from the roof
        p.b.beam(up((41.5, v), y0 - 0.2), up((49.0, 20.3), y1), 0.24, 0.24, **IRON)
    p.place([(-47.5, -20.3), (-30, -20.3), (-30, -14.6), (20.3, -14.6), (20.3, -16.4), A, f.plan(c0, 4.4), f.plan(c1, 4.4), B, (-47.5, 20.4)], 29.2)
    p.place(rect(48.3, 19.6, 51.2, 21.0), 21.2, "orpheum_sign", base=7.5)


def sweep_of(a, c, sag, n):
    """Points of a shallow arc from a to c whose middle lies `sag` metres to the left of the line."""
    a, c = np.asarray(a, float), np.asarray(c, float)
    t = np.linspace(0, 1, n + 1)[:, None]
    d = c - a
    left = np.array([-d[1], d[0]]) / np.hypot(*d)
    return a + d * t + left * sag * 4 * t * (1 - t)


@landmark("halloran", "beale")
def halloran(p):
    """Two hollow curves of sea green glass meet at a corner entrance under a tilted roof."""
    white, precast, grey = paint(222, 222, 218), concrete(206, 196, 176), paint(150, 152, 152)
    top = 11.5
    main, side = sweep_of((0.6, 0.6), (28.2, 6.2), 2.1, 7), sweep_of((37.0, 16.8), (36.2, 39.0), 1.7, 6)
    corner = [(28.2, 6.2), (30.2, 10.6), (33.4, 13.4), (37.0, 16.8)]
    ring = [*main, *corner[1:-1], *side, (29.4, 65.6), (1.0, 66.4)]
    glass_ = dict(bay=1.5, storey=1.72, w=1.46, h=1.68, recess=0.0, bar=0.04, frame=(196, 206, 204), glass=(38, 92, 92), mirror=0.75, blinds=0.0, use=CIVIC, level=0.012)
    bands = (0.35, 3.75, 5.3, 6.0, 8.9)
    for line in (main, side):
        for a, c in zip(line, line[1:]):
            f = p.face(a, c)
            f.win(0, f.L, 0.35, 10.6, 6, max(1, int(round(f.L / 1.5))), glass_, color=(196, 206, 204), mat=PAINT)
            f.wall(0, f.L, -1.5, 0.35, **white)
            f.blocks([(0, f.L, h, h + 0.2) for h in bands], 0.09, faces="ftb", **white)
            f.wall(0, f.L, 10.6, top, **white)
    # Entrance bay: clear glass two floors high behind a small canopy.
    for a, c in zip(corner, corner[1:]):
        f = p.face(a, c)
        clear = glass_ | dict(mirror=0.25, glass=(40, 60, 60), level=0.02)
        f.win(0, f.L, 3.3, 9.6, 3, max(2, int(f.L / 1.6)), clear, color=(206, 208, 206), mat=PAINT)
        f.wall(0, f.L, 9.6, top, **white)
        y = f.low(f.L / 2)
        f.wall(0, f.L, -1.5, y + 0.05, **precast)
        f.win(0, f.L, y + 0.05, 3.3, 1, max(2, int(f.L / 1.6)), clear | dict(shop=True, use=CIVIC), color=(206, 208, 206), mat=PAINT)
    f = p.face(corner[1], corner[2])
    canopy(f, -1.2, f.L + 1.2, 3.35, 2.2, 0.32, look=white, under=(214, 214, 210), lamps=6)
    f.text("HALLORAN CENTRE", f.L / 2, 3.86, 0.4, 2.12, "josefin-sans", weight=600, fine=True, color=(66, 70, 72), mat=METAL, depth=0.06, wide=5.6, light=0.006, prog=WITH_LAMPS)
    f.text("FOR PERFORMING ARTS & EDUCATION", f.L / 2, 3.43, 0.15, 2.22, "josefin-sans", fine=True, color=(66, 70, 72), mat=METAL, depth=0.02, wide=5.6)
    f.text("225", f.L / 2, 2.62, 0.26, 0.05, "josefin-sans", fine=True, color=(220, 220, 216), mat=PAINT, depth=0.02)
    # The other sides are precast panels with narrow windows.
    r = np.array(ring)
    for a, c in ((side[-1], ring[-2]), (ring[-2], ring[-1]), (ring[-1], main[0])):
        f = p.face(a, c)
        k = max(2, int(f.L / 7.5))
        holes = [((j + 0.5) * f.L / k - 0.6, (j + 0.5) * f.L / k + 0.6, 4.2, 9.2) for j in range(k)]
        opened(f, holes, -2.5, top, 0.25, **precast)
        for q in holes:
            glass(f, *q, -0.25, 1, 3, (120, 126, 126), tint=(38, 70, 70), use=CIVIC, blinds=0.0)
        f.blocks([(j * f.L / k - 0.04, j * f.L / k + 0.04, -1.5, top) for j in range(1, k)], 0.02, faces="flr", **tone(precast, 0.8))
        f.blocks([(0, f.L, top - 0.25, top + 0.25)], 0.1, -0.3, faces="flrtb", **white)
    lid(p.b, r, 11.35, **matte(205, 207, 203))
    # Roof edge: a thin blade that lifts towards the corner.
    outer = [(-0.8, -0.9), (13.0, 0.2), (26.2, 0.2), (30.4, 1.6), (41.6, 10.8), (40.9, 16.4), (39.9, 28.0), (38.6, 41.0)]
    inner = [(0.6, 3.0), (13.0, 5.4), (24.5, 7.0), (27.0, 11.0), (33.5, 17.0), (35.0, 18.6), (34.0, 28.0), (34.8, 39.4)]
    lift = [0.0, 0.1, 0.35, 0.9, 0.9, 0.35, 0.1, 0.0]
    for k in range(len(outer) - 1):
        a, c, i, j = outer[k], outer[k + 1], inner[k], inner[k + 1]
        ya, yc = 11.35 + lift[k], 11.35 + lift[k + 1]
        quads(p.b, [[up(a, ya), up(c, yc), up(j, 11.55), up(i, 11.55)]], **tone(grey, 1.1))
        quads(p.b, [[up(a, ya - 0.28), up(i, 11.1), up(j, 11.1), up(c, yc - 0.28)]], **(grey | {"ao": 0.6}))
        quads(p.b, [[up(a, ya - 0.28), up(c, yc - 0.28), up(c, yc), up(a, ya)]], **white)
    # White square pylons: one through the roof edge, two free on the forecourt.
    for (u, v), y in (((35.2, 9.4), 13.6), ((24.0, -1.2), 4.4), ((42.6, 19.6), 4.4)):
        g = p.low(u, v)
        walls(p.b, rect(u - 0.55, v - 0.55, u + 0.55, v + 0.55), g - 1, y, **stone(222, 220, 212))
        lid(p.b, rect(u - 0.55, v - 0.55, u + 0.55, v + 0.55), y, **stone(222, 220, 212))
        if y < 5:
            for a, c in (((u - 0.55, v - 0.55), (u + 0.55, v - 0.55)), ((u + 0.55, v - 0.55), (u + 0.55, v + 0.55))):
                sconce(p.face(a, c), (0.55,), g + 2.4, look=grey)
    for u, v, w, d in ((33.0, 4.0, 2.6, 0.5), (28.5, 1.6, 2.6, 0.5), (41.2, 14.6, 0.5, 2.6)):  # stone benches
        g = p.low(u, v)
        p.b.box(up((u, v), g + 0.2), (w, 0.56, d), skip=("-y",), **stone(196, 190, 178))
    loading = [(7.8, 66.0), (19.2, 65.8), (19.2, 71.5), (7.8, 71.3)]
    walls(p.b, ccw(loading), -2, 4.8, **precast)
    lid(p.b, ccw(loading), 4.8, **matte(190, 190, 186))
    for u, v, w, d, t in ((12, 24, 6, 3.2, 14.1), (13, 37, 5, 3.0, 13.4), (22, 44, 4.6, 3, 13.2), (11, 50, 3, 2.4, 13.0)):
        unit(p, u, v, w, d, 11.35, t)
    p.place(ring, 13.6)
