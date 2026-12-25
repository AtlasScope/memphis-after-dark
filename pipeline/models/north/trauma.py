"""Regional One Health, once called the Med: three white pods of 1983 on round columns, one of them over Jefferson Avenue.

Plan and heights come from the survey of 2017, colours, columns, window bands and signs from five street photographs of 2016
and the aerial picture of June 2025. The footbridge runs along the diagonal of the pods, between the columns of each pair, as
two of the photographs show. What stands below the two southern pods is only known in part: their stone base, its doors and
the stair at the end of the eastern bridge are guesses.
"""
import numpy as np
import shapely

from kit import *  # noqa: F403

G = 81.6  # heights below are metres above this level of the avenue (NAVD88)
WHITE = {"color": (234, 234, 230), "mat": CORRUGATED}  # boards a foot wide, their seams upright
STONE_TAN = {"color": (184, 162, 137), "mat": STONE}
CREAM = {"color": (224, 214, 194), "mat": CORRUGATED}
SIDING = {"color": (204, 188, 166), "mat": CORRUGATED}
BRONZE = (74, 62, 52)
CORRIDOR = 60.0  # longer than any piece of the bridges, so that a bridge is one window with one set of lamps and not a chessboard
FLOOR, SILL, RIM, TOP = 13.1, 11.15, 21.9, 23.7  # underside of a pod, of the box below it, top of the wall, crest of the bevel
HALF, CUT = 20.0, 4.2  # half the width of a pod and the length its corners lose on either side
TOWERS = ((2536.4, -246.9, 27.1), (2582.7, -278.2, 27.0), (2571.9, -286.4, 27.0), (2616.2, -320.2, 27.2), (2605.4, -328.4, 27.8), (2644.4, -323.7, 27.1))


def eight(F, half, cut=CUT):
    """Square with cut corners, starting with its east side."""
    h, k = half, half - cut
    return F.ring((h, -k), (h, k), (k, h), (-k, h), (-h, k), (-h, -k), (-k, -h), (k, -h))


def boards(b, a, c, y0, y1, **kw):
    """Wall of level boards between two plan points; y0, y1: heights of its foot and top at both ends."""
    a, c = np.asarray(a, float), np.asarray(c, float)
    ln = float(np.hypot(*(c - a)))
    o = out_of((c - a) / ln)
    v = [up(a, y0[0]), up(c, y0[1]), up(c, y1[1]), up(a, y1[0])]
    b.add(v, np.tile((o[0], 0, -o[1]), (4, 1)), [(0, 1, 2), (0, 2, 3)], uv=[(0, 0), (0, ln), (y1[1] - y0[1], ln), (y1[0] - y0[0], 0)], **(SIDING | kw))


def strip(b, a, c, y0, y1, part, step, rows=1, storey=3.15):
    """Glass from one end of a wall to the other with a whole number of panes, each about `step` wide."""
    a, c = np.asarray(a, float), np.asarray(c, float)
    ln = float(np.hypot(*(c - a)))
    o = out_of((c - a) / ln)
    n = max(1, round(ln / step)) * step
    v = [up(a, y0[0]), up(c, y0[1]), up(c, y1[1]), up(a, y1[0])]
    b.add(v, np.tile((o[0], 0, -o[1]), (4, 1)), [(0, 1, 2), (0, 2, 3)], uv=[(0, 0), (n, 0), (n, rows * storey), (0, rows * storey)], part=part, color=BRONZE, mat=PAINT)


def windows(b, a, c, y, pane, ribbon, tall):
    """Two bands of windows on one side of a pod: glass strips at both ends, pairs of panes hung from a thin line of glass."""
    a, c = np.asarray(a, float), np.asarray(c, float)
    t = (c - a) / np.hypot(*(c - a))
    n = out_of(t)
    dark = {"color": BRONZE, "mat": PAINT}

    def piece(s0, s1, h0, h1, part, cols=1, rows=1):
        front(b, [a + t * s0 + n * 0.03, a + t * s1 + n * 0.03], y(h0), y(h1), part=part, cols=cols, rows=rows, **dark)

    for s in (2.2, 27.8):
        piece(s, s + 1.6, 16.1, 21.6, pane, rows=3)
        piece(s, s + 1.6, 13.2, 16.1, tall)
    for h in (21.6, 17.9):
        for s, k in ((3.8, 1), (10.3, 2), (18.3, 2), (26.2, 1)):
            piece(s, s + 1.55 * k, h - 1.8, h, pane, cols=k)
        for s0, s1 in ((5.35, 10.3), (13.4, 18.3), (21.4, 26.2)):
            piece(s0, s1, h - 0.65, h, ribbon, cols=2)


