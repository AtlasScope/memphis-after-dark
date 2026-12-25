"""Harbor Town's common ground: the three brick crossings over the ponds, and the gazebo beside the River Hall.

The crossings are built onto the decks of the street model, read from its published data (plans.json repeats them for a
build without it), and their ends meet its pavements. The real ones, measured in the lidar of 2017 and the aerial picture of June 2025, are kept there as
"measured": they are three to six metres wider and lie two to three metres to one side. Pillars and railing follow a photograph of one of them.
"""
import numpy as np
import shapely

from kit import *  # noqa: F403
from streets import deck, joint

LIMESTONE = {"color": (204, 196, 182), "mat": STONE}
WALK = {"color": (214, 206, 192), "mat": CONCRETE}
KERB = {"color": (190, 184, 172), "mat": CONCRETE}
PAVING = {"color": (160, 106, 92), "mat": BRICK}
PATIO = {"color": (206, 184, 158), "mat": CONCRETE}
IRON = {"color": (38, 42, 42), "mat": PAINT}
# The terrace beside the gazebo, its ways to the car park and its hedges, read from the aerial picture. It stands still on
# the ground there; the gazebo's roof leans two metres to the west in it, so that one was placed by the lidar.
TERRACE = [(409.6, 1817.6), (413.2, 1818.2), (415.7, 1816.1), (417.5, 1812.9), (419.6, 1808.6), (421.8, 1804.3), (423.4, 1800.4), (422.6, 1798.9), (421.1, 1799.1), (417.9, 1796.2), (416.4, 1797.1), (415.0, 1800.0), (413.6, 1803.2), (411.8, 1805.7), (408.2, 1805.6), (407.7, 1807.1), (409.6, 1808.6), (409.3, 1810.4), (408.0, 1813.2), (408.2, 1816.1)]
WAYS = [(419.8, 1799.3), (422.9, 1799.3), (422.9, 1795.0), (425.0, 1793.9), (425.0, 1791.3), (421.8, 1791.5), (421.8, 1788.2), (418.6, 1788.2), (418.6, 1791.6), (414.3, 1793.0), (414.3, 1794.5), (418.6, 1794.6)]
HEDGES = [(0.4, [(407.5, 1811.3), (407.4, 1815.0), (408.4, 1817.4), (410.0, 1818.6), (411.8, 1819.1)]), (0.4, [(413.8, 1819.0), (415.4, 1818.2), (416.5, 1816.8)]), (0.3, [(417.1, 1815.4), (418.6, 1812.4), (420.8, 1808.0), (422.9, 1803.7), (424.2, 1800.8)])]
RISE = 0.15  # of the walk over the carriageway


def lancet(w, h):
    """Pointed arch, w wide and h high, standing on the origin."""
    r = w * 0.9
    a = np.linspace(0, np.arccos(1 - w / 2 / r), 4)
    right = [(w / 2 - r + r * np.cos(k), r * np.sin(k)) for k in a]
    y = h - right[-1][1]
    return shapely.Polygon([(-w / 2, 0), (w / 2, 0), *((x, y + z) for x, z in right), *((-x, y + z) for x, z in right[-2::-1])])


