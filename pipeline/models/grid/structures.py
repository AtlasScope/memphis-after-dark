"""Everything that holds a wire up, described as straight bars.

A structure is a list of bars (a lattice member, a pole, an insulator string) and a list of places where wires are held.
Coordinates are metres: x across the line, y up from the foot, z along the line. Real towers come in one head and many leg
lengths, so what lies below the `waist` stretches with the measured height and everything above keeps its size.

The sizes of the high voltage kinds were read from the lidar surveys: the points of twenty to four hundred supports of one
kind laid over each other show every arm, belt and wire to about 0.2 m. How many of them stand behind each kind is said
where it is described. Bar sizes and the finer bracing are typical.
"""
from dataclasses import dataclass, field

import numpy as np

# What a bar is made of; the same numbers stand in src/render/chunks/wire_table.glsl
STEEL, RUST, WOOD, STRING, POLE, CONCRETE, TIN, BUS, HANGER, MESH, LACE = range(11)
ROUND, ANGLE = 0, 16  # added to the material: a round bar or a square one
# Which distance a bar is for; BOTH is drawn near and far
MAIN, BRACE, FINE, FAR, BOTH = range(5)
# What hangs there
PHASE, SHIELD, NEUTRAL, CABLE = range(4)


@dataclass
class Structure:
    name: str
    height: float
    waist: float = 0.0
    foot: float = 1.0  # half width of the body on the ground and at the waist
    neck: float = 1.0
    bars: list = field(default_factory=list)
    holds: list = field(default_factory=list)

    def bar(self, a, b, r, r1=None, kind=STEEL | ANGLE, level=BRACE, dense=1.0):
        if level == FAR:
            kind &= 15  # a stand-in is as wide as what it stands for
        self.bars.append((*a, r, *b, r if r1 is None else r1, kind, level, dense))
        return self

    def hold(self, x, y, string=0.0, kind=PHASE, z=0.0):
        """A place for a wire: the point on the arm; a string of insulators of this length hangs below it."""
        self.holds.append((x, y, z, string, kind))
        return self


def lerp(a, b, t):
    return a + (b - a) * t


def corner(w, d, y, k):
    """Corner k of a rectangular section: 0..3 counted round."""
    return ((-w, w, w, -w)[k], y, (-d, -d, d, d)[k])


def panels(top, foot, neck, ratio=1.15, least=5):
    """Heights at which a tapering body is divided so that all its panels have about the same shape."""
    ys, y = [0.0], 0.0
    while y < top and len(ys) < 30:
        y += ratio * 2 * lerp(foot, neck, y / top)
        ys.append(y)
    n = max(len(ys) - 1, least)
    ys = np.interp(np.linspace(0, len(ys) - 1, n + 1), range(len(ys)), ys)
    return list(ys * top / ys[-1])