def pod(S, F, y, glass, roof_at):
    b, f = S.main, S.fine
    ring, box = eight(F, HALF), eight(F, HALF - 4.7)
    front(b, [*ring, ring[0]], y(FLOOR), y(RIM), **WHITE)
    crest = eight(F, HALF - 1.6, CUT - 0.7)
    metal = {"color": (214, 218, 222), "mat": PAINT}
    for i in range(8):
        j = (i + 1) % 8
        b.flat([up(ring[i], y(RIM)), up(ring[j], y(RIM)), up(crest[j], y(TOP)), up(crest[i], y(TOP))], [(0, 1, 2, 3)], **metal)
        b.flat([up(box[i], y(FLOOR)), up(box[j], y(FLOOR)), up(ring[j], y(FLOOR)), up(ring[i], y(FLOOR))], [(0, 1, 2, 3)], color=(214, 208, 194), mat=PAINT, ao=0.6)
    roof(b, crest, y(roof_at), parapet=TOP - roof_at, thick=0.35, wall=metal["color"], mat=PAINT, color=(226, 222, 212))
    front(b, [*box, box[0]], y(SILL), y(FLOOR), **(CREAM | {"ao": 0.75}))
    b.flat([up(p, y(SILL)) for p in box], [tuple(range(7, -1, -1))], color=(206, 198, 182), mat=PAINT, ao=0.5)
    for i in (0, 2, 4, 6):
        windows(b, ring[i], ring[i + 1], y, *glass)
        # Round vents of the plant floor.
        a, c = np.asarray(box[i]), np.asarray(box[i + 1])
        t = (c - a) / np.hypot(*(c - a))
        for s in (2.7, 8.3, 13.9, 19.5):
            p = a + t * (s - 0.55)
            for r, out, tone, mat in ((0.78, 0.03, (190, 180, 160), PAINT), (0.68, 0.05, (120, 104, 86), WOOD)):
                m = p + out_of(t) * out
                q = [m + t * r * np.cos(w) for w in np.linspace(0, 2 * np.pi, 18, endpoint=False)]
                f.flat([up(v, y(12.1) + r * np.sin(w)) for v, w in zip(q, np.linspace(0, 2 * np.pi, 18, endpoint=False))], [tuple(range(18))], color=tone, mat=mat)
    return ring


def pillar(b, p, foot, y):
    """Round column: a cone and a dark neck under the box."""
    b.lathe([(0.96, 0.0), (0.96, y(9.3) - foot), (0.72, y(9.95) - foot)], center=up(p, foot), sides=18, smooth=True, color=(226, 216, 196), mat=CONCRETE)
    b.lathe([(0.72, y(9.95) - foot), (0.72, y(SILL) - foot)], center=up(p, foot), sides=12, smooth=True, color=(84, 74, 64), mat=PAINT)


def lamps_below(b, F, spots, y):
    """Flat lamps under a pod, which light the avenue and the entrance after dark."""
    for u, v in spots:
        b.box(F.at(u, v, y(SILL) - 0.03), (0.7, 0.06, 0.7), yaw=F.heading, color=(255, 240, 214), mat=LAMP, light=2.0, prog=WITH_LAMPS)


def stone_block(b, ring, foot, top, y, parapet=0.5):
    ring = ccw(ring)
    front(b, [*ring, ring[0]], foot, y(top), **STONE_TAN)
    roof(b, ring, y(top - parapet), parapet=parapet, wall=(190, 172, 150), color=(224, 220, 210), mat=CONCRETE)


