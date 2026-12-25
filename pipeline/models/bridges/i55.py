"""Memphis & Arkansas Bridge (1949): silver trusses with oval holes in their plates, arched struts over the road, I-55."""
import numpy as np
import shapely
from shapely.geometry import LineString, Polygon, box

from . import lines as L
from . import old
from .kit import *
from .roads import *
from .site import *

A3, T3 = np.array(L.AXIS, float), np.array(L.SIDE, float)
I = L.S["memphis_arkansas"]
P = "silver"
MIDDLE = -82.8  # between the trusses
INSIDE = 8.25  # from there to the inner face of a truss
# Posts of the four expansion joints. Beside them, as beside the piers, two frames stand on the diagonals; lidar shows
# their arched struts at u 156 and 167, 287 and 297, 475 and 486, 664 and 675. No laterals run between the posts.
JOINTS = (161.05, 292.46, 480.84, 670.14)
RISE = 0.8  # an arched strut is so much higher in the middle than at the trusses


def flat(m):
    """Members as u0, v0 from the middle, y0, u1, v1, y1."""
    (a, b), (c, d) = L.to_uv(m[:, :3]), L.to_uv(m[:, 3:])
    return np.stack([a, b - MIDDLE, m[:, 1], c, d - MIDDLE, m[:, 4]], 1)


def survey(name, section=None):
    return np.concatenate([np.array(g["members"], float) for g in I["members"] if g["name"] == name and section in (None, g["section"])])


def near(u, places, reach=1.5):
    return np.abs(np.asarray(u, float)[..., None] - np.asarray(places, float)).min(-1) < reach


def bow(x):
    """How far an arched strut lies below its crown."""
    return RISE * np.abs(np.asarray(x, float) / 8.6) ** 1.9


class Frame:
    """A cross frame in a plane that holds the direction across the bridge: upright, or on a pair of diagonals."""

    def __init__(self, low, high):
        """low, high: (u, y) of two points of the plane in the middle of the bridge."""
        self.low = L.uv(low[0], MIDDLE, low[1])
        self.rise = unit(L.uv(high[0], MIDDLE, high[1]) - self.low)
        self.n = unit(np.cross(self.rise, T3))
        self.top = float(np.dot(L.uv(high[0], MIDDLE, high[1]) - self.low, self.rise))

    def at(self, x, y):
        """Points from metres across and scene height."""
        x, y = np.broadcast_arrays(np.asarray(x, float), np.asarray(y, float))
        return self.low + T3 * x[..., None] + self.rise * ((y - self.low[1]) / self.rise[1])[..., None]


def arch(site, f, crown, depth, run, drop, arms, wide=0.4):
    """An arched strut with its curved knees and the gusset that holds the feet of the arms above. crown: height of its
    middle line there; wide: its flanges, along the bridge; arms: foot (x, y) and head (x, y) of the right one and its depth."""
    s, q = site.steel, site.solid
    x = np.linspace(-1, 1, 9)
    x = np.sign(x) * np.abs(x) ** 0.85 * 8.45
    p = f.at(x, crown - bow(x))
    way = unit(np.diff(p, axis=0))
    # Each piece reaches a little into the next, or the upper flange would gape at every bend
    half = np.arccos(np.clip(np.sum(way[:-1] * way[1:], 1), -1, 1)) / 2
    more = np.r_[0, depth / 2 * np.tan(half) + 0.004, 0][:, None]
    s.bars(p[:-1] - way * more[:-1], p[1:] + way * more[1:], f.n, wide, depth, shape=IBEAM if wide < 0.5 else BOX, pat=(RIVETED, PLAIN, PLAIN), paint=P, cls=BRACE)
    t = np.linspace(0, np.pi / 2, 7)
    edge = lambda x: crown - bow(x) - depth / 2 + 0.03
    for side in (1, -1):
        x = INSIDE - run * (1 - np.cos(t))
        curve, corner = f.at(side * x, edge(x) - drop * (1 - np.sin(t))), f.at(side * INSIDE, edge(INSIDE) + 0.08)
        for e in (1, -1):
            ring_ = np.concatenate([[corner], curve]) + f.n * e * 0.012
            q.raw(ring_, f.n * e, [[0, 0, 9, 9]] * 8, outward_fan(ring_, f.n * e), PLATE, P)
        for i in range(6):
            a, b, w = curve[i], curve[i + 1], f.n * (wide / 2 - 0.01)
            out = np.cross(b - a, w)
            for e in (1, -1):
                k = np.array([a - w, b - w, b + w, a + w])
                q.raw(k, out * e, [[0, 0, 9, 9]] * 4, outward_fan(k, out * e), PLATE, P)
    foot, head, deep = arms
    up = lambda y: (y - foot[1]) / f.rise[1]  # metres in the plane of the frame above the feet of the arms
    way = unit(np.array([head[0] - foot[0], up(head[1])]))
    feet = lambda reach, half: [LineString([(e * foot[0], 0), (e * (foot[0] + way[0] * reach), way[1] * reach)]).buffer(half, cap_style="flat") for e in (1, -1)]
    filled = lambda parts, r: shapely.union_all(parts).buffer(r, quad_segs=5).buffer(-r, quad_segs=5)
    if wide < 0.5:  # it stands on the flange, between the angles of the arms
        floor = up(crown + depth / 2)
        shape = filled(feet(1.25, deep / 2 + 0.02) + [box(-0.86, floor, 0.86, floor + 0.05), box(-0.3, floor, 0.3, 0.2)], 0.42).intersection(box(-2, floor, 2, 3))
        framework(q, f.at(0.0, foot[1]), T3, f.rise, shape, f.n, P, half=0.014, smooth=0.015, rivets=0.95, faces=(1,))
        return
    # In front of both flanges, as deep as the arch and up between the arms
    low = up(crown - depth / 2)
    shape = filled(feet(0.95, deep / 2) + [box(-0.70, low, 0.70, 0.1)], 0.3).intersection(box(-3, low, 3, 3))
    for e in (1, -1):
        framework(q, f.at(0.0, foot[1]) + f.n * e * (wide / 2 + 0.012), T3, f.rise, shape, f.n, P, half=0.012, smooth=0.015, rivets=0.95, faces=(e,))