def pillar(b, f, F, u, v, y, size=0.48, tall=1.2):
    """Stone pillar with a stepped foot, a pyramid on top and a louvred lancet on each face along and across the road."""
    k = size / 0.48
    box = lambda w, y0, y1: b.box(F.at(u, v, y + (y0 + y1) / 2), (w * k, y1 - y0, w * k), yaw=F.heading, **LIMESTONE)
    foot = 0.31 * tall
    for w, y0, y1 in ((0.61, -0.4, foot), (0.54, foot, foot + 0.05), (0.48, foot + 0.05, tall - 0.24), (0.55, tall - 0.24, tall - 0.18)):
        box(w, y0, y1)
    r = 0.275 * k
    c = [np.array(F.at(u + i * r, v + j * r, y + tall - 0.18)) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    top = np.array(F.at(u, v, y + tall))
    for i in range(4):
        b.flat([c[i], c[(i + 1) % 4], top], [(0, 1, 2)], **LIMESTONE)
    g = lancet(0.27 * k, min(0.5, tall * 0.4))
    for side in "snew":
        face = Face(F, side, (v if side in "sn" else u) + (1 if side in "ne" else -1) * size / 2)
        at = face.at(u if side in "sn" else v, y + foot + 0.09, 0.012)
        plate(f, g.buffer(0.03, join_style="mitre"), at, face.right, depth=0.012, side=LIMESTONE["color"], color=(222, 216, 204), mat=STONE)
        plate(f, g, face.at(u if side in "sn" else v, y + foot + 0.09, 0.016), face.right, color=(96, 94, 88), mat=PAINT)


def cover(level, over):
    """Height of the paving across one end of a deck, by metres inwards: up over the kerb that the streets draw there, and down again."""
    if not len(over):
        return np.array([0.0]), lambda s: -1e3
    u = np.arange(-0.45, over[:, 0].max() + 0.4, 0.3)
    top = [over[np.abs(over[:, 0] - k) < 0.31, 1].max(initial=-1e3) + 0.03 for k in u]
    u, top = np.array([(k, t) for k, t in zip(u, top) if t > 0]).T
    x, y = np.r_[-1.0, u, u[-1] + 1.5], np.r_[level + 0.01, top, top[-1] - 0.2]
    return x, lambda s: float(np.interp(s, x, y, left=-1e3, right=-1e3))


def crossing(S, c):
    """One crossing on the deck of the street model: brick, walks behind a kerb, a low wall with pillars and railing."""
    a, z, half, height = deck(c["from"], c["to"]) or (np.array(c["from"]), np.array(c["to"]), c["half"], c["height"])
    long_ = float(np.hypot(*(z - a)))
    d = (z - a) / long_
    F = S.frame(*a, float(np.degrees(np.arctan2(d[1], d[0]))))
    s_, h_ = np.array(height).T
    # Decks and pavements are published one after the other and may differ in height for a while. The pavement is right.
    ends = [joint(a, d, half), joint(z, -d, half)]
    lean = [k - e if k is not None and abs(k - e) < 0.8 else 0.0 for (k, _), e in zip(ends, (h_[0], h_[-1]))]
    h = lambda s: float(np.interp(s, s_, h_) + np.interp(s, (0, long_), lean))
    (x0, up0), (x1, up1) = (cover(k, over) for k, over in ends)
    b, f = S.on(min(h(s) for s in s_))
    kerb, inner, outer = half - 1.6, half - 0.22, half + 0.46  # the wall hides the barrier that the streets draw outside the deck
    wall = RISE + 0.24

    def at(s):
        """Heights of the edges in one cross section."""
        base, top = h(s) if -0.01 < s < long_ + 0.01 else -1e3, max(up0(s), up1(long_ - s))
        road, walk = max(base + 0.05, top), max(base + RISE, top)
        return {"road": road, "foot": road - 0.15, "walk": walk, "skirt": walk - 0.4, "wall": base + wall, "slab": base - 1.05}

    cuts = np.unique(np.round(np.concatenate([s_[s_ < long_], [long_], x0, long_ - x1]), 2))
    paved = [(0, "road", kerb, "road", PAVING), (kerb, "walk", inner, "walk", WALK)]
    whole = [*paved, (kerb, "foot", kerb, "walk", KERB), (inner, "walk", inner, "wall", KERB), (inner, "wall", outer, "wall", KERB), (outer, "wall", outer, "slab", KERB), (outer, "slab", outer - 2.2, "slab", dict(KERB, color=(92, 90, 84)))]
    for s0, s1 in zip(cuts, cuts[1:]):
        if s1 - s0 < 0.02:
            continue
        on = s0 > -0.01 and s1 < long_ + 0.01
        y0, y1 = at(s0), at(s1)
        for side in (-1, 1):
            for o0, k0, o1, k1, look in whole if on else [*paved, (inner, "walk", inner, "skirt", KERB)]:
                q = [F.at(s0, side * o0, y0[k0]), F.at(s1, side * o0, y1[k0]), F.at(s1, side * o1, y1[k1]), F.at(s0, side * o1, y0[k1])]
                b.flat(q if side > 0 else q[::-1], [(0, 1, 2, 3)], **(look if on or look is not PAVING else WALK))  # a concrete band leads in
    for side in (-1, 1):
        for s, order in ((0.0, 1), (long_, -1)):  # end faces
            y = at(s)
            q = [F.at(s, side * o, k) for o, k in ((kerb, y["foot"] - 0.3), (kerb, y["walk"]), (inner, y["walk"]), (inner, y["wall"]), (outer, y["wall"]), (outer, y["slab"]), (inner, y["slab"]))]
            b.flat(q[:: order * side], [(0, 1, 2, 3, 4, 5, 6)], **KERB)
        o, rail = side * (outer - 0.28), side * (inner + 0.12)
        n = max(1, round(long_ / c["pillars"]))
        m = max(1, round(long_ / n / 2.6))
        for i in range(n + 1):
            pillar(b, f, F, min(max(long_ * i / n, 0.3), long_ - 0.3), o, h(long_ * i / n) + RISE + 0.1, 0.66 if i in (0, n) else 0.56, 1.45 if i in (0, n) else 1.2)
        for i in range(n * m):
            s0, s1 = long_ * i / (n * m), long_ * (i + 1) / (n * m)
            p, q = (np.array(F.at(s, rail, h(s) + RISE)) for s in (s0, s1))
            if i % m:
                b.beam(p + (0, 0.2, 0), p + (0, 0.98, 0), 0.07, 0.07, up=(1, 0, 0), **IRON)
            for y, t in ((0.93, 0.06), (0.36, 0.04)):
                b.beam(p + (0, y, 0), q + (0, y, 0), t, t, caps=False, **IRON)
            bars(f, p, q, 0.36, 0.93)
    ring = [F(0, -outer), F(long_, -outer), F(long_, outer), F(0, outer)]
    tall = [h(s) for s in s_]
    S.places.append({"id": c["id"], "name": c["name"], "detail": c["detail"], "basis": "reconstructed", "ring": [(e + S.origin[0], n + S.origin[1]) for e, n in ccw(ring)], "base": min(tall), "top": max(tall) + 1.6})


def bars(f, p, q, h0, h1, step=0.115):
    """Upright bars as one see-through quad to each side: the lattice material with one coordinate held still."""
    n = np.cross(q - p, (0, 1, 0))
    w = float(np.linalg.norm(q - p)) * 0.62 / step
    v = [p + (0, h0, 0), q + (0, h0, 0), q + (0, h1, 0), p + (0, h1, 0)]
    f.add(v, np.tile(n / np.linalg.norm(n), (4, 1)), [(0, 1, 2), (0, 2, 3), (0, 2, 1), (0, 3, 2)], uv=[(0, 0.045), (w, 0.045), (w, 0.045), (0, 0.045)], color=IRON["color"], mat=LATTICE)


def gazebo(S):
    """Six slim posts under a roof that sweeps up like a pagoda, at the end of a terrace with picnic tables."""
    g = level(72.7)
    terrace, ways = S.local(TERRACE), shapely.Polygon(S.local(WAYS)).difference(shapely.Polygon(S.local(TERRACE)))
    floor = Drawn.under(S.local([*TERRACE, *WAYS]), S.origin)
    top = floor.patch(*floor.box)
    for ring in (terrace, list(ways.exterior.coords)[:-1]):
        carpet(S.main, ring, floor, S.origin, step=2.5, rim=(176, 164, 148), **PATIO)
    rng = np.random.default_rng(1814)
    for r, line in HEDGES:
        long_ = length(line)
        for s in np.arange(0.2, long_, 1.35 * r):
            p, _ = along(line, s)
            bush(S.fine, S.local([p])[0], float(top([p])[0]) - 0.08, r * rng.uniform(0.9, 1.12), rng, sides=7, tone=(58, 73, 44), tall=1.6)
    b, f = S.on(g)
    F = S.frame(412.2, 1814.4, 0.0)
    y = lambda k: g + k
    roof_ = {"color": (58, 88, 92), "mat": PAINT}  # dark green in photographs, blue under the sky from above
    post_ = {"color": (38, 50, 50), "mat": PAINT}
    c = F.at(0, 0, 0)
    six = lambda r, turn=30.0: [F(r * np.cos(np.radians(turn + 60 * k)), r * np.sin(np.radians(turn + 60 * k))) for k in range(6)]
    b.prism(shapely.Polygon(six(2.15)), y(-0.6), y(0.24), color=(206, 196, 180), mat=CONCRETE)
    rows = [(2.42, 3.06), (1.55, 3.4), (1.02, 3.74), (0.52, 4.3), (0.2, 4.95), (0.05, 5.3)]
    for (r0, y0), (r1, y1) in zip(rows, rows[1:]):
        p, q = six(r0), six(r1)
        for i in range(6):
            j = (i + 1) % 6
            b.flat([up(p[i], y(y0)), up(p[j], y(y0)), up(q[j], y(y1)), up(q[i], y(y1))], [(0, 1, 2, 3)], **roof_)
    p = six(2.42)
    for i in range(6):
        b.beam(up(p[i], y(3.02)), up(p[(i + 1) % 6], y(3.02)), 0.1, 0.12, **post_)
        for (r0, y0), (r1, y1) in zip(rows, rows[1:]):  # raised seams on the hips
            f.beam(up(six(r0)[i], y(y0 + 0.02)), up(six(r1)[i], y(y1 + 0.02)), 0.05, 0.05, caps=False, **post_)
    lid(b, p, y(3.02), color=(120, 128, 130), mat=PAINT)
    b.flat([up(q, y(2.98)) for q in p][::-1], [(0, 1, 2, 3, 4, 5)], color=(120, 128, 130), mat=PAINT)
    f.lathe([(0.05, 5.28), (0.12, 5.4), (0.05, 5.52), (0.0, 5.75)], center=(c[0], g, c[2]), sides=8, **post_)
    q = six(1.95)
    for i in range(6):
        b.beam(up(q[i], y(0.24)), up(q[i], y(3.0)), 0.11, 0.11, up=(1, 0, 0), **post_)
        a, z = np.array(up(q[i], 0.0)), np.array(up(q[(i + 1) % 6], 0.0))
        t = (z - a) / np.linalg.norm(z - a)
        for e, d in ((a, t), (z, -t)):  # arched brackets below the eaves
            line = [e + d * (0.62 * (1 - np.cos(x))) + (0, y(2.3 + 0.62 * np.sin(x)), 0) for x in np.linspace(0, np.pi / 2, 5)]
            for m0, m1 in zip(line, line[1:]):
                f.beam(m0, m1, 0.05, 0.05, caps=False, **post_)
        if i != 4:  # the side towards the terrace is open
            for h in (0.36, 1.0):
                f.beam(a + (0, y(h), 0), z + (0, y(h), 0), 0.05, 0.05, caps=False, **post_)
            bars(f, a + (0, g, 0), z + (0, g, 0), 0.36, 1.0)
    f.box(F.at(0, 0, y(2.9)), (0.3, 0.12, 0.3), color=(255, 218, 164), mat=LAMP, light=1.2, prog=WITH_LAMPS)
    S.place("mi-gazebo", "Gazebo", "Six-sided shelter with picnic tables, beside the River Hall of Harbor Town.", p, g, g + 5.7)
    for e, n, turn in ((411.2, 1809.9, 60), (415.4, 1812.4, -30), (416.6, 1809.0, 35), (412.8, 1807.0, -25), (419.0, 1804.5, 15), (415.0, 1802.2, 80), (421.0, 1800.3, 50), (417.0, 1798.1, -10)):
        picnic(f, S.frame(e, n, turn), float(top([(e, n)])[0]) + 0.05)


def picnic(f, T, y):
    """Table and two benches on steel frames."""
    wood = {"color": (104, 84, 68), "mat": WOOD}
    f.box(T.at(0, 0, y + 0.73), (1.85, 0.05, 0.76), yaw=T.heading, **wood)
    for v in (-0.68, 0.68):
        f.box(T.at(0, v, y + 0.44), (1.85, 0.05, 0.28), yaw=T.heading, **wood)
    for u in (-0.62, 0.62):
        for v in (-1, 1):
            f.beam(T.at(u, v * 0.62, y), T.at(u, v * 0.2, y + 0.71), 0.06, 0.06, caps=False, **IRON)
        f.beam(T.at(u, -0.78, y + 0.4), T.at(u, 0.78, y + 0.4), 0.06, 0.05, caps=False, **IRON)


def build(S):
    for c in PLANS["crossings"]:
        crossing(S, c)
    gazebo(S)