def tube_walk(b, points, crests, y, pane, half=1.5, trough=1.8, deep=1.9):
    """Footbridge between the pods: a trough of tan boards under a vault of dark glass, both `deep` metres high.

    points: its middle line in plan; crests: height of the vault's top at each of them; pane: settings of the glass.
    """
    p = np.asarray(points, float)
    d = np.diff(p, axis=0)
    d /= np.linalg.norm(d, axis=1, keepdims=True)
    side = np.stack([d[:, 1], -d[:, 0]], 1)
    miter = [side[0]]
    for a, c in zip(side, side[1:]):
        m = a + c
        miter.append(m / np.dot(m, a))
    miter = np.array([*miter, side[-1]])
    sill = [y(c - deep) for c in crests]
    foot = [s - deep for s in sill]
    turn = np.linspace(0, np.pi, 8)
    across, high = half * np.cos(turn), deep * np.sin(turn)
    step = np.concatenate([[0], np.cumsum(np.hypot(np.diff(across), np.diff(high)))])
    panes = b.glazing(bay=CORRIDOR, storey=step[-1], w=CORRIDOR, h=step[-1] - 0.02, mull=(1.5, 0), **pane)
    for i in range(len(p) - 1):
        j = i + 1
        n = max(1, round(float(np.hypot(*(p[j] - p[i]))) / 1.5))
        at = lambda k, x: p[k] + x * miter[k]
        for s in (1, -1):
            k0, k1 = (i, j) if s > 0 else (j, i)
            boards(b, at(k0, s * trough), at(k1, s * trough), (foot[k0], foot[k1]), (sill[k0], sill[k1]))
            b.flat([up(at(k0, s * trough), sill[k0]), up(at(k1, s * trough), sill[k1]), up(at(k1, s * half), sill[k1]), up(at(k0, s * half), sill[k0])], [(0, 1, 2, 3)], **SIDING)
        b.flat([up(at(i, -trough), foot[i]), up(at(i, trough), foot[i]), up(at(j, trough), foot[j]), up(at(j, -trough), foot[j])], [(3, 2, 1, 0)], color=(176, 162, 142), mat=PAINT, ao=0.6)
        for k in range(len(turn) - 1):
            v = [up(at(i, across[k]), sill[i] + high[k]), up(at(j, across[k]), sill[j] + high[k]), up(at(j, across[k + 1]), sill[j] + high[k + 1]), up(at(i, across[k + 1]), sill[i] + high[k + 1])]
            normal = np.cross(np.subtract(v[1], v[0]), np.subtract(v[3], v[0]))
            b.add(v, np.tile(normal / np.linalg.norm(normal), (4, 1)), [(0, 1, 2), (0, 2, 3)], uv=[(0, step[k]), (n * 1.5, step[k]), (n * 1.5, step[k + 1]), (0, step[k + 1])], part=panes, color=BRONZE, mat=PAINT)
    for i, s in ((0, -1), (-1, 1)):  # closed ends
        v = [up(p[i] - trough * miter[i], foot[i]), up(p[i] - trough * miter[i], sill[i]), *(up(p[i] - x * miter[i], sill[i] + h) for x, h in zip(across, high)), up(p[i] + trough * miter[i], sill[i]), up(p[i] + trough * miter[i], foot[i])]
        b.flat(v[::s], [tuple(range(len(v)))], **SIDING)


def glass_link(b, a, c, width, y, y0, tops, part, step=1.35):
    """Closed bridge of dark glass between two points. tops: height of the roof at both ends."""
    a, c = np.asarray(a, float), np.asarray(c, float)
    t = (c - a) / np.hypot(*(c - a))
    n = out_of(t) * width / 2
    q = [a + n, c + n, c - n, a - n]
    h = [tops[0], tops[1], tops[1], tops[0]]
    for i in range(4):
        j = (i + 1) % 4
        strip(b, q[i], q[j], (y(y0), y(y0)), (y(h[i]), y(h[j])), part, step, rows=3)
    b.flat([up(p, y(y0)) for p in q], [(3, 2, 1, 0)], color=(120, 104, 88), mat=PAINT, ao=0.6)
    b.flat([up(p, y(k)) for p, k in zip(q, h)], [(0, 1, 2, 3)], color=(228, 226, 220), mat=PAINT)


def street_bridge(S, y, foot):
    """Bridge over the avenue between the Rout Center and the Adams Pavilion. The maps give it as a building."""
    b, f = S.main, S.fine
    a, c = (np.asarray(p) for p in S.local([(2517.4, -287.8), (2506.3, -243.4)]))  # both ends reach into the outlines of the maps
    t = (c - a) / np.hypot(*(c - a))
    n = out_of(t) * 1.85
    ln = float(np.hypot(*(c - a)))
    low, high = 10.0, 12.05  # roof at both ends
    skin = {"color": (138, 130, 120), "mat": PAINT}
    band = b.glazing(bay=CORRIDOR, storey=1.9, w=CORRIDOR, h=1.8, recess=0.05, mull=(2.4, 0), bar=0.05, frame=BRONZE, glass=(30, 34, 42), mirror=0.35, blinds=0.0, use=HOSPITAL, level=0.012, seed=0.785)
    for s, (p, q) in ((1, (a, c)), (-1, (c, a))):
        h = (low, high) if s > 0 else (high, low)
        o = out_of((q - p) / ln)
        strip(b, p + n * s, q + n * s, (y(h[0] - 2.1), y(h[1] - 2.1)), (y(h[0] - 0.35), y(h[1] - 0.35)), band, 2.4, storey=1.9)
        for d0, d1 in ((-4.0, -2.1), (-0.35, 0.0)):
            v = [up(p + n * s, y(h[0] + d0)), up(q + n * s, y(h[1] + d0)), up(q + n * s, y(h[1] + d1)), up(p + n * s, y(h[0] + d1))]
            b.add(v, np.tile((o[0], 0, -o[1]), (4, 1)), [(0, 1, 2), (0, 2, 3)], uv=[(0, 0), (ln, 0), (ln, d1 - d0), (0, d1 - d0)], **skin)
    q = [a + n, c + n, c - n, a - n]
    h = [low, high, high, low]
    b.flat([up(p, y(k)) for p, k in zip(q, h)], [(0, 1, 2, 3)], color=(224, 222, 214), mat=PAINT)
    b.flat([up(p, y(k - 4.0)) for p, k in zip(q, h)], [(3, 2, 1, 0)], color=(110, 98, 86), mat=PAINT, ao=0.55)
    for i, j in ((1, 2), (3, 0)):
        b.flat([up(q[i], y(h[i] - 4.0)), up(q[j], y(h[j] - 4.0)), up(q[j], y(h[j])), up(q[i], y(h[i]))], [(0, 1, 2, 3)], **skin)
    m = a + t * (ln - 8.1)  # its one pier stands on the walk in front of the pavilion
    F = S.frame(*(m + np.asarray(S.origin)), float(np.degrees(np.arctan2(t[1], t[0]))))
    g = foot(m)
    b.box(up(m, (g - 0.8 + y(6.9)) / 2), (0.8, y(6.9) - g + 0.8, 1.6), yaw=F.heading, color=(104, 98, 92), mat=PAINT)
    b.box(up(m, y(7.2)), (1.1, 0.7, 3.3), yaw=F.heading, **skin)
    f.box(up(m, y(7.6)), (0.9, 0.3, 2.6), yaw=F.heading, **skin)
    return [tuple(p) for p in ccw(q)]