def portal(site, f, crown, road):
    """The frame at the end of a truss: a box a metre wide cut from thick plates. Between the strut on top and the arch
    four arms make a W; every opening has round corners, and the sides of the arms have oval holes."""
    y = lambda h: (h - f.low[1]) / f.rise[1]
    top, a = f.top, y(crown)
    x = np.linspace(-8.6, 8.6, 25)
    edge = lambda x: a - bow(x) / f.rise[1]
    parts = [box(-8.6, top - 0.26, 8.6, top + 0.40), LineString(np.stack([x, edge(x)], 1)).buffer(0.22, cap_style="flat")]
    t = np.linspace(0, np.pi / 2, 13)
    knee = INSIDE - 2.3 * (1 - np.cos(t))
    knee = np.stack([knee, edge(knee) - 0.2 - 2.0 * (1 - np.sin(t))], 1)
    for e in (1, -1):
        foot, (x0, x1) = (e * 4.2, a + 0.1), sorted((e * INSIDE, e * 8.6))
        parts += [LineString([(e * 8.3, top - 0.1), foot]).buffer(0.27), LineString([(0, top - 0.1), foot]).buffer(0.27)]
        parts += [Polygon([(e * 8.6, edge(INSIDE)), (e * 5.95, edge(5.95)), *((e * u, v) for u, v in knee[::-1]), (e * 8.6, knee[0, 1])]), box(x0, y(road + 2), x1, top)]
    shape = shapely.union_all(parts).buffer(0.32).buffer(-0.32).intersection(box(-INSIDE - 0.02, 0, INSIDE + 0.02, top + 0.4))
    framework(site.solid, f.low, T3, f.rise, shape, f.n, P, half=0.36, smooth=0.008, holes=True)


