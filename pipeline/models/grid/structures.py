"""Everything that holds a wire up, described as straight bars.

A structure is a list of bars (a lattice member, a pole, an insulator string) and a list of places where wires are held.
Coordinates are metres: x across the line, y up from the foot, z along the line. Real towers come in one head and many leg
lengths, so what lies below the `waist` stretches with the measured height and everything above keeps its size.

The proportions were read from front views of the 2017 lidar points of Shelby County (pipeline/grid.py measure): the wires
themselves show up as tight spots, so arm levels and widths are good to about 0.3 m. Bar sizes and bracing are typical.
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


def arm(s, x, y, half, depth, rise, tip=0.12, chord=0.045, lace=0.026, n=3, below=False):
    """A pointed lattice arm on both or one side: two level chords that meet at the tip, two struts from above (or below)."""
    for side in (-1, 1) if np.isscalar(x) else x[1]:
        reach = x if np.isscalar(x) else x[0]
        end = (side * reach, y, 0)
        roots = [(side * half, y, z) for z in (-depth, depth)]
        tops = [(side * half * 0.96, y + (-rise if below else rise), z) for z in (-depth, depth)]
        for r, t in zip(roots, tops):
            s.bar(r, (end[0], y, np.sign(r[2]) * tip * 0.5), chord, level=MAIN)
            s.bar(t, (end[0], y, np.sign(r[2]) * tip * 0.5), chord, level=MAIN)
        for i in range(1, n + 1):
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


def double(name="double", top=36.5, arms=((4.15, 4.65), (4.95, 9.15), (4.15, 13.25)), cap=4.3, foot=4.1, neck=1.05, string=2.3, leg=0.075, brace=0.035):
    """161 kV, two circuits, three levels: the commonest tower of the city. Arms and wires as measured on 450 of them."""
    low = top - arms[-1][1]
    s = Structure(name, top, waist=low - 1.2, foot=foot, neck=neck)
    w, up = s.waist, 0.6 * neck
    levels = [(y, lerp(foot, neck, y / w), lerp(foot, neck, y / w)) for y in panels(w, foot, neck)]
    at = lambda y: lerp(neck, up, (y - w) / (top - w))
    d0, d1, d2 = (top - d for _, d in arms)
    levels += [(y, at(y), at(y)) for y in (low, (low + d1) / 2, d1, (d1 + d0) / 2, d0, (d0 + top) / 2, top - 0.9)]
    cage(s, levels, leg, brace)
    for x, d in arms:
        arm(s, x, top - d, at(top - d), at(top - d), 1.45)
    # The hammer head that carries the two shield wires
    y = top - 0.9
    arm(s, cap, top, at(y), at(y) * 0.8, 1.25, below=True, n=2)
    for k in (-1, 1):
        s.bar((k * at(y), y, -at(y)), (k * at(y), y, at(y)), 0.035)
    for side in (-1, 1):
        s.hold(side * cap, top, 0.0, SHIELD)
    for side in (-1, 1):
        for x, d in arms:
            s.hold(side * x, top - d, string)
    return strings(s, string)


def delta(name="delta", top=34.5, beam=5.3, reach=13.1, phase=9.25, waist=15.5, foot=4.9, neck=2.7, string=4.2, peak=7.3, vee=True, leg=0.095):
    """500 kV, one circuit, three phases side by side under a bridge that stands on a V."""
    s = Structure(name, top, waist=waist, foot=foot, neck=neck)
    cage(s, [(y, lerp(foot, neck, y / waist), lerp(foot, neck, y / waist)) for y in panels(waist, foot, neck, 0.95, 4)], leg=leg, brace=0.045)
    yb = top - beam  # lower edge of the bridge
    up = 1.3  # its depth
    d = 1.0  # half its width along the line
    crotch = waist + 3.2
    for side in (-1, 1):
        # Two leaning legs, wide at the bridge
        outer = [(side * neck, waist), (side * 6.0, yb)]
        inner = [(0.0, crotch), (side * 4.6, yb)]
        for z0, z1 in ((-neck * 0.95, -d), (neck * 0.95, d)):
            o0, o1 = (outer[0][0], outer[0][1], z0), (outer[1][0], outer[1][1], z1)
            i0, i1 = (inner[0][0], inner[0][1], z0 * 0.85), (inner[1][0], inner[1][1], z1)
            s.bar(o0, o1, 0.075, level=MAIN).bar(i0, i1, 0.065, level=MAIN)
            s.bar((side * neck, waist, z0), i0, 0.055, level=MAIN)
            for j in range(5):
                f, g = j / 5, (j + 1) / 5
                a, b = lerp(np.array(o0), np.array(o1), f), lerp(np.array(i0), np.array(i1), f)
                c, e = lerp(np.array(o0), np.array(o1), g), lerp(np.array(i0), np.array(i1), g)
                s.bar(tuple(a), tuple(e) if j % 2 else tuple(b), 0.035).bar(tuple(b) if j % 2 == 0 else tuple(a), tuple(c), 0.035)
        for j in range(4):
            f, g = j / 4, (j + 1) / 4
            a = np.array([lerp(side * neck, side * 6.0, f), lerp(waist, yb, f), lerp(-neck * 0.95, -d, f)])
            b = np.array([lerp(side * neck, side * 6.0, g), lerp(waist, yb, g), lerp(neck * 0.95, d, g)])
            s.bar(tuple(a), tuple(b), 0.03, level=FINE).bar(tuple(a * [1, 1, -1]), tuple(b * [1, 1, -1]), 0.03, level=FINE)
        s.bar((side * (neck * 0.5 + 0.2), waist + 1.0, 0), (side * 5.3, yb, 0), 1.2, 0.8, level=FAR, dense=0.36)
        # Peaks for the shield wires, leaning outwards
        for z in (-d, d):
            s.bar((side * 5.0, yb + up, z), (side * peak, top, 0), 0.045, level=MAIN).bar((side * 7.4, yb + up, z), (side * peak, top, 0), 0.045, level=MAIN)
        s.bar((side * 6.2, yb + up, 0), (side * peak, top, 0), 0.9, 0.08, level=FAR, dense=0.4)
        s.hold(side * peak, top, 0.0, SHIELD)
    # The bridge: a box girder that narrows towards both ends
    n = 14
    xs = np.linspace(-reach, reach, n + 1)
    h = np.where(np.abs(xs) > 7, up * (1 - 0.75 * (np.abs(xs) - 7) / (reach - 7)), up)
    for j in range(n):
        for z in (-d, d):
            s.bar((xs[j], yb, z), (xs[j + 1], yb, z), 0.055, level=MAIN).bar((xs[j], yb + h[j], z), (xs[j + 1], yb + h[j + 1], z), 0.055, level=MAIN)
            s.bar((xs[j], yb + (h[j] if j % 2 else 0), z), (xs[j + 1], yb + (0 if j % 2 else h[j + 1]), z), 0.03)
        s.bar((xs[j], yb, -d if j % 2 else d), (xs[j + 1], yb, d if j % 2 else -d), 0.028, level=FINE)
        s.bar((xs[j], yb + h[j], d if j % 2 else -d), (xs[j + 1], yb + h[j + 1], -d if j % 2 else d), 0.028, level=FINE)
    s.bar((-reach, yb + 0.45, 0), (reach, yb + 0.45, 0), 0.62, level=FAR, dense=0.5)
    # Each phase hangs in a V of two strings
    for x in (-phase, 0.0, phase):
        s.hold(x, yb, string)
        if vee:
            for k in (-1, 1):
                s.bar((x + k * 3.7, yb, 0), (x + k * 0.2, yb - string + 0.35, 0), 0.12, kind=STRING, level=BRACE)
        else:
            s.bar((x, yb - 0.1, 0), (x, yb - string + 0.35, 0), 0.12, kind=HANGER, level=BRACE)
    return s


def flat(name="flat", top=24.0, arms=4.6, foot=2.5, neck=0.75, string=2.0):
    """An old single circuit tower: three phases side by side on one long arm, two short horns."""
    y = top - 3.6
    s = Structure(name, top, waist=y - 1.0, foot=foot, neck=neck)
    w = s.waist
    ys = [0, 0.27 * w, 0.5 * w, 0.7 * w, 0.86 * w, w, y, y + 1.2]
    cage(s, [(v, lerp(foot, neck, min(v / w, 1)), lerp(foot, neck, min(v / w, 1))) for v in ys], leg=0.06, brace=0.03)
    arm(s, arms, y, neck, neck, 1.2)
    for side in (-1, 1):
        for z in (-neck, neck):
            s.bar((side * neck, y + 1.2, z), (side * 2.6, top, 0), 0.04, level=MAIN)
        s.bar((side * neck, y + 1.2, 0), (side * 2.6, top, 0), 0.4, 0.06, level=FAR, dense=0.4)
        s.hold(side * 2.6, top, 0.0, SHIELD)
    for x in (-arms, 0.0, arms):
        s.hold(x, y, string)
    return strings(s, string)


def shaft(s, top, r0, r1, kind, x=0.0, z=0.0):
    """A tapered pole; four pieces so that its outline stays right when the leg is stretched."""
    s.bar((x, 0, z), (x, top, z), r0, r1, kind=kind, level=MAIN)
    s.bar((x, 0, z), (x, top, z), r0, r1, kind=kind, level=FAR)
    return s


def frame(name="hframe", top=18.5, gap=2.15, reach=4.9, phase=4.5, drop=1.7, string=2.1, kind=WOOD):
    """An H of two wooden poles with one long arm and a cross of braces."""
    s = Structure(name, top, waist=top - drop - 6.0)
    for side in (-1, 1):
        shaft(s, top, 0.21, 0.13, kind, side * gap)
        s.hold(side * gap, top, 0.0, SHIELD)
        s.bar((side * gap, top - drop - 5.2, 0.05), (-side * gap, top - drop - 0.7, 0.05), 0.055, kind=kind | ANGLE)
        s.bar((side * reach * 0.94, top - drop, 0), (side * gap, top - drop + 1.2, 0), 0.04, kind=kind | ANGLE)
    for z in (-0.17, 0.17):
        s.bar((-reach, top - drop, z), (reach, top - drop, z), 0.075, 0.075, kind=kind | ANGLE, level=MAIN)
    s.bar((-reach, top - drop, 0), (reach, top - drop, 0), 0.1, kind=kind, level=FAR)
    for x in (-phase, 0.0, phase):
        s.hold(x, top - drop - 0.08, string)
    return strings(s, string)


def three(name="three", top=17.5, gap=3.8, drop=2.4, kind=WOOD):
    """Three poles side by side, one for each wire: how lines on H-frames end and bend."""
    s = Structure(name, top, waist=top - drop - 2.0)
    for i in (-1, 0, 1):
        shaft(s, top - (0.6 if i == 0 else 0.0), 0.22, 0.14, kind, i * gap)
        s.hold(i * gap, top - drop, 1.6)
    for side in (-1, 1):
        s.hold(side * gap, top, 0.0, SHIELD)
    for z in (-0.18, 0.18):
        s.bar((-gap - 0.3, top - drop + 0.6, z), (gap + 0.3, top - drop + 0.6, z), 0.07, kind=kind | ANGLE, level=MAIN)
    return s


def single(name="single", top=30.0, first=2.3, step=4.2, reach=2.5, string=2.1, r0=0.46, r1=0.17, kind=STEEL, sides=(1, 1, 1), shield=0.35):
    """One steel pole, one circuit: three arms above each other on the same side, as along the streets of the city."""
    s = Structure(name, top, waist=top - first - 2 * step - 1.5)
    shaft(s, top, r0, r1, kind)
    s.hold(shield, top + 0.1, 0.0, SHIELD)
    s.bar((0, top - 0.15, 0), (shield, top + 0.1, 0), 0.04, kind=kind | ANGLE, level=FINE)
    for i, side in enumerate(sides):
        y = top - first - i * step
        s.bar((0, y - 0.4, 0), (side * reach, y, 0), 0.11, 0.055, kind=kind, level=MAIN)
        s.bar((0, y - 0.4, 0), (side * reach, y, 0), 0.11, 0.055, kind=kind, level=FAR)
        s.hold(side * reach, y, string)
    return strings(s, string)


def davit(name="davit", top=34.0, arms=((2.3, 2.4), (2.3, 6.1), (2.3, 9.8)), r0=0.62, r1=0.24, kind=STEEL, string=2.1, shield=1.0, sides=(-1, 1)):
    """A steel pole with raised arms on both sides, two circuits."""
    s = Structure(name, top, waist=top - arms[-1][1] - 1.5)
    shaft(s, top, r0, r1, kind)
    for side in sides:
        s.hold(side * shield, top, 0.0, SHIELD)
        s.bar((0, top - 0.5, 0), (side * shield, top, 0), 0.07, 0.04, kind=kind, level=BRACE)
    for side in sides:
        for x, d in arms:
            y = top - d
            s.bar((0, y - 0.45, 0), (side * x, y, 0), 0.12, 0.06, kind=kind, level=MAIN)
            s.bar((0, y - 0.45, 0), (side * x, y, 0), 0.12, 0.06, kind=kind, level=FAR)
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
    """All kinds of high voltage supports, by name. The first of a family is the one its measured heights refer to."""
    wide = ((4.9, 5.0), (5.9, 10.3), (4.9, 15.6))
    k = [
        double(),
        double("strain", 38.0, wide, 4.6, 5.0, 1.5, leg=0.1, brace=0.045),
        double("doubletall", 76.0, foot=7.3, neck=1.15, leg=0.12, brace=0.05),
        delta(),
        delta("deltaend", phase=12.1, reach=12.6, string=4.2, vee=False),
        delta("deltatall", 90.0, waist=71.0, foot=9.4, neck=3.4, phase=12.1, reach=12.6, string=5.0, vee=False, leg=0.15),
        frame("hframe115", 18.0, phase=3.8, reach=4.6),
        frame("hframe161", 18.5),
        three("three115", 17.0, 3.8),
        three("three161", 19.0, 5.8),
        single(),
        davit(),
        flat(),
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