def signs(S, F, y):
    """Name and round mark on the side of the northern pod that drivers see, on both approaches."""
    b, f = S.main, S.fine
    blue = {"color": (38, 96, 190), "mat": LAMP, "light": 0.018, "prog": WITH_POWER, "side": (22, 56, 120)}
    for side, start in (("e", -6.7), ("w", 6.7)):
        face = Face(F, side, HALF if side == "e" else -HALF)
        k = face.sign
        disc = shapely.Point(0, 0).buffer(1.05, 10)
        at = face.at(start, y(14.57), 0.06)
        plate(b, disc, at, face.right, depth=0.12, **blue)
        f.text("r", face.at(start - 0.05 * k, y(13.97), 0.2), right=face.right, cap=1.5, font="bitter", weight=700, depth=0.04, color=(244, 246, 250), mat=LAMP, light=0.045, prog=WITH_POWER)
        words = "Regional One Health"
        width = text_length(words, 0.88, font="open-sans", weight=700, spacing=0.03)
        flat = {n: v for n, v in blue.items() if n != "side"}
        b.text(words, face.at(start + k * (1.75 + width / 2), y(14.16), 0.06), right=face.right, cap=0.88, font="open-sans", weight=700, spacing=0.03, depth=0.12, curve=2, **flat)


def entrance(S, F, D, y, foot):
    """Way in below the middle pod: steps up to a floor behind the columns and a glass front under the footbridge. D: frame along that bridge."""
    b, f = S.main, S.fine
    floor = F.ring((9.0, -13.4), (17.1, -13.4), (17.0, 16.4), (-16.0, 16.4), (-14.6, 11.4))
    low = min(foot(p) for p in floor)
    b.prism(shapely.Polygon(ccw(floor)), low - 0.8, y(0.15), color=(176, 168, 154), mat=CONCRETE)
    m = foot(F(-1.0, 18.8))
    stairs(b, F(-1.0, 18.9), F(-1.0, 16.4), m, y(0.15), 15.0, color=(166, 162, 154), mat=CONCRETE)
    # A wall below the bridge, dark glass in its northern half.
    face = Face(D, "n", 1.5)
    b.prism(shapely.Polygon(ccw(D.rect(-13.0, -2.4, 17.6, 1.5))), low - 0.8, y(6.82), top=False, **STONE_TAN)
    doors = b.glazing(bay=2.1, storey=3.3, w=2.02, h=3.2, recess=0.05, mull=(1.05, 2.3), bar=0.07, frame=BRONZE, glass=(34, 38, 42), mirror=0.2, blinds=0.0, use=HOSPITAL, level=0.035, cool=0.3, seed=0.87)
    boards(b, D(1.4, 1.55), D(-12.95, 1.55), (y(3.45), y(3.45)), (y(6.6), y(6.6)))
    face = Face(D, "n", 1.54)
    face.wall(b, -12.4, 0.2, y(0.15), y(3.45), part=doors, rows=1, color=BRONZE, mat=PAINT)
    face.wall(b, 6.2, 10.4, y(0.15), y(3.45), part=doors, rows=1, color=BRONZE, mat=PAINT)
    b.box(D.at(-6.1, 2.4, y(4.2)), (13.4, 1.5, 1.9), yaw=D.heading, color=(66, 62, 60), mat=PAINT)
    board = Face(D, "n", 3.36)
    f.text("HOSPITAL ENTRANCE", board.at(-6.1, y(3.98), 0.0), right=board.right, cap=0.46, font="open-sans", weight=700, spacing=0.05, depth=0.03, color=(240, 240, 236), mat=LAMP, light=0.06, prog=WITH_POWER)
    plate(b, shapely.box(-3.3, -0.5, 3.3, 0.5), face.at(8.3, y(4.9), 0.0), face.right, depth=0.16, color=(34, 32, 34), mat=PAINT)
    f.text("EMERGENCY ENTRANCE", face.at(8.3, y(4.75), 0.18), right=face.right, cap=0.36, font="open-sans", weight=700, spacing=0.03, depth=0.02, color=(255, 58, 48), mat=LAMP, light=0.11, prog=WITH_POWER)
    for u in (-8.4, -1.0, 6.4):
        railing(f, [F.at(u, 16.6, y(0.15)), F.at(u, 18.9, m)], h=0.95, post=1.2, kind="rails", color=(58, 50, 46))
    # Beds with low walls of the same stone on both sides of the steps.
    rng = np.random.default_rng(877)
    for u0, u1 in ((-13.4, -8.8), (6.8, 15.6)):
        r = F.rect(u0, 16.4, u1, 18.7)
        g = min(foot(p) for p in r)
        b.prism(shapely.Polygon(ccw(r)), g - 0.8, y(0.55), top=False, **STONE_TAN)
        roof(b, r, y(0.35), parapet=0.2, thick=0.24, wall=(186, 170, 150), mat=STONE, color=(70, 58, 46))
        for u in np.arange(u0 + 0.8, u1 - 0.5, 1.05):
            bush(f, F(u + rng.uniform(-0.15, 0.15), 17.55 + rng.uniform(-0.25, 0.25)), y(0.33), rng.uniform(0.42, 0.62), rng, sides=8, leaves=24, tall=1.0, rows=5, loose=0.12)