def sway(site):
    """Everything that ties the two trusses together over the traffic. Heights and places from lidar, looks from photographs:
    laced struts, boxes with oval holes at the piers and joints, slender laced laterals, and the arched struts. Widths along
    the bridge come from how far the lidar points spread, less the blur they show on the slender frames (0.2 m)."""
    s, q = site.steel, site.solid
    k = L.i55()
    ku, _ = L.to_uv(k[:, 0])
    road = lambda u: float(np.interp(u, ku, k[:, 0, 1]))
    ends = [flat(m[None])[0] for m in survey("end_posts")]
    portals = sorted({round(float(m[3] if m[5] > m[2] else m[0]), 0): m for m in ends}.values(), key=lambda m: m[0])
    piers = np.array([106.3, 347.25, 536.5, 725.8])
    tops = np.array([m[3] if m[5] > m[2] else m[0] for m in portals])
    diagonals = flat(survey("diagonals"))
    light = dict(shape=OPEN, pat=(LATTICE, RIVETED, RIVETED), paint=P, cls=BRACE)
    boxed = dict(shape=OPEN, pat=(RIVETED, OVALS, OVALS), period=1.05, paint=P, cls=BRACE)  # hand holes in its covers only
    arm = dict(shape=OPEN, pat=(SLOT, RIVETED, RIVETED), paint=P, cls=BRACE)
    deep = dict(shape=IBEAM, pat=(RIVETED, PLAIN, PLAIN), paint=P, cls=BRACE)

    # Struts between the top chords
    m = survey("top_struts")
    u = flat(m)[:, 0]
    at_joint = near(u, JOINTS) | near(u, [JOINTS[0] + 10.96, *(j - 11.0 for j in JOINTS[1:])])
    tower, beside, at_end = near(u, piers), near(u, piers, 12.5) & ~near(u, piers, 9.0), near(u, tops, 1.0)
    laced = ~(at_joint | tower | beside | at_end)
    lift = lambda rows, dy: rows + np.tile(UP * dy, 2)
    s.bars(*np.split(lift(m[laced], -0.05), 2, 1), A3, 0.9, 0.86, **light)
    s.bars(*np.split(lift(m[tower], -0.19), 2, 1), A3, 1.05, 0.82, shape=BOX, pat=(RIVETED,) * 3, paint=P, cls=BRACE)
    s.bars(*np.split(m[at_end], 2, 1), A3, 0.3, 0.4, paint=P, cls=BRACE)
    old.horizontal(q, lift(m[laced], -0.06), [[-0.9, 0], [-0.4, 0.7], [0.4, 0.7], [0.9, 0]], 0.36, 0.0, P)
    for a in m[laced]:  # where the laterals of the next panel meet the strut
        c = (a[:3] + a[3:]) / 2 - UP * 0.05
        for e in (1, -1):
            plate(q, c + A3 * e * 0.45, T3, UP, (1.35, 0.84), PLATE, P, A3 * e, thick=0.012, cut=0.02)
    laterals = lift(survey("top_laterals"), 0.28)
    s.bars(*np.split(laterals, 2, 1), UP, 0.3, 0.46, shape=OPEN, pat=(ZIGZAG, RIVETED, RIVETED), period=0.42, paint=P, cls=BRACE)

    lids = {tuple(np.round(row, 2)): (row, 0.02, 0.72) for row in m[at_joint]} | {tuple(np.round(row, 2)): (row, 0.08, 0.86) for row in m[beside]}

    # Upright frames at every other post
    m = flat(survey("sway_frames"))
    upright = np.unique(np.round(m[(np.abs(m[:, 0] - m[:, 3]) < 0.5) & ~near(m[:, 0], piers), 0], 1))
    for u0 in upright:
        y1 = m[near(m[:, 0], [u0], 0.6), 2].max()
        f, crown = Frame((u0, road(u0)), (u0, y1)), road(u0) + 6.94
        foot, head = (0.18, crown + 0.36), (8.3, y1 - 0.55)
        arch(site, f, crown, 0.42, 1.85, 0.84, (foot, head, 0.36))
        for e in (1, -1):
            s.bars([f.at(e * foot[0], foot[1])], [f.at(e * head[0], head[1])], f.n, 0.3, 0.36, **arm)
    # Frames on the diagonals beside piers and joints
    leaning = []
    for c in piers:
        leaning += [((c, None), (c + e * 10.95, None)) for e in (-1, 1)]
    leaning += [((JOINTS[0] - 10.96, None), (JOINTS[0], None)), ((JOINTS[0], None), (JOINTS[0] + 10.96, None))]
    for j in JOINTS[1:]:
        leaning += [((j, None), (j - 11.0, None)), ((j + 11.0, None), (j, None))]
    for (lo, _), (hi, _) in leaning:
        d = next(d for d in diagonals if d[1] > 0 and any(abs(a - lo) < 1.2 and abs(b - hi) < 1.2 and y < z for a, y, b, z in ((d[0], d[2], d[3], d[5]), (d[3], d[5], d[0], d[2]))))
        a, b = ((d[0], d[2]), (d[3], d[5])) if d[2] < d[5] else ((d[3], d[5]), (d[0], d[2]))
        f = Frame(a, b)
        base = road(a[0] + (b[0] - a[0]) * 0.5)
        crown = base + 7.18
        for row, dy, deep_ in lids.values():  # the strut between the heads of the two diagonals
            if abs(L.to_uv(row[None, :3])[0][0] - b[0]) < 1.0:
                s.bars(*np.split(lift(row[None], dy), 2, 1), f.n, 0.95, deep_, **boxed)
        # Above it a V up to the strut on top; beside the towers there is one more strut and one more V
        stages = [crown + 0.35, base + 14.75, b[1]] if near(b[0], piers, 12.0) else [crown + 0.35, b[1]]
        for i, (y0, y1) in enumerate(zip(stages[:-1], stages[1:])):
            foot, head = (0.4, y0 + 0.3), (8.3, y1 - 0.5)
            if not i:
                arch(site, f, crown, 0.7, 2.1, 1.25, (foot, head, 0.78), 0.72)
            for e in (1, -1):
                s.bars([f.at(e * foot[0], foot[1])], [f.at(e * head[0], head[1])], f.n, 0.7, 0.78, **deep)
            if i:
                s.bars([f.at(-8.5, y0)], [f.at(8.5, y0)], f.n, 0.82, 0.85, **boxed)
    # The towers over the piers: three storeys
    for c in piers:
        base = road(c)
        y = [base + 7.05, base + 13.6, base + 20.4, m[near(m[:, 0], [c], 0.5), 2].max()]
        f = Frame((c, base), (c, y[-1]))
        for i in range(3):
            foot, head = (0.4, y[i] + 0.55), (8.3, y[i + 1] - 0.55)
            if not i:
                arch(site, f, y[0], 0.7, 1.6, 1.0, (foot, head, 0.5), 0.95)
            for e in (1, -1):
                s.bars([f.at(e * foot[0], foot[1])], [f.at(e * head[0], head[1])], f.n, 0.8, 0.5, **deep)
            if i:
                s.bars([f.at(-8.5, y[i])], [f.at(8.5, y[i])], f.n, 0.95, 0.85, **boxed)
                ways = [(f.at(e * head[0], head[1]) - f.at(e * foot[0], foot[1]), 0.25, 9.0) for e in (1, -1)]
                gusset(q, f.at(0.0, y[i] + 0.3), T3, f.rise, [*ways, (T3, 0.3, 9.0), (-T3, 0.3, 9.0)], P, reach=1.15, hollow=0.3, planes=(0.487, -0.487))
    # Portals; the thin bars inside the plates stand for them from afar
    for d in portals:
        a, b = ((d[0], d[2]), (d[3], d[5])) if d[2] < d[5] else ((d[3], d[5]), (d[0], d[2]))
        f = Frame(a, b)
        crown = road((a[0] + b[0]) / 2) + 7.32
        portal(site, f, crown, road(a[0]))
        x = np.linspace(-8.4, 8.4, 5)
        p = f.at(x, crown - bow(x))
        s.bars(p[:-1], p[1:], f.n, 0.3, 0.3, paint=P, cls=BRACE)
        for e in (1, -1):
            for x0 in (0.0, 8.3):
                s.bars([f.at(e * x0, b[1] - 0.1)], [f.at(e * 4.2, crown + 0.1)], f.n, 0.3, 0.36, paint=P, cls=BRACE)
        if a[0] < 0:  # a camera of the highway department over the first arch
            n = f.n if np.dot(f.n, A3) < 0 else -f.n
            c = f.at(-0.6, crown + 0.1) + n * 0.44
            x = np.linspace(-8.2, -0.6, 7)
            p = f.at(x, crown + 0.24 - bow(x)) + n * 0.42
            s.bars(p[:-1], p[1:], UP, 0.05, 0.05, shape=ROUND, paint="galvanised", cls=CLOSE)
            s.bars([c + UP * 0.2], [c - UP * 0.75], n, 0.05, 0.05, shape=ROUND, paint="galvanised", cls=CLOSE)
            s.bars([c - UP * 0.72], [c - UP * 1.0], n, 0.24, 0.24, shape=ROUND, paint="mast_white", cls=CLOSE)
            s.bars([c - UP * 1.0], [c - UP * 1.12], n, 0.17, 0.17, shape=ROUND, paint="signal_black", cls=CLOSE)
    return upright, leaning, piers