def cage(s, levels, leg=0.075, brace=0.035, cross=True):
    """A square tower body: (height, half width, half depth) from the ground up, a panel of bracing between each two.

    From afar the legs stay and the bracing becomes a veil that hides exactly as much as the bars it stands for."""
    veil = []
    for i, ((y0, w0, d0), (y1, w1, d1)) in enumerate(zip(levels, levels[1:])):
        thick = leg * (1.0 - 0.45 * y0 / max(s.height, 1))
        first = len(s.bars)
        for k in range(4):
            a, b = corner(w0, d0, y0, k), corner(w1, d1, y1, k)
            s.bar(a, b, thick, level=MAIN)
            c, d = corner(w0, d0, y0, (k + 1) % 4), corner(w1, d1, y1, (k + 1) % 4)
            if i == 0 and s.waist > 0:
                # The lowest panel stands open: two long struts meet in the middle of a belt
                m = tuple((np.array(b) + np.array(d)) / 2)
                s.bar(a, m, brace * 1.2).bar(c, m, brace * 1.2).bar(b, d, brace * 1.2)
                for p, q in ((a, b), (c, d)):
                    h = tuple(lerp(np.array(p), np.array(q), 0.5))
                    s.bar(h, tuple(lerp(np.array(p), np.array(m), 0.52)), brace * 0.7, level=FINE)
                    s.bar(q, tuple(lerp(np.array(p), np.array(m), 0.52)), brace * 0.7, level=FINE)
            elif cross:
                s.bar(a, d, brace).bar(c, b, brace)
                if w0 > 1.6:
                    s.bar(tuple(lerp(np.array(a), np.array(b), 0.5)), tuple(lerp(np.array(c), np.array(d), 0.5)), brace * 0.7, level=FINE)
            else:
                s.bar(a, d, brace)
            if i % 2 == 1 or i == len(levels) - 2:
                s.bar(b, d, brace, level=BRACE)
        steel = sum(2.2 * b[3] * np.hypot(b[4] - b[0], b[5] - b[1]) for b in s.bars[first:] if b[9] != MAIN)
        veil.append((y0, w0, y1, w1, steel))
    bend = [i for i, l in enumerate(levels) if abs(l[0] - s.waist) < 0.02] or [len(levels) - 1]
    knots = sorted({0, bend[0], len(levels) - 1})
    for a, b in zip(knots, knots[1:]):
        for k in range(4):
            thick = [leg * (1.0 - 0.45 * levels[i][0] / max(s.height, 1)) for i in (a, b)]
            s.bar(corner(levels[a][1], levels[a][2], levels[a][0], k), corner(levels[b][1], levels[b][2], levels[b][0], k), *thick, level=FAR)
        cut = [a, (a + b) // 2, b] if b - a > 3 else [a, b]
        for i, j in zip(cut, cut[1:]):
            part = veil[i:j]
            area = sum((w0 + w1) * (y1 - y0) for y0, w0, y1, w1, _ in part)
            s.bar((0, part[0][0], 0), (0, part[-1][2], 0), part[0][1], part[-1][3], level=FAR, dense=min(0.8, sum(q[4] for q in part) / area))
    return s


def arm(s, x, y, half, depth, rise, tip=0.12, chord=0.045, lace=0.026, n=3, below=False, drop=0.0, knee=None):
    """A pointed lattice arm on both or one side: two level chords that meet at the tip, two struts from above (or below).
    drop: how much lower than its roots the tip lies. knee: (across, up) where the struts bend on their way to the body."""
    for side in (-1, 1) if np.isscalar(x) else x[1]:
        reach = x if np.isscalar(x) else x[0]
        end = (side * reach, y - drop, 0)
        roots = [(side * half, y, z) for z in (-depth, depth)]
        tops = [(side * half * 0.96, y + (-rise if below else rise), z) for z in (-depth, depth)]
        for r, t in zip(roots, tops):
            s.bar(r, (end[0], end[1], np.sign(r[2]) * tip * 0.5), chord, level=MAIN)
            if not knee:
                s.bar(t, (end[0], end[1], np.sign(r[2]) * tip * 0.5), chord, level=MAIN)
                continue
            k = (side * knee[0], y + knee[1], r[2] * lerp(1.0, tip * 0.5 / depth, (knee[0] - half) / (reach - half)))
            s.bar(t, k, chord, level=MAIN).bar(k, (end[0], end[1], np.sign(r[2]) * tip * 0.5), chord, level=MAIN)
            s.bar(k, (k[0], y, k[2]), lace, level=BRACE).bar(k, (side * lerp(half, knee[0], 0.45), y, r[2] * 0.85), lace, level=FINE)
            s.bar(k, (side * lerp(knee[0], reach, 0.45), y, k[2] * 0.6), lace, level=FINE)
        for i in range(1, n + 1) if not knee else ():
            f0, f1 = (i - 1) / n, i / n
            for j, (r, t) in enumerate(zip(roots, tops)):
                e = np.array(end)
                p, q = lerp(np.array(r), e, f0), lerp(np.array(t), e, f0)
                q1 = lerp(np.array(t), e, f1)
                if i < n:
                    s.bar(tuple(p), tuple(q1), lace, level=FINE)
                    s.bar(tuple(lerp(np.array(r), e, f1)), tuple(q1), lace, level=FINE)
            a, b = lerp(np.array(roots[0]), np.array(end), f0), lerp(np.array(roots[1]), np.array(end), f1)
            if i < n:
                s.bar(tuple(a), tuple(b), lace, level=FINE)
        s.bar((side * half, y + (-rise if below else rise) * 0.5, 0), end, abs(rise) * 0.5, 0.05, level=FAR, dense=0.5)
    return s


def strings(s, length, kinds=(PHASE,)):
    """Insulators below every hold that has them. Towers that take the pull of the line have theirs in the line instead."""
    for x, y, z, n, k in s.holds:
        if n > 0:
            s.bar((x, y - 0.18, z), (x, y - n + 0.1, z), 0.115, kind=HANGER, level=BRACE)
    return s


def hammer(s, reach, top, half, deep):
    """The head that carries the two shield wires: one ridge across the line, struts to it from the corners of the body."""
    y = top - deep
    s.bar((-reach, top, 0), (reach, top, 0), 0.055, level=MAIN)
    for side in (-1, 1):
        for z in (-half, half):
            root, tip = np.array((side * half, y, z)), np.array((side * reach * 0.9, top - 0.06, 0))
            s.bar(tuple(root), tuple(tip), 0.05, level=MAIN).bar(tuple(root), (side * half * 0.95, top, 0), 0.04, level=MAIN)
            for f, g in ((0.3, 0.2), (0.3, 0.52), (0.62, 0.52), (0.62, 0.8)):
                s.bar(tuple(lerp(root, tip, f)), (side * lerp(half, reach * 0.9, g), top, 0), 0.026, level=FINE)
        s.bar((side * half, y, -half), (side * half, y, half), 0.04)
        s.bar((side * half * 0.5, top - deep * 0.5, 0), (side * reach, top - 0.05, 0), deep * 0.5, 0.05, level=FAR, dense=0.42)
        s.hold(side * reach, top, 0.0, SHIELD)
    for z in (-half, half):
        s.bar((-half, y, z), (half, y, z), 0.045, level=MAIN)
    return s


def double(name="double", top=36.5, arms=((4.15, 4.5), (4.95, 8.9), (4.15, 13.05)), cap=4.9, head=1.9, foot=4.1, neck=1.05, string=2.35, rise=0.55, leg=0.075, brace=0.035, knee=None):
    """161 kV, two circuits, three levels: the commonest tower of the city, read from 422 of them. Its arms are thin and
    flat; those of the towers for bends are deeper."""
    low = top - arms[-1][1]
    s = Structure(name, top, waist=low - 1.2, foot=foot, neck=neck)
    w, y = s.waist, top - head
    levels = [(v, lerp(foot, neck, v / w), lerp(foot, neck, v / w)) for v in panels(w, foot, neck, 0.85)]
    d0, d1, d2 = (top - d for _, d in arms)
    levels += [(v, neck * 0.97, neck * 0.97) for v in (low, (low + d1) / 2, d1, (d1 + d0) / 2, d0, y)]
    cage(s, levels, leg, brace)
    for x, d in arms:
        arm(s, x, top - d, neck, neck, rise, knee=knee)
    hammer(s, cap, top, neck, head)
    for side in (-1, 1):
        for x, d in arms:
            s.hold(side * x, top - d, string)
    return strings(s, string)


def waisted(name="waist", top=26.0, string=2.35):
    """161 kV, one circuit: a slim body that opens into a window for the middle wire, a level beam and two horns that lean
    outwards. Read from 84 of them."""
    s = Structure(name, top, waist=top - 18.6, foot=3.2 + 0.13 * (top - 18.6), neck=3.2)
    w = s.waist
    levels = [(v, lerp(s.foot, s.neck, v / w), lerp(s.foot, s.neck, v / w)) for v in panels(w, s.foot, s.neck, 0.8, 2)]
    levels += [(top - d, half, deep) for d, half, deep in ((16.4, 2.85, 2.95), (14.3, 2.5, 2.6), (12.0, 2.2, 2.3), (9.7, 1.9, 2.0))]
    cage(s, levels, 0.07, 0.033)
    crotch, low, up = top - 9.5, top - 4.0, top - 2.5
    for side in (-1, 1):
        for z in (-1, 1):
            o0, o1 = np.array((side * 1.9, top - 9.7, z * 2.0)), np.array((side * 3.7, low, z * 0.7))
            i0, i1 = np.array((0, crotch, z * 1.95)), np.array((side * 3.2, top - 5.5, z * 1.05))
            s.bar(tuple(o0), tuple(o1), 0.06, level=MAIN).bar(tuple(i0), tuple(i1), 0.055, level=MAIN)
            meet = lerp(o0, o1, 0.72)
            for j in range(4):
                f, g = j / 4, (j + 1) / 4
                p, q = lerp(o0, meet, f), lerp(i0, i1, f)
                r, t = lerp(o0, meet, g), lerp(i0, i1, g)
                s.bar(tuple(p), tuple(t), 0.03).bar(tuple(q), tuple(r), 0.028, level=FINE)
            # Beam: a level lower edge, an upper one that comes down to it at both ends
            s.bar((0, low, z * 0.7), (side * 6.3, low, z * 0.08), 0.05, level=MAIN).bar((0, up, z * 0.6), (side * 4.1, up, z * 0.5), 0.045, level=MAIN)
            s.bar((side * 4.1, up, z * 0.5), (side * 6.3, low, z * 0.08), 0.045, level=MAIN)
            for j, x in enumerate((0.0, 1.05, 2.1, 3.15)):
                s.bar((side * x, low if j % 2 else up, z * 0.65), (side * (x + 1.05), up if j % 2 else low, z * 0.6), 0.028, level=BRACE)
            s.bar((side * 4.1, up, z * 0.5), (side * 5.0, low, z * 0.35), 0.028, level=FINE)
            for x in (4.2, 2.6):
                s.bar((side * x, up, z * 0.5), (side * 5.0, top, 0), 0.042, level=MAIN)
            s.bar((side * 4.36, top - 2.0, z * 0.4), (side * 3.56, top - 1.5, z * 0.3), 0.024, level=FINE)
            s.bar((side * 3.56, top - 1.5, z * 0.3), (side * 4.68, top - 1.0, z * 0.2), 0.024, level=FINE)
        for j in range(3):
            p, q = lerp(np.array((side * 1.9, top - 9.7, -2.0)), np.array((side * 3.7, low, -0.7)), j / 3), lerp(np.array((side * 1.9, top - 9.7, 2.0)), np.array((side * 3.7, low, 0.7)), (j + 1) / 3)
            s.bar(tuple(p), tuple(q), 0.028, level=FINE).bar(tuple(p * (1, 1, -1)), tuple(q * (1, 1, -1)), 0.028, level=FINE)
        s.bar((side * 1.2, top - 9.6, 0), (side * 3.5, low, 0), 0.85, 0.3, level=FAR, dense=0.36)
        s.bar((side * 3.4, up, 0), (side * 5.0, top, 0), 0.7, 0.06, level=FAR, dense=0.4)
        s.hold(side * 5.0, top, 0.0, SHIELD)
    s.bar((-6.3, low + 0.4, 0), (6.3, low + 0.4, 0), 0.6, level=FAR, dense=0.45)
    for x in (-6.25, 0.0, 6.25):
        s.hold(x, low, string)
    return strings(s, string)


def umbrella(name="umbrella", top=25.0, string=1.8, three=False):
    """115 kV: the small lattice towers of the oldest lines, with drooping arms. They have room for two circuits, but many
    carry one, whose wires then hang in a triangle. Read from 33 of them."""
    s = Structure(name, top, waist=top - 18.0, foot=2.0 + 0.09 * (top - 18.0), neck=2.0)
    w = s.waist
    levels = [(v, lerp(s.foot, s.neck, v / w), lerp(s.foot, s.neck, v / w)) for v in panels(w, s.foot, s.neck, 0.9, 2)]
    levels += [(top - d, max(0.62, 0.62 + 0.153 * (d - 9.0)), max(0.62, 0.62 + 0.153 * (d - 9.0))) for d in (16.2, 14.4, 12.6, 10.8, 9.1, 7.0, 5.0, 3.0, 1.15)]
    cage(s, levels, 0.055, 0.028)
    for x, root in ((3.3, 1.15), (4.2, 5.0), (3.4, 9.1)):
        arm(s, x, top - root, 0.62, 0.62, 0.35, chord=0.04, lace=0.022, drop=0.55)
    hammer(s, 2.25, top, 0.62, 1.15)
    for side in (-1, 1):
        for i, (x, d) in enumerate(((3.25, 1.7), (4.2, 5.55), (3.4, 9.65))):
            if not three or i == 1 or (i == 0 and side < 0):
                s.hold(side * x, top - d, string)
    return strings(s, string)


def bend(name="corner", top=40.0, string=4.4):
    """500 kV where the line bends: a square tower with two arms. One wire is pulled at the body between them, two at the
    ends of the lower arm. Read from 20 of them."""
    s = Structure(name, top, waist=top - 32.4, foot=3.1 + 0.09 * (top - 32.4), neck=3.1)
    w = s.waist
    levels = [(v, lerp(s.foot, s.neck, v / w), lerp(s.foot, s.neck, v / w)) for v in panels(w, s.foot, s.neck, 0.7, 2)]
    levels += [(top - d, half, half) for d, half in ((28.6, 2.75), (25.4, 2.4), (22.4, 2.08), (19.6, 1.8), (16.6, 1.55), (13.7, 1.35), (11.8, 1.35), (9.9, 1.35), (7.8, 1.35), (5.7, 1.35), (4.2, 1.35), (2.8, 1.35), (0.1, 1.35))]
    cage(s, levels, 0.11, 0.045)
    for side in (-1, 1):
        for z in (-1, 1):
            # Upper arm: a truss that keeps some depth to its end
            s.bar((side * 1.35, top - 0.1, z * 1.35), (side * 6.3, top - 0.1, z * 0.5), 0.06, level=MAIN)
            s.bar((side * 1.35, top - 2.8, z * 1.35), (side * 6.2, top - 1.3, z * 0.5), 0.06, level=MAIN)
            for j in range(4):
                f, g = j / 4, (j + 1) / 4
                p, q = np.array((side * lerp(1.35, 6.3, f), top - 0.1, z * lerp(1.35, 0.5, f))), np.array((side * lerp(1.35, 6.2, g), top - lerp(2.8, 1.3, g), z * lerp(1.35, 0.5, g)))
                s.bar(tuple(p), tuple(q), 0.032).bar((q[0], top - 0.1, q[2]), tuple(q), 0.028, level=FINE)
            s.bar((side * 1.35, top - 13.6, z * 1.35), (side * 7.8, top - 13.6, z * 0.35), 0.07, level=MAIN)
            s.bar((side * 1.35, top - 9.9, z * 1.35), (side * 5.6, top - 13.3, z * 0.7), 0.06, level=MAIN)
            for x, d in ((2.8, 11.1), (4.2, 12.2)):
                s.bar((side * x, top - d, z * (1.6 - 0.16 * x)), (side * (x + 0.7), top - 13.6, z * (1.45 - 0.15 * x)), 0.03, level=FINE)
        for j in range(4):
            f, g = j / 4, (j + 1) / 4
            for y, x1, z1 in ((0.1, 6.3, 0.5), (13.6, 7.8, 0.35)):
                k = 1 if j % 2 else -1
                s.bar((side * lerp(1.35, x1, f), top - y, k * lerp(1.35, z1, f)), (side * lerp(1.35, x1, g), top - y, -k * lerp(1.35, z1, g)), 0.03, level=FINE)
        s.bar((side * 6.3, top - 0.1, -0.5), (side * 6.3, top - 0.1, 0.5), 0.05).bar((side * 6.3, top - 0.1, 0), (side * 6.2, top - 1.3, 0), 0.05)
        s.bar((side * 1.3, top - 1.4, 0), (side * 6.3, top - 0.7, 0), 1.35, 0.6, level=FAR, dense=0.34)
        s.bar((side * 1.3, top - 12.4, 0), (side * 7.8, top - 13.6, 0), 1.2, 0.12, level=FAR, dense=0.36)
        s.hold(side * 6.2, top, 0.0, SHIELD)
        # What carries the loop of current past the tower
        s.bar((side * 7.6, top - 13.8, 0), (side * 7.6, top - 18.7, 0), 0.12, kind=STRING, level=BRACE)
    s.bar((-6.2, top - 1.4, 0), (-6.2, top - 6.6, 0), 0.12, kind=STRING, level=BRACE)
    for x, d in ((-7.6, 13.6), (0.0, 5.7), (7.6, 13.6)):
        s.hold(x, top - d, string)
    return s


def delta(name="delta", top=34.5, beam=5.15, reach=12.5, phase=9.2, waist=15.45, foot=4.4, neck=2.5, string=4.6, peak=7.2, vee=True, leg=0.095, legs=(7.65, 5.6), horn=(4.6, 6.6), crotch=12.0):
    """500 kV, one circuit, three phases side by side under a bridge that stands on a V. Read from 290 of them: most hang
    their wires on single strings at the ends of the bridge, a quarter in a V of two strings nearer to the middle. legs:
    where the outer legs and the uprights meet the bridge; horn: its foot; crotch: how far the V starts under the bridge."""
    s = Structure(name, top, waist=waist, foot=foot, neck=neck)
    cage(s, [(y, lerp(foot, neck, y / waist), lerp(foot, neck, y / waist)) for y in panels(waist, foot, neck, 0.75, 4)], leg=leg, brace=0.045)
    yb = top - beam  # lower edge of the bridge
    up = 1.45  # its depth
    d = 1.0  # half its width along the line
    deep = lambda y: lerp(neck * 1.04, d, (y - waist) / (yb - waist))
    knee = yb - 5.2  # where the two legs of a side meet; from there on one leg and an upright carry the bridge
    for side in (-1, 1):
        for z in (-1, 1):
            o0, o1 = np.array((side * neck, waist, z * deep(waist))), np.array((side * legs[0], yb, z * d))
            joint = lerp(o0, o1, (knee - waist) / (yb - waist))
            i0 = np.array((0.0, yb - crotch, z * deep(yb - crotch) * 0.97))
            s.bar(tuple(o0), tuple(o1), 0.075, level=MAIN).bar(tuple(i0), tuple(joint), 0.065, level=MAIN)
            s.bar(tuple(o0), tuple(i0), 0.055, level=MAIN).bar(tuple(joint), (side * legs[1], yb, z * d), 0.05, level=MAIN)
            for j in range(5):
                f, g = j / 5, (j + 1) / 5
                p, q, r, u = lerp(o0, joint, f), lerp(i0, joint, f), lerp(o0, joint, g), lerp(i0, joint, g)
                s.bar(tuple(q if j % 2 else p), tuple(r if j % 2 else u), 0.035)
                if j < 4:
                    s.bar(tuple(r), tuple(u), 0.035)
            for j in range(3):
                f, g = j / 3, (j + 1) / 3
                p, q = np.array((side * legs[1], yb, z * d)), o1
                s.bar(tuple(lerp(joint, q if j % 2 else p, f)), tuple(lerp(joint, p if j % 2 else q, g)), 0.03, level=FINE)
        for j in range(5):
            f, g = j / 5, (j + 1) / 5
            o0, o1 = np.array((side * neck, waist, -deep(waist))), np.array((side * legs[0], yb, -d))
            p, q = lerp(o0, o1, f), lerp(o0, o1, g) * (1, 1, -1)
            s.bar(tuple(p), tuple(q), 0.03, level=FINE).bar(tuple(p * (1, 1, -1)), tuple(q * (1, 1, -1)), 0.03, level=FINE)
        s.bar((side * (neck * 0.5 + 0.2), waist + 1.2, 0), (joint[0], knee, 0), 1.25, 0.3, level=FAR, dense=0.38)
        s.bar((joint[0], knee, 0), (side * sum(legs) / 2, yb, 0), 0.25, 1.0, level=FAR, dense=0.3)
        # Horns for the shield wires, leaning outwards
        inner, outer = horn
        for z in (-d, d):
            s.bar((side * inner, yb + up, z), (side * peak, top, 0), 0.045, level=MAIN).bar((side * outer, yb + up, z), (side * peak, top, 0), 0.045, level=MAIN)
            for f, g in ((0.0, 0.35), (0.35, 0.7)):
                p, q, r = np.array((side * inner, yb + up, z)), np.array((side * outer, yb + up, z)), np.array((side * peak, top, 0))
                s.bar(tuple(lerp(q, r, f)), tuple(lerp(p, r, g)), 0.026, level=FINE).bar(tuple(lerp(p, r, g)), tuple(lerp(q, r, g)), 0.026, level=FINE)
        s.bar((side * (inner + outer) / 2, yb + up, 0), (side * peak, top, 0), (outer - inner) / 2, 0.08, level=FAR, dense=0.36)
        s.hold(side * peak, top, 0.0, SHIELD)
    # The bridge: a box girder that narrows towards both ends
    n = 14
    xs = np.linspace(-reach, reach, n + 1)
    end = max(8.7, horn[1])
    h = np.where(np.abs(xs) > end, up * (1 - 0.85 * (np.abs(xs) - end) / (reach - end)), up)
    for j in range(n):
        for z in (-d, d):
            s.bar((xs[j], yb, z), (xs[j + 1], yb, z), 0.055, level=MAIN).bar((xs[j], yb + h[j], z), (xs[j + 1], yb + h[j + 1], z), 0.055, level=MAIN)
            s.bar((xs[j], yb + (h[j] if j % 2 else 0), z), (xs[j + 1], yb + (0 if j % 2 else h[j + 1]), z), 0.03)
        s.bar((xs[j], yb, -d if j % 2 else d), (xs[j + 1], yb, d if j % 2 else -d), 0.028, level=FINE)
        s.bar((xs[j], yb + h[j], d if j % 2 else -d), (xs[j + 1], yb + h[j + 1], -d if j % 2 else d), 0.028, level=FINE)
    s.bar((-reach, yb + 0.45, 0), (reach, yb + 0.45, 0), 0.68, level=FAR, dense=0.5)
    for x in (-phase, 0.0, phase):
        s.hold(x, yb, string)
        if vee:
            for k in (-1, 1):
                s.bar((x + k * 3.2, yb, 0), (x + k * 0.2, yb - string + 0.35, 0), 0.12, kind=STRING, level=BRACE)
        else:
            s.bar((x, yb - 0.1, 0), (x, yb - string + 0.35, 0), 0.12, kind=HANGER, level=BRACE)
    return s


def shaft(s, top, r0, r1, kind, x=0.0, z=0.0):
    """A tapered pole; four pieces so that its outline stays right when the leg is stretched."""
    s.bar((x, 0, z), (x, top, z), r0, r1, kind=kind, level=MAIN)
    s.bar((x, 0, z), (x, top, z), r0, r1, kind=kind, level=FAR)
    return s


def frame(name="hframe161", top=17.5, gap=2.25, reach=4.7, phase=4.45, drop=1.4, string=1.9, cross=(3.3, 7.0), knees=False, kind=WOOD):
    """An H of two wooden poles with a long arm, a bar between their tops and mostly a cross of braces. Read from 215 of
    them on the lines to West Memphis."""
    s = Structure(name, top, waist=top - (cross[1] + 0.4 if cross else 5.0))
    for side in (-1, 1):
        shaft(s, top, 0.21, 0.13, kind, side * gap)
        s.hold(side * gap, top, 0.0, SHIELD)
        if cross:
            s.bar((side * gap, top - cross[1], 0.05), (-side * gap, top - cross[0], 0.05), 0.055, kind=kind | ANGLE)
        if knees:
            # Braces that carry the arm from the pole tops
            s.bar((side * gap, top - 0.3, 0), (side * (reach - 0.4), top - drop + 0.1, 0), 0.045, kind=kind | ANGLE)
            s.bar((side * (gap - 0.1), top - 0.3, 0), (side * 0.5, top - drop + 0.1, 0), 0.045, kind=kind | ANGLE)
    s.bar((-gap - 0.3, top - 0.15, 0), (gap + 0.3, top - 0.15, 0), 0.06, kind=kind | ANGLE, level=MAIN)
    for z in (-0.17, 0.17):
        s.bar((-reach, top - drop, z), (reach, top - drop, z), 0.075, 0.075, kind=kind | ANGLE, level=MAIN)
    s.bar((-reach, top - drop, 0), (reach, top - drop, 0), 0.1, kind=kind, level=FAR)
    for x in (-phase, 0.0, phase):
        s.hold(x, top - drop - 0.08, string)
    return strings(s, string)


def three(name="three", top=17.5, gap=4.0, drop=2.6, reach=5.4, kind=WOOD):
    """Three poles side by side, one for each wire: how lines on H-frames end and bend. Read from ten of them."""
    s = Structure(name, top, waist=top - drop - 2.0)
    for i in (-1, 0, 1):
        shaft(s, top - (0.5 if i == 0 else 0.0), 0.22, 0.14, kind, i * gap)
        s.hold(i * gap, top - drop - 0.5, 1.6)
    for side in (-1, 1):
        s.hold(side * gap, top, 0.0, SHIELD)
    for z in (-0.18, 0.18):
        s.bar((-reach, top - drop, z), (reach, top - drop, z), 0.07, kind=kind | ANGLE, level=MAIN)
    s.bar((-reach, top - drop, 0), (reach, top - drop, 0), 0.1, kind=kind, level=FAR)
    return s


def large(name="hframe230", top=30.0, gap=5.0, reach=11.0, phase=10.0, string=5.0, tie=8.0, kind=POLE):
    """Two tall poles with one arm above them and a bar between them, as on the 230 kV line south of the plant in Southaven.
    Read from a handful of supports with few points."""
    s = Structure(name, top, waist=top - tie - 1.5)
    for side in (-1, 1):
        shaft(s, top, 0.5, 0.28, kind, side * gap)
        s.hold(side * gap, top, 0.0, SHIELD)
    s.bar((-reach, top - 0.3, 0), (reach, top - 0.3, 0), 0.2, kind=kind, level=MAIN).bar((-reach, top - 0.3, 0), (reach, top - 0.3, 0), 0.2, kind=kind, level=FAR)
    s.bar((-gap, top - tie, 0), (gap, top - tie, 0), 0.14, kind=kind, level=MAIN).bar((-gap, top - tie, 0), (gap, top - tie, 0), 0.14, kind=kind, level=FAR)
    for x in (-phase, 0.0, phase):
        s.hold(x, top - 0.4, string)
        for k in (-1, 1):
            if abs(x + k * 3.0) < reach + 0.1:
                s.bar((x + k * 3.0, top - 0.4, 0), (x + k * 0.15, top - 0.4 - string + 0.3, 0), 0.115, kind=STRING, level=BRACE)
        if abs(x) + 3.0 > reach:
            k = -np.sign(x)
            s.bar((x - k * 1.0, top - 0.4, 0), (x - k * 0.1, top - 0.4 - string + 0.3, 0), 0.115, kind=STRING, level=BRACE)
    return s


def single(name="single", top=30.0, first=2.2, step=4.15, reach=2.65, string=2.0, r0=0.46, r1=0.17, kind=STEEL, sides=(1, 1, 1), shield=0.35, strut=False):
    """One steel pole, one circuit: three arms above each other on the same side, as along the streets of the city. Read
    from 142 of them; on half of them a level strut keeps the wire away from the pole."""
    s = Structure(name, top, waist=top - first - 2 * step - 2.4)
    shaft(s, top, r0, r1, kind)
    s.hold(shield, top + 0.1, 0.0, SHIELD)
    s.bar((0, top - 0.15, 0), (shield, top + 0.1, 0), 0.04, kind=kind | ANGLE, level=FINE)
    for i, side in enumerate(sides):
        y = top - first - i * step
        s.bar((0, y - 0.5, 0), (side * reach * 0.6, y, 0), 0.11, 0.08, kind=kind, level=MAIN).bar((side * reach * 0.6, y, 0), (side * reach, y, 0), 0.08, 0.055, kind=kind, level=MAIN)
        s.bar((0, y - 0.4, 0), (side * reach, y, 0), 0.11, 0.055, kind=kind, level=FAR)
        s.hold(side * reach, y, string)
        if strut:
            s.bar((side * 0.2, y - string + 0.35, 0), (side * (reach - 0.05), y - string + 0.15, 0), 0.085, kind=STRING, level=BRACE)
    return strings(s, string)


def post(name="post", top=29.0, first=3.5, step=3.7, reach=2.15, r0=0.42, r1=0.17, kind=STEEL):
    """A steel pole without arms: the insulators themselves reach out to the wires. Read from 36 of them."""
    s = Structure(name, top, waist=top - first - 2 * step - 1.5)
    shaft(s, top, r0, r1, kind)
    s.bar((-2.4, top - 0.1, 0), (2.4, top - 0.1, 0), 0.07, kind=kind | ANGLE, level=MAIN)
    s.hold(reach, top, 0.0, SHIELD)
    for i in range(3):
        y = top - first - i * step
        s.bar((0.15, y - 0.25, 0), (reach, y, 0), 0.1, 0.085, kind=STRING, level=MAIN).bar((0.15, y - 0.25, 0), (reach, y, 0), 0.1, 0.085, kind=STRING, level=FAR)
        s.hold(reach, y, 0.0)
    return s


def stop(name="singleend", top=30.0, first=4.3, step=4.25, r0=0.55, r1=0.24, kind=STEEL):
    """A steel pole at which wires end or bend: they are pulled at the pole itself. Read from 39 of them."""
    s = Structure(name, top, waist=top - first - 2 * step - 2.0)
    shaft(s, top, r0, r1, kind)
    s.hold(0.0, top, 0.0, SHIELD)
    for i in range(3):
        y = top - first - i * step
        s.bar((0, y, -0.4), (0, y, 0.4), 0.07, kind=kind | ANGLE, level=FINE)
        # A post holds the loop off the pole
        s.bar((0.2, y - 0.1, 0), (1.5, y - 0.2, 0), 0.085, kind=STRING, level=BRACE)
        s.hold(0.25, y, 2.0)
    return s


def slim(name="tripost", top=23.0, reach=2.0, low=4.3, step=3.9, r0=0.36, r1=0.15, kind=STEEL):
    """A slender pole whose three wires form a triangle, each on a level insulator that hangs from a second one. Read from
    30 of them in Arkansas and Mississippi."""
    s = Structure(name, top, waist=top - low - step - 1.5)
    shaft(s, top, r0, r1, kind)
    s.bar((-1.2, top - 1.5, 0), (1.2, top - 1.5, 0), 0.05, kind=kind | ANGLE, level=BRACE)
    s.hold(0.0, top, 0.0, SHIELD)
    for side, d in ((-1, low), (-1, low + step), (1, low + step)):
        y = top - d
        s.bar((side * 0.12, y + 0.15, 0), (side * reach, y, 0), 0.085, kind=STRING, level=MAIN).bar((side * 0.12, y + 0.15, 0), (side * reach, y, 0), 0.085, kind=STRING, level=FAR)
        s.bar((side * 0.12, y + 1.9, 0), (side * reach, y + 0.1, 0), 0.06, kind=STRING, level=BRACE)
        s.hold(side * reach, y, 0.0)
    return s


def tee(name="tee", top=21.0, reach=2.25, first=1.5, step=3.6, string=1.65, r0=0.3, r1=0.16, kind=WOOD):
    """A pole with two level arms, two wires on the upper one and one on the lower. Read from 33 of them in West Memphis."""
    s = Structure(name, top, waist=top - first - step - 2.0)
    shaft(s, top, r0, r1, kind)
    s.hold(0.0, top, 0.0, SHIELD)
    for d in (first, first + step):
        s.bar((-reach - 0.2, top - d, 0.18), (reach + 0.2, top - d, 0.18), 0.075, kind=kind | ANGLE, level=MAIN).bar((-reach, top - d, 0), (reach, top - d, 0), 0.08, kind=kind, level=FAR)
        for side in (-1, 1):
            s.bar((0, top - d - 0.8, 0.14), (side * 1.3, top - d - 0.05, 0.18), 0.025, kind=STEEL | ANGLE, level=FINE)
    for x, d in ((-reach, first), (reach, first), (-reach, first + step)):
        s.hold(x, top - d, string)
    return strings(s, string)


def davit(name="davit", top=30.0, arms=((3.25, 1.45), (3.25, 5.7), (3.25, 9.9)), r0=0.62, r1=0.24, kind=STEEL, string=2.1, shield=3.2, sides=(-1, 1)):
    """A steel pole with raised arms on both sides, two circuits. Read from 50 of them."""
    s = Structure(name, top, waist=top - arms[-1][1] - 2.6)
    shaft(s, top, r0, r1, kind)
    for side in sides:
        s.hold(side * shield, top, 0.0, SHIELD)
        s.bar((0, top - 0.5, 0), (side * shield, top, 0), 0.09, 0.045, kind=kind, level=MAIN)
        s.bar((0, top - 0.5, 0), (side * shield, top, 0), 0.09, 0.045, kind=kind, level=FAR)
    for side in sides:
        for x, d in arms:
            y = top - d
            s.bar((0, y - 0.6, 0), (side * x * 0.6, y, 0), 0.12, 0.09, kind=kind, level=MAIN).bar((side * x * 0.6, y, 0), (side * x, y, 0), 0.09, 0.06, kind=kind, level=MAIN)
            s.bar((0, y - 0.45, 0), (side * x, y, 0), 0.12, 0.06, kind=kind, level=FAR)
            s.bar((side * 0.2, y - string + 0.2, 0), (side * (x - 0.05), y - string + 0.12, 0), 0.08, kind=STRING, level=BRACE)
            s.hold(side * x, y, string)
    return strings(s, string)


def comb(name="comb", top=22.0, levels=9, lengths=(1.2, 1.8), pitch=1.4, r0=0.33, r1=0.17, kind=STEEL):
    """The close-set poles of the new campus lines: arm above arm, a wire on both ends of each."""
    s = Structure(name, top, waist=top - pitch * levels - 1.0)
    shaft(s, top, r0, r1, kind)
    for i in range(levels):
        x, y = lengths[i % len(lengths)], top - 0.2 - i * pitch
        s.bar((-x, y, 0), (x, y, 0), 0.06, kind=kind | ANGLE, level=MAIN)
        s.bar((-x, y, 0), (x, y, 0), 0.06, kind=kind, level=FAR)
        for side in (-1, 1):
            s.bar((side * (x - 0.06), y, 0), (side * (x - 0.06), y + 0.32, 0), 0.05, kind=STRING, level=FINE)
            s.hold(side * (x - 0.06), y + 0.34, 0.0)
    return s


def portal(name="portal", top=18.0, beam=13.2, half=6.6, string=2.0, phases=4.2, wide=0.55):
    """The gantry on which a line ends at the edge of a yard: two slim lattice legs, a lattice beam, two masts."""
    s = Structure(name, top, waist=beam - 1.5)
    for side in (-1, 1):
        x = side * half
        n = 6
        for k in range(4):
            cx, cz = (-wide, wide, wide, -wide)[k] * 0.6, (-wide, -wide, wide, wide)[k]
            s.bar((x + cx, 0, cz * 1.5), (x + cx, beam, cz * 0.7), 0.05, level=MAIN)
        for i in range(n):
            f, g = i / n, (i + 1) / n
            for z in (-1, 1):
                a = (x - 0.33, beam * f, z * lerp(wide * 1.5, wide * 0.7, f))
                b = (x + 0.33, beam * g, z * lerp(wide * 1.5, wide * 0.7, g))
                s.bar(a if i % 2 else (b[0], a[1], a[2]), b if i % 2 else (a[0], b[1], b[2]), 0.028, level=BRACE)
                c = (x + z * 0.33, beam * f, -lerp(wide * 1.5, wide * 0.7, f))
                d = (x + z * 0.33, beam * g, lerp(wide * 1.5, wide * 0.7, g))
                s.bar(c, d, 0.026, level=FINE)
        s.bar((x, beam, 0), (x, top, 0), 0.07, 0.035, kind=STEEL, level=MAIN)
        s.bar((x, 0, 0), (x, beam, 0), 0.55, 0.42, level=FAR, dense=0.34)
        s.bar((x, beam, 0), (x, top, 0), 0.07, 0.035, level=FAR)
        s.hold(x, top, 0.0, SHIELD)
    n = 9
    xs = np.linspace(-half, half, n + 1)
    for z in (-0.4, 0.4):
        for y in (beam - 0.45, beam + 0.45):
            s.bar((-half, y, z), (half, y, z), 0.045, level=MAIN)
        for i in range(n):
            s.bar((xs[i], beam + (0.45 if i % 2 else -0.45), z), (xs[i + 1], beam + (-0.45 if i % 2 else 0.45), z), 0.026, level=BRACE)
    s.bar((-half, beam, 0), (half, beam, 0), 0.48, level=FAR, dense=0.42)
    for x in (-phases, 0.0, phases):
        s.hold(x, beam, string)
    return s


def towers():
    """All kinds of high voltage supports, by name."""
    strain = dict(arms=((5.2, 6.2), (5.8, 10.8), (5.2, 15.3)), cap=5.4, head=2.0, foot=5.3, neck=1.35, string=1.5, rise=2.0, leg=0.1, brace=0.045, knee=(2.8, 0.7))
    k = [
        double(),
        # The lighter one, nearly as common in the west of the city: 260 of them
        double("doubleslim", 35.0, ((3.65, 4.8), (4.45, 9.25), (3.65, 13.2)), 4.4, 1.7, 2.95, 0.9, 2.1, 0.5, 0.065, 0.032),
        # Where the line bends sharply or ends (214 of them), and two that lean their strings into a gentle bend (103, 73)
        double("strain", 38.0, **strain),
        double("angle", 38.0, ((5.2, 4.5), (6.1, 10.0), (5.2, 15.0)), 6.1, 2.3, 4.1, 1.15, 2.9, 2.3, 0.085, 0.04, (2.8, 0.95)),
        double("anglewide", 38.0, ((6.05, 4.5), (6.65, 10.6), (5.95, 16.2)), 6.8, 2.3, 4.1, 1.35, 3.0, 2.3, 0.09, 0.042, (2.9, 0.95)),
        # Beside the lake south of the city: 62 to 77 m, four of them
        double("doubletall", 76.0, ((5.85, 4.75), (7.2, 11.75), (5.8, 18.0)), 7.3, 2.6, 7.7, 1.45, 2.5, 2.2, 0.12, 0.05, (3.0, 0.8)),
        waisted(),
        umbrella(),
        umbrella("umbrellathree", three=True),
        delta(legs=(5.9, 3.5), crotch=11.3),
        delta("deltaend", phase=12.1, peak=10.0, vee=False, horn=(5.9, 8.7), crotch=11.3),
        # On both banks of the Mississippi and of the lake: 88 to 94 m, the tallest four
        delta("deltatall", 92.0, 4.75, 15.9, 15.5, 73.6, 10.8, 3.1, 4.5, 11.0, False, 0.15, (8.7, 6.0), (7.6, 10.2), 13.4),
        bend(),
        frame("hframe115", 18.0, 1.95, 4.0, 3.75, 1.9, 1.75, (3.5, 6.6), True),
        frame(),
        frame("hframeopen", cross=None),
        large(),
        three("three115", 17.5),
        three("three161", 19.0, 5.4, 2.6, 6.8),
        single(),
        single("singlestrut", strut=True),
        stop(),
        post(),
        slim(),
        tee(),
        davit(),
        comb("comb", 22.0, 9),
        comb("comb5", 21.0, 5, (1.9, 1.3), 2.6),
        portal("portal161", 18.5, 12.4, 5.5, 2.0, 3.9),
        portal("portal500", 29.0, 19.0, 14.5, 4.0, 9.2, 0.9),
    ]
    # Where a yard was surveyed its own beams are drawn, and these only say where on them the wires hang
    for name, like in (("gantry161", k[-2]), ("gantry500", k[-1])):
        k.append(Structure(name, like.height, like.waist, bars=[], holds=like.holds))
    # Beams in the yard of the plant in Southaven, which are part of its model (yard.py)
    for name, phase, string, rod, above in (("gantrylow500", 10.6, 4.0, 5.9, 8.6), ("gantrylow161", 5.9, 2.0, 7.8, 4.3), ("gantrydrop161", 4.9, 1.8, 0, 0)):
        s = Structure(name, 20.0, 18.0)
        for x in (-phase, 0.0, phase):
            s.hold(x, 19.5, string)
        for x in (-rod, rod) if rod else ():
            s.hold(x, 19.5 + above, 0.0, SHIELD)
        k.append(s)
    return {s.name: s for s in k}


# ---- poles along the streets --------------------------------------------------------------------------------------


def street(name, top, phases, kind=WOOD, low=0.0, r0=0.165, r1=0.105, cable=True, can=False):
    """A wooden pole of the 12 and 23 kV network with its neutral wire and the telephone cables below."""
    s = Structure(name, top, waist=top - (3.6 if phases <= 3 else 4.8))
    shaft(s, top, r0, r1, kind)
    pin = 0.32
    if phases == 1:
        s.bar((0, top - 0.05, 0), (0, top + pin, 0), 0.05, 0.03, kind=STRING, level=FINE)
        s.hold(0, top + pin, 0.0)
    else:
        rows = {3: 1, 6: 2, 9: 3}[phases]
        for r in range(rows):
            y = top - 0.35 - 1.15 * r
            s.bar((-1.22, y, 0.17), (1.22, y, 0.17), 0.06, kind=kind | ANGLE, level=MAIN)
            for side in (-1, 1):
                s.bar((0, y - 0.72, 0.13), (side * 0.72, y - 0.04, 0.17), 0.022, kind=STEEL | ANGLE, level=FINE)
            for x in (-1.12, 0.55 if r else 0.0, 1.12):
                yy = top + 0.02 if (x == 0 and r == 0) else y + 0.06
                s.bar((x, yy, 0.17 if x else 0), (x, yy + 0.24, 0.17 if x else 0), 0.05, 0.03, kind=STRING, level=FINE)
                s.hold(x, yy + 0.24, 0.0, PHASE, 0.17 if x else 0.0)
    y = top - (2.3 if phases <= 3 else 1.6 + 1.15 * (phases // 3))
    s.hold(0.16, y, 0.0, NEUTRAL)
    s.bar((0, y, 0), (0.16, y, 0), 0.03, kind=STRING, level=FINE)
    if cable:
        s.hold(0.17, y - 1.35, 0.0, CABLE)
        s.hold(0.17, y - 1.75, 0.0, CABLE)
    if can:
        # The grey can that feeds a handful of houses
        s.bar((-0.42, y - 0.75, 0), (-0.42, y + 0.2, 0), 0.235, kind=TIN, level=BRACE)
        s.bar((-0.42, y + 0.2, 0), (-0.42, y + 0.27, 0), 0.25, 0.12, kind=TIN, level=FINE)
        s.bar((-0.42, y + 0.27, 0.08), (-0.40, y + 0.58, 0.1), 0.045, 0.03, kind=STRING, level=FINE)
        s.bar((0, y - 0.3, 0), (-0.42, y - 0.3, 0), 0.05, kind=STEEL | ANGLE, level=FINE)
    return s