def direction_sign(S, F, foot):
    """White, red and blue board on a low wall at the foot of the steps, words and colours from a photograph."""
    b, f = S.main, S.fine
    p = F(-8.0, 25.5)
    D = S.frame(*(np.asarray(p) + np.asarray(S.origin)), -46.0)
    g = foot(p)
    q = D.rect(-1.75, -0.32, 1.75, 0.32)
    front(b, [*q, q[0]], g - 0.6, g + 0.66, **STONE_TAN)
    b.box(D.at(0, 0, g + 0.70), (3.62, 0.08, 0.76), yaw=D.heading, color=(118, 122, 128), mat=CONCRETE)
    for y0, y1, tone in ((0.74, 1.72, (32, 44, 176)), (1.72, 2.06, (196, 28, 36)), (2.06, 2.42, (238, 240, 242))):
        b.box(D.at(0, 0, g + (y0 + y1) / 2), (3.2, y1 - y0, 0.24), yaw=D.heading, color=tone, mat=PAINT)
    face = Face(D, "n", 0.12)
    look = {"right": face.right, "font": "open-sans", "weight": 700, "depth": 0.006, "curve": 2, "align": "left", "color": (240, 240, 238), "mat": PAINT}
    disc = shapely.Point(0, 0).buffer(0.13, 6)
    plate(f, disc, face.at(1.36, g + 2.24, 0.004), face.right, depth=0.004, color=(120, 140, 170), mat=PAINT)
    f.text("Regional One Health", face.at(1.14, g + 2.18, 0.004), cap=0.15, **(look | {"color": (96, 116, 150)}))
    for words, u, h, cap in (("Emergency", 1.05, 1.80, 0.20), ("Entrance", 1.05, 1.52, 0.14), ("Main Hospital", 0.95, 1.30, 0.10), ("Elvis Presley Trauma Center", 0.95, 1.11, 0.10)):
        f.text(words, face.at(u, g + h, 0.004), cap=cap, **look)
    for h, k in ((1.90, 1.0), (1.59, 0.7)):  # arrows to the left
        arrow = shapely.Polygon([(-0.16, 0), (-0.04, 0.09), (-0.04, 0.025), (0.14, 0.025), (0.14, -0.025), (-0.04, -0.025), (-0.04, -0.09)])
        plate(f, shapely.affinity.scale(arrow, k, k, origin=(0, 0)), face.at(1.30, g + h, 0.004), face.right, depth=0.006, color=(240, 240, 238), mat=PAINT)