def cut(g, road):
    """Splits members at the underside of the slab: what hangs below it sees far less of the sky."""
    m = np.array(g["members"], float)
    down = m[:, 4] < m[:, 1]
    m[down] = m[down][:, [3, 4, 5, 0, 1, 2]]
    at = road(L.to_uv(m[:, :3])[0]) - 0.35
    k = (m[:, 1] < at - 0.5) & (m[:, 4] > at + 0.5)
    t = ((at - m[:, 1]) / np.where(k, m[:, 4] - m[:, 1], 1.0))[:, None]
    mid = m[:, :3] + (m[:, 3:] - m[:, :3]) * t
    over = np.where(k[:, None], np.c_[mid, m[:, 3:]], m)
    return [{**g, "members": over}, {**g, "name": g["name"] + "_foot", "members": np.c_[m[:, :3], mid][k]}]


def floor(site, k, drop):
    """What carries the road, from a photograph taken on the river in 2023: floor beams that fill the room between the slab
    and the lower chord, stringers, brackets outside for the sidewalks, and between the chords bracing like a row of Ks.
    Its half toward the river mouth catches the light of the water there; the other half lies in the dark, and that the
    spans outside the picture are braced alike is assumed."""
    s, q = site.steel, site.solid
    u = np.sort(flat(survey("floorbeams"))[:, 0])
    ku, _ = L.to_uv(k[:, 0])
    y = np.interp(u, ku, k[:, 0, 1])
    at = lambda i, x, h, du=0.0: L.uv(u[i] + du, MIDDLE + x, y[i] + h)
    every = np.arange(len(u))
    a, b = every[:-1][np.diff(u) < 14], every[1:][np.diff(u) < 14]  # a panel runs from beam a to beam b, toward Arkansas
    dark = dict(paint="floor_steel", under=True)
    s.bars(at(every, -INSIDE, -1.42), at(every, INSIDE, -1.42), A3, 0.42, 1.94, shape=IBEAM, pat=(WEB, PLAIN, PLAIN), period=1.15, cls=BRACE, **dark)
    run = np.split(every, np.flatnonzero(np.diff(u) >= 14) + 1)
    two = [(i, min(i + 2, r[-1])) for r in run for i in r[:-1:2]]  # they pass over the beams, so a piece may span two panels
    c, d = np.array(two).T
    for x in np.linspace(-7.6, 7.6, 9):
        s.bars(at(c, x, -0.58), at(d, x, -0.58), T3, 0.25, 0.6, shape=IBEAM, cls=MINOR, **dark)
    for side in (1, -1):
        s.bars(at(b, side * 0.6, -2.24), at(a, side * 7.75, -2.24, 0.55), UP, 0.3, 0.32, paint="brace_brown", cls=MINOR, under=True)
        # Level plates hold them at the chord and at the middle of the beam
        for i in a:
            ring_ = [at(i, side * x, -2.41, du) for x, du in ((8.3, -0.75), (8.3, 1.0), (7.75, 1.0), (7.35, 0.75), (7.35, -0.5), (7.75, -0.75))]
            q.raw(ring_, -UP, [[p, r, 0.88, 0.48] for p, r in ((-0.8, 0.4), (0.8, 0.4), (0.8, -0.1), (0.6, -0.4), (-0.6, -0.4), (-0.8, -0.1))], outward_fan(np.array(ring_), -UP), PLATE, "floor_steel")
        for i in every:
            # Brackets: a plate from the truss to the channel at the edge of the sidewalk, its lower side sloping
            ring_ = [at(i, side * x, h + drop) for x, h in ((8.9, -0.06), (10.42, -0.06), (10.42, -0.42), (8.9, -1.56 - drop))]
            q.raw(ring_, A3, [[p, r, 0.76, 0.75] for p, r in ((-0.7, 0.7), (0.7, 0.7), (0.7, 0.3), (-0.7, -0.7))], outward_fan(np.array(ring_), A3), PLATE, "floor_steel")
        s.bars(at(every, side * 10.42, -0.42 + drop), at(every, side * 8.9, -1.56), A3, 0.3, 0.04, paint=P, cls=FINE, under=True)
        s.bars(at(c, side * 9.7, -0.24 + drop), at(d, side * 9.7, -0.24 + drop), T3, 0.2, 0.36, shape=IBEAM, cls=FINE, **dark)
        # Two pipes run along the middle, through a sleeve in every beam
        s.bars(at(c, 0.45 + side * 0.14, -1.5), at(d, 0.45 + side * 0.14, -1.5), UP, 0.16, 0.16, shape=ROUND, cls=FINE, **dark)
    for i in b:
        ring_ = [at(i, x, -2.41, du) for x, du in ((-1.1, 0.0), (1.1, 0.0), (0.9, -0.55), (-0.9, -0.55))]
        q.raw(ring_, -UP, [[p, r, 1.1, 0.3] for p, r in ((-1.0, 0.25), (1.0, 0.25), (0.8, -0.25), (-0.8, -0.25))], outward_fan(np.array(ring_), -UP), PLATE, "floor_steel")
    s.bars(at(b, 0.45, -1.5, -0.25), at(b, 0.45, -1.5, 0.25), UP, 0.56, 0.56, shape=ROUND, cls=CLOSE, **dark)


