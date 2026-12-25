"""Soul & Spirits brewery, 845 North Main Street: a low brick store painted white, its name in black letters over the street.

Plan and height from lidar (2017); windows, letters and lamps along Main Street measured in a photograph of the brewery's own
and in the aerial of June 2025, which shows this front. The photograph ends after SPIRITS; that seven more letters follow can
be seen from the air, that they read BREWERY is a guess, and so are the other sides. Zero is 72.8 m above sea level.
"""
from town import *

WHITE, BARE = dict(color=(222, 221, 216), mat=BRICK), dict(color=(138, 88, 74), mat=BRICK)
WARM = dict(use=SHOP + ONE_ROOM, shop=True, cool=0.0, level=0.02)


def wash(m, a, c, spots, foot, top):
    """The fans of light that lamps on top of a wall throw down it, dying away above the windows."""
    _, _, n = axes(a, c)
    s = np.concatenate([[0.0], np.arange(spots[0] % 0.585, n, 0.585), [n]])
    deep = np.array([0.0, 0.2, 0.55, 1.05, 1.65, top - foot])
    at, right = on_wall(a, c, 0.0, top, 0.008)
    S, D = np.meshgrid(s, deep)
    S, D = S.ravel(), D.ravel()
    fans = np.exp(-(((S[:, None] - spots) / (0.45 + 0.5 * D[:, None])) ** 2)).sum(1)
    light = 0.0022 * fans * np.exp(-D / 0.95) * np.clip((top - foot - D) / 0.6, 0, 1)
    k = len(s)
    tri = [t for j in range(len(deep) - 1) for i in range(k - 1) for t in ((j * k + i, j * k + k + i, j * k + k + i + 1), (j * k + i, j * k + k + i + 1, j * k + i + 1))]
    right = np.asarray(right, float)
    pos = np.asarray(at) + np.outer(S, right) - np.outer(D, (0, 1, 0))
    m.add(pos, np.tile(np.cross(right, (0, 1, 0)), (len(pos), 1)), tri, uv=np.stack([S, top - D], 1), color=WHITE["color"], mat=BRICK, light=light, prog=WITH_LAMPS)


def build(m, f):
    ring = [(-20.2, -43.5), (25.2, -45.6), (27.9, 16.1), (1.1, 17.2), (1.9, 45.5), (-27.9, 41.0), (-20.4, 17.6)]
    top = 8.95
    a, c = ring[1], ring[2]
    pane = lambda w: m.glazing(w + 0.3, 2.1, w, 1.5, recess=0.18, bar=0.06, frame=(26, 27, 29), glass=(26, 28, 31), blinds=0.1, **WARM)
    narrow, broad = pane(1.35), pane(1.6)
    at = [3.4, 9.6, 15.6, 19.9, 22.1, 25.4, 28.8, 31.6, 34.8, 38.3, 47.9, 50.9, 54.1, 57.1]
    wall(m, a, c, 0.5, 4.5, **WHITE)
    cells(m, a, c, 4.5, 6.6, [(s, 1.9 if 3 < i < 8 else 1.65, broad if 3 < i < 8 else narrow) for i, s in enumerate(at)], **WHITE)
    wall(m, a, c, 6.6, top, **WHITE)
    rails(m, a, c, [4.6], 0.12, 0.07, ends=False, **WHITE)
    for i in (0, 2, 3, 4, 5, 6):
        p, q = ring[i], ring[(i + 1) % len(ring)]
        style = WHITE if i in (0, 2, 3) else BARE
        wall(m, p, q, -0.5, top, **style)
    lid(m, grow(ring, -0.3), 8.74, color=(62, 64, 68), mat=MATTE, ao=0.94)
    course(m, ring + ring[:1], [(0.0, top), (0.04, top), (0.04, top + 0.1), (-0.34, top + 0.1), (-0.34, 8.74)], color=(176, 176, 172), mat=METAL)
    # The name fills the wall above the windows, lit by pairs of small floodlights.
    paint = dict(cap=1.7, font="caprasimo", weight=400, align="left", depth=0.0, curve=3, color=(38, 39, 42), mat=MATTE)
    f.text("SOUL & SPIRITS", *on_wall(a, c, 2.7, 6.66, 0.035), (0, 1, 0), spacing=0.24, **paint)
    f.text("BREWERY", *on_wall(a, c, 27.5, 6.66, 0.035), (0, 1, 0), spacing=-0.1, **paint)
    spots = np.arange(1.6, 60.0, 2.34)
    for s in spots:
        at_, right = on_wall(a, c, s, top - 0.12, 0.3)
        for d in (-0.16, 0.16):
            f.box((at_[0], at_[1], at_[2] - d), (0.2, 0.16, 0.2), color=(36, 36, 38), mat=PAINT)
    wash(m, a, c, spots, 6.62, top)
    # Door to the taproom under a flat black roof.
    black = dict(color=(34, 35, 38), mat=PAINT)
    door = m.glazing(3.2, 2.9, 2.9, 2.7, recess=0.05, mull=(0.725, 2.2), frame=(26, 27, 29), blinds=0.0, **WARM)
    t, o, _ = axes(a, c)
    P = lambda s, d: tuple(np.asarray(a, float) + t * s + o * d)
    wall(m, P(41.3, 0.04), P(44.5, 0.04), 3.0, 5.9, part=door, cols=1, rows=1, **black)
    r = ccw([P(40.6, 0), P(45.2, 0), P(45.2, 2.9), P(40.6, 2.9)])
    m.prism(Polygon(r), 6.05, 6.3, bottom=True, top=True, **black)
    for s in (40.8, 45.0):
        q = P(s, 2.7)
        m.beam((q[0], 2.4, -q[1]), (q[0], 6.05, -q[1]), 0.1, 0.1, caps=True, **black)
    # Yard to the north under a brown roof, and the wing behind it.
    blk(m, 14.0, 26.0, 17.4, 21.4, 6.0, 6.2, skip="", color=(126, 88, 66), mat=WOOD)
    for u in (14.3, 20.0, 25.7):
        blk(m, u - 0.08, u + 0.08, 21.1, 21.26, 2.0, 6.0, color=(126, 88, 66), mat=WOOD)
    festoon(f, [(15.0, 21.2, 5.9), (16.0, 34.0, 5.6), (26.0, 34.0, 5.6), (25.6, 21.2, 5.9)], sag=0.5, step=1.4)
    gate = m.glazing(4.6, 4.6, 3.4, 3.6, lift=-0.3, recess=0.1, mull=(0, 0.6), frame=(60, 62, 64), glass=(70, 72, 74), use=WAREHOUSE, level=0.0)
    for s in (6.0, 14.0, 22.0):
        t, o, _ = axes(ring[3], ring[4])
        p0, p1 = [tuple(np.asarray(ring[3], float) + t * x + o * 0.03) for x in (s - 2.3, s + 2.3)]
        wall(m, p0, p1, 2.2, 6.8, part=gate, cols=1, rows=1, **WHITE)
    equipment_on(m, [(14.0, 9.6, 2.0, 3.0, 1.4), (21.0, 9.0, 4.2, 4.2, 2.0), (27.0 - 4, 10.0, 1.4, 3.0, 1.2), (30.0 - 4.5, 9.0, 2.6, 3.4, 1.4), (20.0, -6.4, 4.4, 3.2, 1.5), (12.0, -15.0, 2.4, 2.4, 1.2), (15.4, -29.0, 2.0, 3.6, 1.4), (18.6, -30.6, 4.0, 2.4, 1.4), (22.6, -29.4, 2.6, 3.0, 1.6)], 8.5)
    return dict(places={"soul": (ring, top)})