def build(S):
    b, f = S.on(level(G))
    y = lambda k: level(G) + k
    T = Terrain().patch(2490, -430, 2680, -210)
    foot = lambda p: float(T([(p[0] + S.origin[0], p[1] + S.origin[1])])[0])
    pods = [S.frame(2559.6, -261.6, -2.2), S.frame(2594.3, -303.3, -6.3), S.frame(2627.5, -345.4, -6.2)]
    coat = dict(frame=BRONZE, glass=(28, 36, 50), mirror=0.4, use=HOSPITAL, bar=0.05)
    pane = b.glazing(bay=1.55, storey=1.8, w=1.46, h=1.7, recess=0.06, blinds=0.35, seed=0.79, **coat)
    ribbon = b.glazing(bay=2.45, storey=0.65, w=2.38, h=0.56, recess=0.06, blinds=0.1, seed=0.79, **coat)
    tall = b.glazing(bay=1.6, storey=2.9, w=1.46, h=2.8, recess=0.06, blinds=0.6, seed=0.79, **coat)
    rings = [pod(S, F, y, (pane, ribbon, tall), at) for F, at in zip(pods, (22.8, 22.95, 22.8))]  # the helipad of models/air stands on the middle one
    for F in (pods[0], pods[2]):  # round vents, set out as in the aerial picture of the northern roof
        for u, v in ((-8.7, 10.7), (-10.0, 7.5), (0.6, 5.4), (-15.8, 1.5), (-16.5, -4.6), (15.9, 1.5), (7.0, -11.2), (-14.6, -14.6), (1.8, -15.9), (3.0, 15.5), (14.6, 14.4)):
            f.lathe([(0.5, 0.0), (0.5, 0.35), (0.0, 0.5)], center=F.at(u, v, y(22.8)), sides=10, color=(206, 202, 192), mat=PAINT)
    for F in pods:
        for p in eight(F, 14.4, 3.6):  # just clear of the kerbs of the avenue
            pillar(b, p, foot(p) - 1.0, y)
    for east, north, top in TOWERS:
        F = S.frame(east, north, -6.3 if north < -250 else -2.2)
        q = eight(F, 4.25, 2.49)
        stone_block(b, q, min(foot(p) for p in q) - 1.5, top + 0.4, y)
    lamps_below(b, pods[0], [(u, v) for u in (-9, 0, 9) for v in (-7, 7)], y)
    lamps_below(b, pods[1], [(-9, 11), (0, 11), (9, 11)], y)
    signs(S, pods[0], y)
    entrance(S, pods[1], S.frame(2594.3, -303.3, -51.3), y, foot)
    direction_sign(S, pods[1], foot)
    # Stone base below the two southern pods, behind the columns; the middle one ends at the footbridge.
    for q in (pods[1].ring((-12.6, -12.6), (9.0, -12.6), (-12.6, 9.0)), pods[2].rect(-12.6, -12.6, 12.6, 12.6)):
        front(b, [*q, q[0]], min(foot(p) for p in q) - 1.5, y(SILL), **STONE_TAN)
    gate = {"color": (120, 116, 110), "mat": CORRUGATED}
    for v in (-7.5, 0.0, 7.5):
        g = foot(pods[2](13, v))
        Face(pods[2], "e", 12.66).wall(b, v - 2.0, v + 2.0, g, g + 3.6, **gate)
    # Low wings: ambulance hall, emergency wing, and the wing beside the old tower.
    hall = S.local([(2612.9, -287.4), (2625.0, -288.7), (2623.4, -306.4), (2611.4, -305.0)])
    wing = S.local([(2611.4, -305.0), (2648.2, -309.2), (2646.4, -327.6), (2609.8, -324.0)])
    west = S.local([(2594.4, -322.6), (2609.8, -324.4), (2606.4, -372.6), (2603.0, -372.2), (2601.2, -387.1), (2589.2, -385.6), (2593.4, -347.6), (2591.0, -347.3)])
    for ring, top in ((hall, 4.3), (wing, 3.9), (west, 4.0)):
        stone_block(b, ring, min(foot(p) for p in ring) - 1.5, top + 0.5, y)
    name = Face(S.frame(2612.9, -287.4, -6.1), "n", 0.0)
    for words, cap, h in (("ELVIS PRESLEY MEMORIAL", 0.5, 3.45), ("TRAUMA CENTER", 0.5, 2.75), ("The Level 1 Trauma Center", 0.36, 2.15)):
        f.text(words, name.at(6.4, y(h), 0.02), right=name.right, cap=cap, font="open-sans", weight=700, spacing=0.06, depth=0.05, color=(74, 62, 54), mat=METAL)
    bays = b.glazing(bay=4.6, storey=4.4, w=4.2, h=4.0, recess=0.3, mull=(1.4, 1.0), bar=0.06, frame=BRONZE, glass=(40, 44, 48), mirror=0.15, blinds=0.0, use=HOSPITAL, level=0.03, cool=0.8, seed=0.91)
    a, c = (np.asarray(p) for p in S.local([(2647.0, -309.0), (2625.2, -306.6)]))
    g = max(foot(a), foot(c)) + 0.1
    o = out_of((c - a) / np.hypot(*(c - a))) * 0.04
    front(b, [a + o, c + o], g, g + 4.2, part=bays, rows=1, color=BRONZE, mat=PAINT)
    # Sloping glass roof between the pods and the old hospital.
    q = S.local([(2573.0, -318.4), (2574.4, -300.6), (2540.0, -296.8), (2538.7, -314.4)])
    h = (12.9, 7.0, 7.0, 12.9)
    sky = b.glazing(bay=1.6, storey=2.9, w=1.52, h=2.8, recess=0.03, bar=0.06, frame=(92, 104, 120), glass=(30, 44, 66), mirror=0.35, blinds=0.0, use=HOSPITAL, level=0.012, seed=0.95)
    v = np.array([up(p, y(k)) for p, k in zip(q, h)])
    n = np.cross(v[1] - v[0], v[2] - v[0])
    n /= np.linalg.norm(n)
    b.add(v, np.tile(n, (4, 1)), [(0, 1, 2), (0, 2, 3)], uv=[(0, 17.4), (0, 0), (35.2, 0), (35.2, 17.4)], part=sky, color=(92, 104, 120), mat=PAINT)
    low = min(foot(p) for p in q) - 1.5
    front(b, q[1:3], low, y(7.0), **STONE_TAN)
    for i, j in ((0, 1), (2, 3)):
        a, c = q[i], q[j]
        b.flat([up(a, low), up(c, low), up(c, y(h[j])), up(a, y(h[i]))], [(0, 1, 2, 3)], **STONE_TAN)
    # Shed roof along the avenue and the cooling plant behind it, in a steel frame.
    q = S.local([(2566.5, -285.6), (2539.6, -282.2), (2538.9, -287.4), (2565.8, -290.8)])
    b.flat([up(p, y(k)) for p, k in zip(q, (4.7, 4.7, 4.3, 4.3))], [(0, 1, 2, 3), (3, 2, 1, 0)], color=(168, 178, 186), mat=CORRUGATED)
    for p in q[:2]:
        b.tube([up(p, foot(p) - 0.5), up(p, y(4.6))], 0.16, sides=8, color=(196, 198, 196), mat=PAINT)
    P = S.frame(2539.2, -288.4, -7.2)
    for k in range(5):
        u = 1.6 + 5.1 * k
        b.box(P.at(u, -3.4, y(1.6)), (3.9, 3.4, 4.6), yaw=P.heading, color=(150, 146, 134) if k < 3 else (224, 224, 220), mat=CORRUGATED)
        for v in (-0.6, -6.3):
            f.beam(P.at(u + 2.55, v, foot(P(u + 2.55, v)) - 0.3), P.at(u + 2.55, v, y(4.2)), 0.22, 0.22, color=(176, 190, 198), mat=PAINT)
        f.beam(P.at(u + 2.55, -0.6, y(4.2)), P.at(u + 2.55, -6.3, y(4.2)), 0.22, 0.3, color=(176, 190, 198), mat=PAINT)
    # Footbridges: the barrel of glass below the pods to the Adams Pavilion, and dark glass links on the upper floors.
    hoops = dict(recess=0.02, bar=0.04, frame=BRONZE, glass=(38, 38, 42), mirror=0.3, blinds=0.0, use=HOSPITAL, level=0.016, cool=0.6, seed=0.302)
    way = [pods[2](-10.5, 10.5), pods[2](-12.6, 12.6), pods[1](12.6, -12.6), pods[1](-12.6, 12.6), pods[0](12.6, -12.6), pods[0](-12.6, 12.6), *S.local([(2540.4, -239.8), (2515.0, -237.1)])]
    tube_walk(b, way, [10.6] * 7 + [11.7], y, hoops)
    for i, k in ((2, 0.1), (2, 0.5), (2, 0.9), (4, 0.1), (4, 0.5), (4, 0.9)):  # floodlights on the side of the steps and the avenue
        t = np.subtract(way[i + 1], way[i])
        D = S.frame(*(np.asarray(way[i]) + k * t + np.asarray(S.origin)), float(np.degrees(np.arctan2(t[1], t[0]))))
        f.box(D.at(0, -1.86, y(8.15)), (0.5, 0.32, 0.12), yaw=D.heading, color=(255, 242, 216), mat=LAMP, light=3.0, prog=WITH_LAMPS)
    W = S.frame(2528.5, -238.55, -6.0)  # posts on both sides of the drive that passes below
    for u, top, tone in ((-8.6, 7.75, (226, 214, 192)), (1.9, 7.3, (150, 152, 142))):
        for v in (-1.15, 1.15):
            p = W(u, v)
            b.tube([up(p, foot(p) - 0.6), up(p, y(top))], 0.3, sides=10, color=tone, mat=PAINT)
        b.tube([W.at(u, -1.15, y(4.6)), W.at(u, 1.15, y(4.6))], 0.2, sides=8, color=tone, mat=PAINT)
    curtain = b.glazing(bay=54.0, storey=3.15, w=54.0, h=3.08, recess=0.03, mull=(1.35, 0), bar=0.05, frame=BRONZE, glass=(30, 34, 44), mirror=0.5, blinds=0.0, use=HOSPITAL, seed=0.485)
    a, c = S.local([(2538.3, -242.5), (2542.1, -225.0)])
    glass_link(b, a, c, 4.8, y, 12.6, (22.6, 21.2), curtain)
    # Hall of dark glass below the bend of the footbridge, beside the stair tower.
    H = S.frame(2547.5, -248.5, 131.3)
    q = H.ring((1.6, -2.6), (8.6, -2.6), (9.8, -1.4), (9.8, 1.6), (8.6, 2.6), (1.6, 2.6))
    low = min(foot(p) for p in q) - 0.1
    front(b, [*q, q[0]], low - 0.9, low, color=BRONZE, mat=PAINT)
    for a, c in zip(q, [*q[1:], q[0]]):
        strip(b, a, c, (low, low), (y(6.82), y(6.82)), curtain, 1.35, rows=2)
    lid(b, q, y(6.82), color=BRONZE, mat=PAINT)
    L = S.frame(2541.2, -228.9, -12.0)
    for u in (-1.9, 1.9):
        p = L(u, 0)
        b.tube([up(p, foot(p) - 0.6), up(p, y(12.6))], 0.42, sides=12, color=(178, 176, 168), mat=PAINT)
    for h in (4.2, 8.4):
        b.tube([L.at(-1.9, 0, y(h)), L.at(1.9, 0, y(h))], 0.3, sides=8, color=(178, 176, 168), mat=PAINT)
    a, c = S.local([(2646.6, -328.2), (2657.8, -331.8)])
    glass_link(b, a, c, 4.7, y, FLOOR, (22.4, 21.6), curtain)
    M = S.frame(2656.2, -331.4, -17.8)
    q = M.rect(-1.7, -2.2, 1.7, 2.2)
    front(b, [*q, q[0]], min(foot(p) for p in q) - 1.5, y(FLOOR), **STONE_TAN)
    covered_walk(S, y, foot)
    rocky(b, STONE_TAN["color"])
    bridge = street_bridge(S, y, foot)
    whole = shapely.union_all([shapely.Polygon(ccw(r)) for r in rings]).buffer(6, join_style="mitre").buffer(-5.8, join_style="mitre").simplify(0.4)
    base = S.local([(2625.9, -287.9), (2539.2, -277.6), (2537.1, -292.3), (2540.8, -292.8), (2538.5, -313.0), (2564.9, -316.4), (2566.5, -319.5), (2594.5, -322.3), (2590.9, -347.3), (2593.5, -347.6), (2589.1, -385.7), (2601.2, -387.1), (2603.0, -372.2), (2606.5, -372.7), (2607.9, -362.2), (2641.7, -367.1), (2648.0, -309.3), (2623.7, -305.9)])
    S.place("mb-regional-one", "Regional One Health", "Three white pods of 1983 on round columns, one of them standing over Jefferson Avenue. The Elvis Presley Memorial Trauma Center is inside.", [tuple(p) for p in np.asarray(whole.exterior.coords)[:-1]], y(-0.5), y(28), also=[base, bridge])