def arkansas(site):
    s, q, lay = site.steel, site.solid, site.layouts
    upright, leaning, piers = sway(site)
    # Covers of chords and diagonals are cut out in long ovals, a hole for every face width or so. The posts that carry
    # the frames are plain.
    plain = dict(shape=OPEN, pat=(RIVETED,) * 3, paint=P, cls=MAIN)
    chord = dict(shape=OPEN, pat=(RIVETED, OVALS, OVALS), paint=P, cls=MAIN, period=0.7)
    holes = dict(chord, period=0.92)
    table = {
        "top_chord": chord, "bottom_chord": chord, "end_posts": dict(plain, pat=(RIVETED, RIVETED, OVALS), period=0.95), "diagonals": holes, "verticals": holes, "posts": plain,
        "pier_posts": dict(plain, shape=BOX),
        "deck_truss_spans": dict(plain, shape=BOX), "approach_girders": dict(shape=IBEAM, pat=(WEB, PLAIN, PLAIN), paint=P, cls=MAIN, period=1.8),
    }
    ends = flat(survey("end_posts"))
    bearing = [*upright, JOINTS[0] + 10.96, *(j - 11.0 for j in JOINTS[1:]), *np.where(ends[:, 5] > ends[:, 2], ends[:, 3], ends[:, 0])]
    groups_ = []
    for g in I["members"]:
        if g["name"] in ("top_struts", "arched_struts", "sway_frames", "frame_struts", "pier_struts", "top_laterals", "floorbeams"):
            continue
        if g["name"] == "verticals":
            m = np.array(g["members"], float)
            k = near(flat(m)[:, 0], bearing)
            groups_ += [{**g, "members": m[~k]}, {**g, "name": "posts", "members": m[k]}]
        else:
            groups_.append(g)
    line_ = L.i55()[:, 0]
    road = lambda x: np.interp(x, L.to_uv(line_)[0], line_[:, 1])
    groups_ = [h for g in groups_ for h in (cut(g, road) if g["name"] in ("verticals", "posts", "diagonals", "pier_posts", "end_posts") else [g])]
    for name in ("verticals", "posts", "diagonals", "pier_posts", "end_posts"):
        table[name + "_foot"] = dict(table[name], pat=(RIVETED,) * 3, cls=MINOR)
    # Below the road lie the inner girders of the approach and the feet of the posts, between walkway and chord
    inner = lambda name, mid: name.endswith("_foot") | ((name == "approach_girders") & (np.abs(L.to_uv(mid)[1] - MIDDLE) < 5.0))
    groups(site, {**I, "members": groups_}, table, {"t": T3, "x": A3, "h": UP}, under=inner)
    # Gussets where diagonals meet the chords. They stand between the plates of the chord and the faces of the diagonals, so
    # nothing shows beyond the outer edge of a chord
    main = [g for g in I["members"] if g["name"] in ("top_chord", "bottom_chord", "end_posts", "diagonals", "verticals", "pier_posts")]
    m = np.concatenate([np.array(g["members"], float) for g in main])
    deep = np.concatenate([np.full(len(g["members"]), I["sections"][g["section"]]["d"]) for g in main])
    leans = np.concatenate([np.array(g["members"], float) for g in main if g["name"] in ("diagonals", "end_posts", "pier_posts")])
    for p, stubs in meeting(joints(leans[:, :3], leans[:, 3:]), m[:, :3], m[:, 3:], deep):
        gusset(q, p, A3, UP, stubs, P, reach=1.45, hollow=0.35, planes=(0.352, -0.352))
    # Deck: 52 feet of road between curbs, sidewalks nobody walks on, a tall median barrier
    whole = L.i55()
    u, _ = L.to_uv(whole[:, 0])
    ground = L.resample(whole[u < -3.9], 4.0)
    # Straight on the trusses, curved in Arkansas: that is where it needs more pieces
    k = whole[u > -4.1]
    s0 = L.along(k)
    bend = float(np.interp(850, u[u > -4.1], s0))
    k = L.resample(k, at=np.r_[np.linspace(0, bend, 77)[:-1], np.linspace(bend, s0[-1], int((s0[-1] - bend) / 5.6) + 1)])
    mark = lambda r, o, kind: (r, o, 0.12, kind, *ALL)
    line = lay.add([mark(C, 0.55, YELLOW), mark(C, 3.75, DASHED), mark(R, 0.35, WHITE), mark(C, -0.55, YELLOW), mark(C, -3.75, DASHED), mark(LEFT, 0.35, WHITE)], OLD, (C, 0.55, 3.35, 2))
    wide = lay.add([mark(C, 0.55, YELLOW), mark(C, 3.75, DASHED), mark(C, 7.35, WHITE), mark(C, -0.55, YELLOW), mark(C, -3.75, DASHED), mark(C, -7.65, WHITE)], OLD, (C, 0.55, 3.35, 2))
    deck(q, ground, wide, surface=ASPHALT, slab=0.3)
    c, r, l = k[:, 0], k[:, 1], k[:, 2]
    deck(q, k, line, surface=ASPHALT, sides=(False, False), slab=0.3)
    # the centre line of this loft lies midway between the trusses; the barrier stands on it
    barrier(q, np.concatenate([ground[:-1, 0], c]), height=1.3, width=0.85, mat=CONCRETE)
    rt = L.right_of(L.directions(c))
    wr = float(np.linalg.norm((r - c)[0, [0, 2]]))
    wl = float(np.linalg.norm((c - l)[0, [0, 2]]))
    # Curb and sidewalk; along its edge a channel of steel carries a narrow ledge of concrete with the railing
    right = [[wr, 0.0], [wr + 0.02, 0.08], [wr + 0.17, 0.33], [wr + 0.22, 0.82], [wr + 0.38, 0.82], [wr + 0.38, 0.2], [wr + 2.55, 0.2], [wr + 2.55, 0.32], [wr + 2.8, 0.32], [wr + 2.8, 0.17], [wr + 2.74, 0.17], [wr + 2.74, -0.42], [wr + 2.62, -0.42], [wr + 2.62, -0.06], [wr + 0.2, -0.06], [wr + 0.2, -0.45]]
    left = [[-a - (wl - wr), b] for a, b in right[::-1]]
    drop = r[:, 1] - c[:, 1]
    # The curbs are washed by traffic; what lies behind them has not been swept for decades
    dirt = [*["deck_concrete"] * 4, *["sidewalk_old"] * 4, "deck_edge", "deck_edge", "edge_steel", "edge_steel", "floor_steel", "slab_under", "slab_under"]
    mats = [CONCRETE] * 10 + [PAINTED] * 3 + [CONCRETE] * 2
    for prof, colours, what in ((right, dirt, mats), (left, dirt[::-1], mats[::-1])):
        pr = np.broadcast_to(np.array(prof, float), (len(c), len(prof), 2)).copy()
        pr[..., 1] += drop[:, None]
        q.sweep(c, rt, pr, what, colours)
    q.sweep(c, rt, [[wr + 0.2, -0.45], [-wl - 0.2, -0.45]], CONCRETE, "slab_under")
    long = np.r_[np.arange(0, 76, 2), np.arange(76, len(c))]  # on the straight half every second station will do
    for side, w in ((1, wr + 2.68), (-1, wl + 2.68)):
        # Railing: a pipe as thick as an arm on posts, below it pickets between two thinner ones
        p = (c + rt * side * w + UP * (drop[:, None] + 0.32))[long]
        s.bars(p[:-1] + UP * 0.41, p[1:] + UP * 0.41, rt[long][:-1], 0.04, 0.66, shape=SCREEN, pat=(PICKETS,) * 3, period=0.14, paint="railing_old", cls=BRACE)
        s.bars(p[:-1] + UP * 0.88, p[1:] + UP * 0.88, UP, 0.14, 0.14, shape=ROUND, paint="railing_old", cls=MINOR)
        z = L.resample(np.stack([p, rt[long]], 1), 2.15)
        s.bars(z[:, 0], z[:, 0] + UP * 0.86, z[:, 1], 0.10, 0.17, paint="railing_old", cls=FINE)
    floor(site, k, float(drop[0]))
    # East abutment: a wall below the end of the trusses and two curved wings with parapets that end in square posts
    e = I["east_abutment"]
    w = L.uv(e["face_u"] - 1.0, -82.8, 0)
    block(q, w[0], w[2], 29.5, c[0, 1] - 0.45, 1.0, 10.9, "cap_concrete", ax=(A3[0], A3[2]))
    for wing in e["wing_edges"]:
        p = np.array(wing, float)
        z = L.resample(np.stack([p, p], 1), 1.2)[:, 0]
        n = L.right_of(L.directions(z))
        low = min(sample_ground(site.ground, x[0], x[2]) for x in z) - 1.5 - p[0, 1]
        q.sweep(z, n, [[-0.18, low], [-0.18, e["parapet_height_m"]], [0.18, e["parapet_height_m"]], [0.18, low]], CONCRETE, "cap_concrete", caps=True)
        x = z[0] if np.linalg.norm(z[0] - w * [1, 0, 1]) > np.linalg.norm(z[-1] - w * [1, 0, 1]) else z[-1]
        block(q, x[0], x[2], x[1] + low, x[1] + e["parapet_height_m"] + 0.18, 0.32, 0.32, "cap_concrete", ax=(A3[0], A3[2]), chamfer=0.04)
    uu, _ = L.to_uv(c)
    for i, p in enumerate(I["piers"]):
        old.stone_pier(site, p, "i55")
        u = float(L.to_uv(np.array([[p["X"], 0, p["Z"]]]))[0][0])
        low = float(np.interp(u, uu, c[:, 1])) - 2.45  # the lower side of the chord
        for v in (-91.42, -74.18):
            # Two trusses end on each of the last piers, side by side
            for e in ((0.0,) if i < 4 else (-0.78, 0.78)):
                old.shoe(site, u + e, v, p["sections"][-1]["y1"], low, (2.1, 1.7) if i < 4 else (1.35, 1.6), (1.2, 1.1) if i < 4 else (0.8, 1.0), ribs=4, paint="silver_shoe")
    for b in I["approach"]["bents"]:
        bent_parts(site, b, "cap_concrete", -A3)
        cyl = [p for p in b["parts"] if p["type"] == "cylinder"]
        if len(cyl) == 2:  # cap beam across the columns
            a, z = (np.array([p["X"], 0, p["Z"]]) for p in cyl)
            m, f = (a + z) / 2, unit(z - a)
            block(q, m[0], m[2], cyl[0]["y1"] - 0.2, cyl[0]["y1"] + 1.0, np.linalg.norm(z - a) / 2 + 1.7, 0.8, "cap_concrete", ax=(f[0], f[2]))
    # Lamps on the Arkansas approach only; spacing estimated
    for i, x in enumerate(np.arange(1235, 1560, 42)):
        j = int(np.argmin(np.abs(uu - x)))
        side = 1 if i % 2 else -1
        w = wr if side > 0 else wl
        foot = c[j] + rt[j] * side * (w + 0.35) + UP * 0.5
        head = c[j] + rt[j] * side * (w - 2.4) + UP * 10.2
        lamp_post(s, q, foot, head, lamps=site.lamps, candela=3800.0, cls=BRACE)
        site.light("road", head - UP * 0.1)
    # The sign of the state hangs from an arch a hundred metres past the state line, over the lane to Arkansas. The camera
    # of a photograph of 2023 taken from the road puts it there, and the lidar surveys show its upper edge.
    y = float(np.interp(446.8, uu, c[:, 1]))
    site.signs.append(["arkansas_blue", L.uv(446.72, -81.2, y + 5.12).tolist(), (T3 * 5.15).tolist(), [0, 3.68, 0]])
    for x in (-80.4, -78.6, -76.8):
        s.bars([L.uv(446.85, x, y + 5.2)], [L.uv(446.85, x, y + 8.7)], A3, 0.06, 0.09, paint="galvanised", cls=CLOSE)
    # A photograph taken by day shows the red lamp of the third pier under the edge of the sidewalk, 2.9 m below the road.
    # The survey, working from a photograph by night, had it as much too low, and so probably the green ones
    for u in piers:
        for v in (-72.1, -93.5):
            y = float(np.interp(u, uu, c[:, 1]))
            s.bars([L.uv(u, v, y - 0.4)], [L.uv(u, v, y - 2.7)], A3, 0.06, 0.06, shape=ROUND, paint="galvanised", cls=CLOSE)
            s.bars([L.uv(u, v, y - 2.7)], [L.uv(u, v, y - 3.05)], A3, 0.22, 0.22, shape=ROUND, paint="signal_black", cls=CLOSE)
            site.light("red", L.uv(u, v, y - 2.9), 0, 1)
    for x in I["lights"]["navigation"]["green"]:
        s.bars([np.array(x) + UP * 3.9], [np.array(x) + UP * 3.1], A3, 0.06, 0.06, shape=ROUND, paint="galvanised", cls=CLOSE)
        s.bars([np.array(x) + UP * 3.1], [np.array(x) + UP * 2.75], A3, 0.22, 0.22, shape=ROUND, paint="signal_black", cls=CLOSE)
        site.light("green", np.array(x) + UP * 2.9, 0, 1)


def build(site):
    site.steel.zone(L.uv(0, MIDDLE, 0), A3, T3, "arkansas", ROAD_CHANNEL)
    site.solid.channel = ROAD_CHANNEL
    arkansas(site)