def covered_walk(S, y, foot):
    """Raised walk to the buildings in the south: white roof, dark glass, tan trough, on slim posts above the sloping ground."""
    b = S.main
    p = [np.asarray(q) for q in S.local([(2658.6, -336.0), (2657.2, -345.0), (2655.2, -360.0), (2652.0, -384.0), (2650.4, -400.0)])]
    wall = b.glazing(bay=CORRIDOR, storey=1.7, w=CORRIDOR, h=1.6, recess=0.04, mull=(2.4, 0), bar=0.05, frame=BRONZE, glass=(34, 38, 44), mirror=0.3, blinds=0.0, use=HOSPITAL, level=0.010, seed=0.351)
    for a, c in zip(p, p[1:]):
        t = (c - a) / np.hypot(*(c - a))
        n = out_of(t) * 1.9
        for line in ([a + n, c + n], [c - n, a - n]):
            boards(b, *line, (y(0.7), y(0.7)), (y(1.9), y(1.9)))
            strip(b, *line, (y(1.9), y(1.9)), (y(3.6), y(3.6)), wall, 2.4, storey=1.7)
            front(b, line, y(3.6), y(4.1), color=(228, 226, 220), mat=PAINT)
        q = [a + n, c + n, c - n, a - n]
        b.flat([up(v, y(4.1)) for v in q], [(0, 1, 2, 3)], color=(228, 226, 220), mat=PAINT)
        b.flat([up(v, y(0.7)) for v in q], [(3, 2, 1, 0)], color=(150, 138, 122), mat=PAINT, ao=0.55)
        for k in (0.1, 0.6):
            m = a + (c - a) * k
            for s in (-0.7, 0.7):
                v = m + n * s
                b.box(up(v, (foot(v) - 0.6 + y(0.7)) / 2), (0.4, y(0.7) - foot(v) + 0.6, 0.4), color=(196, 188, 172), mat=CONCRETE)
    for v, d in ((p[0], p[0] - p[1]), (p[-1], p[-1] - p[-2])):
        t = d / np.hypot(*d)
        n = np.array([-t[1], t[0]]) * 1.9
        front(b, [v - n, v + n], y(0.7), y(4.1), **SIDING)
