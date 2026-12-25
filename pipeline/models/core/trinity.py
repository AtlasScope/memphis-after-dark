"""Trinity Lutheran Church of 1874 with its school wing.

The survey gives plan and roofs. Three photographs of January 2025, the front and both long sides, whose cameras were found
from the survey, give the rest to a few centimetres: every window, buttress and course, the portal and the wing.
"""
import numpy as np
import shapely

from .churches import STAINED
from .kit import *  # noqa: F403
from .site import rect

ROUGH, CUT, CAST = stone(143, 132, 111), stone(158, 147, 126), matte(147, 136, 117)
CREAM, BOARD, SHINGLE, ROOF = paint(176, 165, 142), paint(160, 149, 126), paint(168, 159, 140), matte(112, 108, 102)
OAK, IRON, PLATE = wood(84, 55, 37), paint(36, 37, 39), metal(178, 168, 140)
LEAD, CAME = dict(color=(30, 32, 34), mat=GLASS), matte(76, 77, 75)
W0, E0, MID = -0.65, 12.65, 6.0  # the side walls and the ridge
S0, N0 = -19.4, 1.55  # the gable walls
RIDGE, FALL = 16.38, 0.945  # height of the ridge, metres the roof falls per metre
TU, TV, HALF = 5.86, -18.65, 1.8  # tower
STRING = (3.58, 3.93)


def _weathering(b, f, s0, s1, h0, h1, o0, o1, look=CUT):
    """Sloping stone where a buttress steps back, closed at both sides."""
    quads(b, [[f.at(s0, h0, o0), f.at(s1, h0, o0), f.at(s1, h1, o1), f.at(s0, h1, o1)]], **look)
    for s, order in ((s0, 1), (s1, -1)):
        b.flat([f.at(s, h0, o1), f.at(s, h0, o0), f.at(s, h1, o1)][::order], [(0, 1, 2)], **look)


def _pier(b, f, c, foot, steps):
    """A buttress round c that gets thinner upwards. steps: [(top, width, out)...], from below."""
    h = foot
    for k, (top, wide, out) in enumerate(steps):
        f.blocks([(c - wide / 2, c + wide / 2, h, top)], out, 0.0, faces="flr", **ROUGH)
        o = steps[k + 1][2] if k + 1 < len(steps) else 0.0
        _weathering(b, f, c - wide / 2, c + wide / 2, top, top + 1.1 * (out - o), out, o)
        h = top


def _leads(f, shape, out, across, up_, wide=0.009, **look):
    """Lead lines over a pane: a lattice of diamonds `across` wide and `up_` high, or without `up_` small upright panes."""
    a, h0, c, h1 = shape.bounds
    if up_ is None:
        lines = [((x, h0), (x, h1)) for x in np.linspace(a, c, int(round((c - a) / across)) + 1)[1:-1]] + [((a, y), (c, y)) for y in np.arange(h0 + across, h1, across * 1.25)]
    else:
        lines = [((x, h0), (x + (h1 - h0) * across / up_, h1)) for x in np.arange(a - (h1 - h0) * across / up_, c, across)]
        lines += [((a + c - x0, y0), (a + c - x1, y1)) for (x0, y0), (x1, y1) in lines]
    for q in lines:
        for part in shapely.get_parts(shapely.LineString(q).intersection(shape)):
            if part.length > 0.05:
                (s0, y0), (s1, y1) = part.coords[0], part.coords[-1]
                n = np.array([y0 - y1, s1 - s0]) / part.length * wide / 2
                quads(f.d, [[f.at(s0 - n[0], y0 - n[1], out), f.at(s1 - n[0], y1 - n[1], out), f.at(s1 + n[0], y1 + n[1], out), f.at(s0 + n[0], y0 + n[1], out)]], **look)


def _window(f, c, w, h0, h1, rise, rails, hood=None, glass=STAINED, deep=0.2, lights=2):
    """Pointed window in a painted frame, of two lights with diamond panes or of one with small square ones.

    hood: width and foot of the ring of rough stones over it."""
    g = gothic(c, w, h0, h1, rise)
    pane = g.buffer(-0.08)
    f.sheet(g, -deep + 0.012, **glass)  # goes on behind the frame, which stands free of it
    _leads(f, pane, -deep + 0.02, *((0.17, 0.27) if lights == 2 else (0.1, None)), **CAME)
    bars = [shapely.box(c - 0.032, h0, c + 0.032, h1)] * (lights - 1) + [shapely.box(c - w, y - t, c + w, y + t) for y, t in rails]
    f.sheet(shapely.union_all([g.difference(pane), shapely.union_all(bars).intersection(g)]), -deep + 0.07, **CREAM)
    if hood:
        f.hood(g, hood[0], 0.03, above=hood[1], **CUT)
        voussoirs(f, g, hood[0], 0.2, hood[1], seed=int(c * 100) % 97, **CUT)
    return g


def _nave(p):
    b, d = p.b, p.d
    top = RIDGE - FALL * (E0 - MID)
    # Long sides. The bay beside the tower has a window to the west and none to the east.
    for f, at, lights, piers, end in (
            (p.face((E0, S0), (E0, N0)), lambda v: v - S0, (-13.92, -9.9, -5.9, -1.87), (-15.95, -11.92, -7.88, -3.86, 0.95), 0.36),
            (p.face((W0, N0), (W0, S0)), lambda v: N0 - v, (-17.9, -13.95, -9.95, -5.95), (-15.95, -11.95, -7.95), N0 - S0 - 0.36)):
        g, L = f.lowest(0, f.L) - 1, f.L
        holes = []
        for v in lights:
            c = at(v)
            holes.append(_window(f, c, 1.18, 5.15, 8.42, 1.0, ((6.36, 0.022), (7.42, 0.05)), (0.34, 7.42)))
            f.blocks([(c - 0.76, c + 0.76, 4.95, 5.15)], 0.05, 0.0, **CUT)
        f.cut(holes, STRING[0], 9.6, 0.2, reveal=ROUGH, **ROUGH)
        low = [(at(v) + e, v < -7 or v > -5 or e * (1 if at(v) < at(v + 1) else -1) > 0) for v in lights for e in (-0.69, 0.69)]
        f.cut([shapely.box(c - 0.38, 0.86, c + 0.38, 3.5) for c, _ in low], g, STRING[0], 0.16, reveal=ROUGH, **ROUGH)
        for c, open_ in low:  # square windows below, their upper part closed with stucco, one of them altogether
            f.blocks([(c - 0.38, c + 0.38, 2.63 if open_ else 0.86, 3.5)], -0.1, -0.16, faces="fb", **CAST)
            if open_:
                f.pane(c - 0.38, c + 0.38, 0.86, 2.63, -0.15, (1, 1), bar=0.06, frame=CREAM["color"], glass=(34, 33, 33), use=CHURCH, level=0.01, blinds=0.0)
        f.blocks([(0, L, 0.5, 0.74), (0, L, *STRING)], 0.1, 0.0, faces="ftb", **CUT)
        S = [at(v) for v in piers]
        for s in S:
            _pier(b, f, s, g, [(STRING[0], 0.84, 0.5), (5.9, 0.74, 0.42), (8.55, 0.52, 0.22)])
            f.blocks([(s - 0.46, s + 0.46, *STRING), (s - 0.47, s + 0.47, 0.5, 0.74)], 0.58, 0.0, **CUT)
            f.blocks([(s - 0.26 - 0.2 * k, s + 0.26 + 0.2 * k, 8.27 + 0.28 * k, 8.55 + 0.28 * k) for k in (1, 2, 3)], 0.22, 0.0, faces="flrb", **ROUGH)
        _pier(b, f, end, g, [(STRING[0], 0.78, 0.46), (5.9, 0.7, 0.4), (7.75, 0.56, 0.3)])
        f.blocks([(end - 0.43, end + 0.43, *STRING), (end - 0.44, end + 0.44, 0.5, 0.74)], 0.54, 0.0, **CUT)
        f.blocks([(0, L, 9.36, 9.62)], 0.22, 0.0, faces="fb", **CUT)
        # Eaves: painted board and soffit, a dark gutter, a pipe down beside the corner.
        a, c = (-1.0, L + 0.55) if f.t[1] > 0 else (-0.55, L + 1.0)
        f.blocks([(a, c, 9.28, 9.56)], 0.62, 0.5, faces="flrb", **BOARD)
        f.blocks([(a, c, 9.34, 9.34)], 0.5, 0.0, faces="b", **BOARD)
        f.blocks([(a, c, 9.56, 9.79)], 0.74, 0.6, faces="flrtbi", **paint(62, 54, 47))
        x = end + 0.75 * (1 if end < 1 else -1)
        d.tube([f.at(x, 9.3, 0.55), f.at(x, 8.9, 0.14), f.at(x, -0.2, 0.14)], 0.055, sides=5, caps=False, **CREAM)
    lo = top - 0.62 * FALL
    gable(b, W0, S0 - 1.0, E0, N0 + 0.55, top, RIDGE, "v", lip=0.62, over=0.0, thick=0.16, **ROOF)
    # Painted boards along the gables, their soffit, and the stepped stones under it.
    for v, wall, north in ((S0 - 1.01, S0, False), (N0 + 0.56, N0, True)):
        for e in (-1, 1):
            foot, ridge = (MID + e * 7.27, lo - 0.02), (MID, RIDGE - 0.02)
            P = lambda q, v_, drop: up((q[0], v_), q[1] - drop)
            turn = -1 if (e > 0) == north else 1
            quads(b, [[P(foot, v, 0.36), P(ridge, v, 0.36), P(ridge, v, 0.0), P(foot, v, 0.0)][::-turn]], **BOARD)
            quads(b, [[P(foot, v, 0.36), P(ridge, v, 0.36), P(ridge, wall, 0.36), P(foot, wall, 0.36)][::turn], [P(foot, v, 0.36), P(foot, wall, 0.36), P(foot, wall, 0.0), P(foot, v, 0.0)][::turn]], **BOARD)
    for f in (p.face((W0, S0), (E0, S0)), p.face((E0, N0), (W0, N0))):
        n = 15
        for e in (-1, 1):
            q = [(f.L / 2 + e * (6.35 - 0.42 * k), RIDGE - 0.4 - FALL * (6.35 - 0.42 * k + 0.2)) for k in range(n)]
            f.blocks([(s - 0.2, s + 0.2, h - 0.34, h + 0.04) for s, h in q], 0.16, 0.0, faces="flrb", **CUT)
    N = p.face((E0, N0), (W0, N0))
    N.sheet(shapely.Polygon([(0, 7.5), (N.L, 7.5), (N.L, top), (N.L / 2, RIDGE - 0.05), (0, top)]), 0.0, **ROUGH)


def _south(p):
    """The gable towards Washington Avenue on both sides of the tower."""
    b = p.b
    S = p.face((W0, S0), (E0, S0))
    m, g, L = TU - W0, S.lowest(0, S.L) - 1, S.L
    holes = []
    for e in (-1, 1):
        c = m + e * 4.18
        holes.append(_window(S, c, 1.26, 5.09, 9.18, 1.22, ((6.58, 0.022), (7.95, 0.055)), (0.47, 7.95)))
        S.blocks([(c - 0.95, c + 0.95, 4.87, 5.09)], 0.05, 0.0, **CUT)
        for x in (3.41, 4.59):
            holes.append(_window(S, m + e * x, 0.86, 0.81, 3.37, 0.78, ((1.72, 0.03), (2.57, 0.05)), (0.24, 2.57), LEAD, lights=1))
    top = RIDGE - FALL * (E0 - MID)
    S.sheet(shapely.Polygon([(0, g), (L, g), (L, top), (MID - W0, RIDGE - 0.05), (0, top)]).difference(shapely.union_all(holes)), 0.0, -0.2, **ROUGH)
    S.blocks([(0, L, 0.5, 0.74), (0, L, *STRING)], 0.1, 0.0, faces="ftb", **CUT)
    for s in (0.42, L - 0.42):
        _pier(b, S, s, g, [(STRING[0], 0.84, 0.46), (5.9, 0.8, 0.4), (7.75, 0.66, 0.3)])
        S.blocks([(s - 0.46, s + 0.46, *STRING), (s - 0.47, s + 0.47, 0.5, 0.74)], 0.54, 0.0, **CUT)


def _tower(p):
    b = p.b
    F = p.faces((TU - HALF, TV - HALF, TU + HALF, TV + HALF))
    m, L, edge = HALF, 2 * HALF, 17.66
    for i, f in enumerate(F):
        foot = (4.9, -1.5, 13.4, -1.5)[i]
        belfry = gothic(m, 0.86, 16.82, 18.62, 0.8)
        holes = [belfry]
        if i == 0:
            holes.append(_window(f, m, 1.28, 5.3, 9.05, 1.18, ((6.48, 0.022), (7.87, 0.055)), (0.46, 7.84), deep=0.26))
            eye = shapely.Point(m, 10.92).buffer(0.56, quad_segs=6)
            holes.append(eye)
            f.sheet(eye, -0.2, **STAINED)
            f.sheet(eye.difference(eye.buffer(-0.08)), -0.1, **CREAM)
            f.sheet(eye.buffer(0.45, quad_segs=6).difference(eye), 0.03, 0.0, **CUT)
            voussoirs(f, eye, 0.45, 0.13, seed=5, **CUT)
            blind = gothic(m, 1.1, 12.46, 15.45, 1.02)  # a tall pointed niche, walled up from the first
            holes.append(blind)
            f.sheet(blind, -0.1, **tone(ROUGH, 0.97))
            f.hood(blind, 0.5, 0.03, above=14.43, **CUT)
            voussoirs(f, blind, 0.5, 0.2, 14.43, seed=7, **CUT)
            f.blocks([(0.58, L - 0.58, 12.28, 12.46)], 0.05, 0.0, faces="ftb", **CUT)
        body = shapely.box(0, foot, L, edge)
        f.sheet(body.difference(shapely.union_all(holes)), 0.0, -0.26, **ROUGH)
        # Belfry: dark louvres with pale edges under a painted gablet that leans back into the spire.
        f.sheet(belfry, -0.24, **matte(34, 33, 31))
        for y in np.arange(16.93, 18.55, 0.17):
            w = 0.42 if y < 17.75 else 0.42 * np.sqrt(max(0.02, 1 - ((y - 17.75) / 0.92) ** 1.7))
            f.blocks([(m - w, m + w, y, y + 0.045)], -0.04, -0.2, faces="ft", fine=True, **tone(CREAM, 0.8))
        f.blocks([(m - 0.6, m + 0.6, 16.68, 16.82)], 0.06, 0.0, **CUT)
        head = shapely.Polygon([(m - 0.67, 17.86), (m + 0.67, 17.86), (m + 0.67, 18.52), (m, 19.24), (m - 0.67, 18.52)]).difference(belfry)
        f.sheet(head, 0.26, -0.3, **BOARD)
        for e in (-1, 1):
            b.beam(f.at(m + e * 0.78, 18.44, -0.1), f.at(m, 19.31, -0.1), 0.86, 0.09, up=(0, 1, 0), caps=True, **BOARD)
        # Buttresses clasp the corners, each under a small painted gable.
        for s in (0.32, L - 0.32):
            hidden = i == 2 or (i in (1, 3) and (s > 1) == (i == 1))  # those that stand on the roof of the nave
            if hidden:
                f.blocks([(s - 0.26, s + 0.26, 13.4, edge)], 0.31, 0.0, faces="flr", **ROUGH)
            else:
                _pier(b, f, s, 4.9, [(7.15, 0.56, 0.56), (12.5, 0.54, 0.43), (edge, 0.52, 0.31)])
            f.blocks([(s - 0.33, s + 0.33, edge, 17.98)], 0.4, -0.1, faces="flrb", **CREAM)
            a, o = 0.38, 0.46
            f.sheet(shapely.Polygon([(s - a, 17.98), (s + a, 17.98), (s, 18.45)]), o, **CREAM)
            f.sheet(shapely.Polygon([(s - a * 0.62, 18.04), (s + a * 0.62, 18.04), (s, 18.33)]), o + 0.012, fine=True, **tone(CREAM, 0.8))
            for e in (-1, 1):
                quads(b, [[f.at(s + e * a, 17.98, o), f.at(s + e * a, 17.98, -0.5), f.at(s, 18.45, -0.5), f.at(s, 18.45, o)][::e]], **CREAM)
            f.blocks([(s - a, s + a, 17.98, 17.98)], o, -0.1, faces="b", **CREAM)
    _spire(p)


def _spire(p):
    """Square with bevelled corners, clad in painted metal shingles; four louvred lucarnes, a collar and a bronze cross."""
    b, d = p.b, p.d
    h0, h1 = 17.6, 27.3

    def ring(h, more=0.0):
        t = (h - h0) / (h1 - h0)
        a, w = 1.85 + t * (0.29 - 1.85) + more, (2.4 + t * (0.24 - 2.4)) / 2 + more * 0.4
        q = [(a, -w), (a, w), (w, a), (-w, a), (-a, w), (-a, -w), (-w, -a), (w, -a)]
        return np.array([up((TU + x, TV + y), h) for x, y in q])

    lo, hi = ring(h0), ring(h1)
    n = np.roll(np.arange(8), -1)

    def belt(y0, y1, more=0.0):
        """The eight sides between two heights; beside the belfry the four broad ones only left and right of its opening."""
        q, r = ring(y0, more), ring(y1, more)
        whole = np.stack([q, q[n], r[n], r], 1)
        if y0 > 18.6:
            return whole
        parts = [whole[1::2]]
        for c in whole[::2]:
            e = [0.5 - 0.44 / np.linalg.norm(c[1] - c[0]), 0.5 - 0.44 / np.linalg.norm(c[2] - c[3])]
            mix = lambda a, z, t: a + (z - a) * t
            parts.append(np.array([[c[0], mix(c[0], c[1], e[0]), mix(c[3], c[2], e[1]), c[3]], [mix(c[1], c[0], e[0]), c[1], c[2], mix(c[2], c[3], e[1])]]))
        return np.concatenate(parts)

    quads(b, np.concatenate([belt(h0, 18.62), belt(18.62, h1)]), **SHINGLE)
    quads(d, np.concatenate([belt(h, h + 0.028, 0.012) for h in np.arange(h0 + 0.3, h1 - 0.1, 0.29)]), **tone(SHINGLE, 0.62))  # shadow under every course
    for q, r in zip(lo, hi):  # rolls on the edges
        d.beam(tuple(q), tuple(r), 0.07, 0.07, **tone(SHINGLE, 1.06))
    for f in p.faces((TU - 0.5, TV - 0.5, TU + 0.5, TV + 0.5)):  # lucarnes; 0.5 is where their back edge meets the spire
        o, s = 0.55, 0.5
        f.blocks([(s - 0.36, s + 0.36, 23.0, 23.86)], o, -0.1, faces="flr", **CREAM)
        f.blocks([(s - 0.46, s + 0.46, 22.9, 23.0)], o + 0.08, -0.1, **CREAM)
        f.sheet(shapely.Polygon([(s - 0.36, 23.86), (s + 0.36, 23.86), (s, 24.24)]), o, **CREAM)
        f.sheet(shapely.box(s - 0.2, 23.14, s + 0.2, 23.7), o + 0.01, **matte(34, 33, 31))
        f.blocks([(s - 0.2, s + 0.2, y, y + 0.045) for y in (23.2, 23.32, 23.44, 23.56)], o + 0.05, o, faces="ft", fine=True, **CREAM)
        for e in (-1, 1):
            b.beam(f.at(s + e * 0.47, 23.8, 0.22), f.at(s, 24.3, 0.22), 0.82, 0.07, up=(0, 1, 0), caps=True, **CREAM)
    prism(b, (TU, TV), 0.36, 27.2, 27.32, top=0.46, **CREAM)
    prism(b, (TU, TV), 0.46, 27.32, 27.46, top=0.42, cap=True, **CREAM)
    cross(b, up((TU, TV), 27.44), 1.56, metal(186, 158, 108), 0.56, 0.17)


def _light(f, shape, out=0.0):
    """A leaded light of the door's tracery: the pane, its lattice and a raised rim of oak."""
    f.sheet(shape, out + 0.012, **(LEAD | dict(light=0.004, prog=WITH_LAMPS)))
    _leads(f, shape, out + 0.018, 0.09, 0.15, 0.008, **matte(132, 132, 126))
    f.sheet(shape.buffer(0.03, quad_segs=2).difference(shape), out + 0.03, out, fine=True, **tone(OAK, 0.8))


def _portal(p):
    """The porch of cast stone: three rolls round a pointed arch, oak doors, a panelled parapet, gabled buttresses with lanterns."""
    b, d = p.b, p.d
    u0, u1, v0, top = 3.42, 8.3, -21.1, 5.08
    f = p.face((u0, v0), (u1, v0))
    c, L = TU - u0, u1 - u0
    sill = -0.1
    arch = [(3.0, 4.31, 1.95), (2.53, 4.05, 1.68), (2.07, 3.78, 1.42), (1.6, 3.52, 1.18)]
    G = [gothic(c, w, sill, h, r, 8) for w, h, r in arch]
    f.blocks([(0, 0.87, -2.4, top), (3.94, L, -2.4, top)], 0.0, faces="f", **ROUGH)
    f.sheet(shapely.box(0.87, sill - 0.02, 3.94, 5.32).difference(G[0]), 0.0, **CAST)
    for k, (g, inner) in enumerate(zip(G, [*G[1:], None])):
        o = -0.2 * k
        ring = np.asarray(g.exterior.coords)[::-1]
        ring = ring[(ring[:, 1] > sill + 0.01)]
        deep = 0.2 if inner is not None else 0.12
        e = np.concatenate([[[ring[0, 0], sill]], ring, [[ring[-1, 0], sill]]])
        order = np.argsort(np.arange(len(e)))
        quads(b, [[f.at(*q, o), f.at(*q, o - deep), f.at(*r, o - deep), f.at(*r, o)] for q, r in zip(e[order], e[order][1:])], ao=0.75, **CAST)
        if inner is not None:
            f.sheet(g.difference(inner), o - 0.2, **CAST)
    # Rolls: slender shafts with ring capitals that run on as mouldings of the arch.
    for k, (g, inner) in enumerate(zip(G, G[1:])):
        mid = np.asarray(g.buffer(-0.115, join_style="mitre").exterior.coords)
        mid = mid[:-1]
        mid = mid[np.argsort(np.arctan2(mid[:, 1] - 1.8, mid[:, 0] - c))]
        line = [q for q in mid if q[1] > 2.3]
        line = [(line[0][0], sill), *line, (line[-1][0], sill)]
        o = -0.2 * k - 0.1
        d.tube([f.at(s, h, o) for s, h in line], 0.1, sides=8, caps=False, **tone(CAST, 1.06))
        for s in (line[0][0], line[-1][0]):
            x, z = f.plan(s, o)
            for r, y0, y1 in ((0.13, 2.36, 2.42), (0.16, 2.42, 2.49), (0.12, 2.49, 2.54), (0.14, sill, sill + 0.18)):
                prism(d, (x, z), r, y0, y1, 8, cap=True, **tone(CAST, 1.08))
    # Oak doors with a sunk cross each; above them leaded lights in oak tracery.
    door, w = -0.7, 0.8
    F = f.sub(0, L, door)
    F.sheet(shapely.box(c - w, sill, c + w, 2.15), 0.0, **OAK)
    F.blocks([(c - w, c + w, 2.15, 2.32)], 0.05, 0.0, faces="fb", **tone(OAK, 1.35))
    F.sheet(G[3].intersection(shapely.box(0, 2.32, L, 5)), 0.0, **tone(OAK, 0.72))
    F.blocks([(c - w + 0.16 * k - 0.006, c - w + 0.16 * k + 0.006, sill, 2.15) for k in range(1, 10)], 0.004, faces="f", fine=True, **tone(OAK, 0.6))
    F.blocks([(c - 0.012, c + 0.012, sill, 2.15)], 0.006, faces="f", **tone(OAK, 0.3))
    for e in (-1, 1):
        F.blocks([(c + e * 0.32 - 0.025, c + e * 0.32 + 0.025, 1.22, 1.78), (c + e * 0.32 - 0.14, c + e * 0.32 + 0.14, 1.52, 1.565)], 0.006, faces="f", fine=True, **tone(OAK, 0.5))
        F.blocks([(c + e * 0.07 - 0.045, c + e * 0.07 + 0.045, 0.62, 1.1)], 0.012, 0.0, faces="flrtb", fine=True, **PLATE)
        d.tube([F.at(c + e * 0.07, 0.76, 0.02), F.at(c + e * 0.07, 0.78, 0.07), F.at(c + e * 0.07, 0.94, 0.07), F.at(c + e * 0.07, 0.96, 0.02)], 0.012, sides=5, **PLATE)
        at = c + e * 0.42
        lobes = [shapely.Point(at + x, y).buffer(r, quad_segs=4) for x, y, r in ((-0.19, 2.5, 0.095), (0.19, 2.5, 0.095), (-0.12, 2.79, 0.085), (0.12, 2.79, 0.085), (0, 2.98, 0.062))]
        body = shapely.Polygon([(at - 0.18, 2.47), (at + 0.18, 2.47), (at + 0.05, 2.98), (at, 3.08), (at - 0.05, 2.98)])
        _light(F, shapely.union_all([*lobes, body]))
        fork = [(c, 2.32), (c + e * 0.02, 2.58), (c + e * 0.12, 2.86), (c + e * 0.36, 3.2)]
        F.sheet(shapely.LineString(fork).buffer(0.032, cap_style="flat").intersection(G[3]), 0.07, 0.0, **tone(OAK, 1.05))
    eye = shapely.Point(c, 3.14)
    F.sheet(eye.buffer(0.245, quad_segs=6), 0.05, 0.0, **tone(OAK, 0.95))
    _light(F, shapely.union_all([shapely.Point(c + x, 3.14 + y).buffer(0.08, quad_segs=4) for x, y in ((0.08, 0), (-0.08, 0), (0, 0.08), (0, -0.08))]), 0.05)
    F.sheet(eye.buffer(0.245, quad_segs=6).difference(eye.buffer(0.205, quad_segs=6)), 0.085, 0.05, **tone(OAK, 1.1))
    # Lines cut into the corners of the spandrels, stepped at the corner and curled at both ends.
    mark = np.array([(1.78, 4.13), (1.84, 4.17), (1.84, 4.25), (1.76, 4.29), (1.24, 4.29), (1.2, 4.21), (1.12, 4.21), (1.08, 4.13), (1.0, 4.09), (1.0, 3.62), (1.04, 3.54), (1.12, 3.54), (1.16, 3.6)])
    for line in (mark, mark * (-1, 1) + (L - 0.07, 0)):
        f.sheet(shapely.LineString(line).buffer(0.012, join_style="mitre", cap_style="flat"), 0.004, fine=True, **tone(CAST, 0.7))
    # Panelled parapet; its middle stands a step higher.
    bars = [0.87, 1.5, 2.08, 2.7, 3.3, 3.94]
    f.blocks([(0.87, 3.94, 4.44, 4.52)], 0.07, 0.0, **CAST)
    for i, s in enumerate(bars):
        f.blocks([(max(s - 0.035, 0.87), min(s + 0.035, 3.94), 4.52, 5.32 if 0 < i < 5 else top)], 0.05, 0.0, faces="flr", **tone(CAST, 1.04))
    f.blocks([(0.87, 1.47, 4.98, top), (3.34, 3.94, 4.98, top), (1.5, 3.3, 5.24, 5.32)], 0.05, 0.0, faces="fb", **tone(CAST, 1.04))
    ledge = dict(ao=1.0) | tone(CAST, 0.78)
    for s0, s1, h in ((-0.1, 1.45, top), (3.4, L + 0.1, top), (1.38, 3.46, 5.32)):
        f.blocks([(s0, s1, h, h + 0.05)], 0.07, -0.3, faces="flrb", **ledge)
        f.blocks([(s0 - 0.04, s1 + 0.04, h + 0.05, h + 0.13)], 0.13, -0.34, faces="flrtbi", **ledge)
    f.blocks([(1.42, 3.42, top, 5.32)], 0.0, -0.28, faces="lri", **CAST)
    lid(b, rect(u0, v0, u1, S0), top + 0.04, **matte(120, 114, 104))
    sides = (p.face((u1, v0), (u1, S0)), p.face((u0, S0), (u0, v0)))
    for q in sides:
        q.wall(0, q.L, -2.4, top, **ROUGH)
        q.blocks([(-0.1, q.L + 0.1, top, top + 0.05)], 0.07, 0.0, faces="flrb", **ledge)
        q.blocks([(-0.13, q.L + 0.13, top + 0.05, top + 0.13)], 0.13, -0.2, faces="flrtbi", **ledge)
        q.blocks([(0, q.L, 0.5, 0.74)], 0.1, 0.0, faces="ftb", **CUT)
    # Buttresses: a gabled head, a sloping slab above it. Two in front with iron lanterns, one on either side.
    for q, s in ((f, 0.6), (f, L - 0.6), (sides[0], 0.63), (sides[1], sides[1].L - 0.63)):
        g = q.low(s) - 1
        q.blocks([(s - 0.28, s + 0.28, g, 3.1)], 0.5, 0.0, faces="flr", **ROUGH)
        q.blocks([(s - 0.33, s + 0.33, 0.5, 0.74)], 0.57, 0.0, **CUT)
        q.blocks([(s - 0.3, s + 0.3, 3.1, 4.2)], 0.24, 0.0, faces="flr", **ROUGH)
        q.blocks([(s - 0.33, s + 0.33, 4.16, 4.24)], 0.3, 0.0, faces="flrb", **CAST)
        _weathering(b, q, s - 0.33, s + 0.33, 4.24, 4.76, 0.3, 0.03, CAST)
        a, o = 0.38, 0.57
        q.sheet(shapely.Polygon([(s - a, 3.1), (s + a, 3.1), (s, 3.74)]), o, **CAST)
        for e in (-1, 1):
            quads(b, [[q.at(s + e * a, 3.1, o), q.at(s + e * a, 3.1, 0.2), q.at(s, 3.74, 0.2), q.at(s, 3.74, o)][::e]], **CAST)
        q.blocks([(s - a, s + a, 3.1, 3.1)], o, 0.0, faces="b", **CAST)
        if q is f:
            LANTERN.press(d, f, [s], 2.48, 0.5)
            f.blocks([(s - 0.09, s + 0.09, 1.16, 1.4)], 0.56, 0.5, fine=True, **IRON)
    # Landing, five steps and low walls beside them with iron rails, as the survey shows them.
    foot, slab, wall_ = p.low(TU, v0 - 2.9) + 0.02, stone(196, 190, 176), paint(196, 184, 160)
    n, tread = 5, 0.32
    f.blocks([(0.52, 4.5, foot - 1, sill)], 1.0, -0.72, faces="frt", **slab)
    f.blocks([(0.52, 4.5, foot - 1, sill - (sill - foot) / n * (k + 1)) for k in range(n - 1)], [1.0 + tread * (k + 1) for k in range(n - 1)], 0.0, faces="ft", **slab)
    a, z = 1.45, 1.0 + tread * n + 0.1  # the walls run level to here and then down with the steps
    high, low = 0.4, foot + 0.4
    for s in (0.22, 4.8):
        for k, e in enumerate((-0.28, 0.28)):
            quads(b, [[f.at(s + e, foot - 1, x0), f.at(s + e, foot - 1, x1), f.at(s + e, y1, x1), f.at(s + e, y0, x0)][::-1 if k else 1] for x0, y0, x1, y1 in ((-0.1, high, a, high), (a, high, z, low))], **wall_)
        quads(b, [[f.at(s - 0.28, foot - 1, z), f.at(s + 0.28, foot - 1, z), f.at(s + 0.28, low, z), f.at(s - 0.28, low, z)]], **wall_)
        run_ = [f.at(s, high + 0.03, -0.1), f.at(s, high + 0.03, a), f.at(s, low + 0.03, z + 0.05)]
        for q, r in zip(run_, run_[1:]):
            b.beam(q, r, 0.66, 0.09, caps=True, **tone(CAST, 1.05))
    # One rail down the middle, curled over at both ends.
    s, x0, x1 = 2.48, 0.85, 1.05 + tread * n
    rail = lambda x: 0.62 - (sill - foot) * max((x - 0.95) / (tread * n), 0)
    grip = [(x0, rail(x0) - 0.3), (x0 - 0.05, rail(x0) - 0.08), (x0 + 0.06, rail(x0)), (x1 - 0.06, rail(x1)), (x1 + 0.05, rail(x1) - 0.08), (x1, rail(x1) - 0.3)]
    d.tube([f.at(s, h, x) for x, h in grip], 0.022, sides=6, **IRON)
    d.tube([f.at(s, h - 0.58, x) for x, h in ((x0 + 0.1, rail(x0)), (x1 - 0.06, rail(x1)))], 0.014, sides=5, **IRON)
    for x in np.linspace(x0 + 0.1, x1 - 0.06, 14):
        d.beam(f.at(s, rail(x) - 0.72, x), f.at(s, rail(x), x), 0.016, 0.016, up=(1, 0, 0), **IRON)


def _school(p):
    """School wing west of the nave: ashlar with leaded windows towards the avenue, painted brick behind."""
    b, d = p.b, p.d
    west, back, south, turn, north, east = -12.76, -12.05, -4.3, 2.2, 21.0, 3.0
    top, roof_ = 8.98, 8.3
    painted_, coping = brick(202, 186, 158), stone(150, 142, 130)
    dark = (52, 52, 50)
    S = p.face((west, south), (W0, south))
    S.wall(0, S.L, S.lowest(0, S.L) - 1, 4.8, **ROUGH).wall(0, S.L, 4.8, top, **ROUGH)
    S.blocks([(0, S.L, 4.8, 4.92)], 0.05, 0.0, faces="ftb", **CUT)
    for u in (-10.65, -6.9, -3.15):
        for e in (-1, 1):
            c = u + e * 0.58 - west
            S.pane(c - 0.48, c + 0.48, 4.93, 6.5, 0.012, (1, 1), bar=0.06, frame=dark, glass=(38, 44, 48), use=OFFICE, level=0.01, blinds=0.0, color=ROUGH["color"])
            S.pane(c - 0.48, c + 0.48, 1.42, 2.96, 0.012, (1, 2), bar=0.06, frame=dark, use=OFFICE, level=0.02, blinds=0.5, color=ROUGH["color"])
            S.blocks([(c - 0.44, c + 0.44, 6.06, 6.1), (c - 0.44, c + 0.44, 5.3, 5.33)], 0.03, 0.012, faces="ftb", fine=True, **CREAM)
        c = u - west
        S.blocks([(c - 0.11, c + 0.11, 1.42, 2.96), (c - 0.11, c + 0.11, 4.93, 6.5)], 0.04, 0.0, faces="flr", **CUT)
        S.blocks([(c - 1.2, c + 1.2, 6.5, 6.86), (c - 1.2, c + 1.2, 2.96, 3.3)], 0.02, 0.0, faces="f", **CUT)
    W = p.face((west, turn), (west, south))
    W.wall(0, W.L, W.lowest(0, W.L) - 1, top, **ROUGH)
    p.face((back, turn), (west, turn)).wall(0, back - west, -1.5, top, **ROUGH)
    ring = [(west, south), (W0 + 0.05, south), (W0 + 0.05, N0 + 0.6), (-1.0, N0 + 0.6), (-1.0, 5.9), (east, 5.9), (east, north), (back, north), (back, turn), (west, turn)]
    sash_ = sash(1.18, 1.9, frame=(150, 143, 130), use=OFFICE, blinds=0.6)
    for f, cols in ((p.face((back, north), (back, turn)), 6), (p.face((east, north), (back, north)), 5), (p.face((east, 5.9), (east, north)), 5)):
        g = f.lowest(0, f.L)
        f.wall(0, f.L, g - 1, 0.7, **painted_)
        f.win(0, f.L, 0.7, 4.0, 1, cols, sash_ | dict(h=1.3, lift=-0.5), **painted_)
        f.win(0, f.L, 4.0, 7.2, 1, cols, sash_ | dict(lift=-0.1), **painted_)
        f.wall(0, f.L, 7.2, top, **painted_)
    roof(b, ring, roof_, top, 0.3, (214, 212, 206), painted_)
    sweep(b, ccw(ring), [(0, 0), (0.05, 0), (0.05, 0.13), (-0.34, 0.13), (-0.34, 0)], top, **coping)
    b.box(up((-1.5, 10.6), 8.6), (0.3, 0.7, 10.6), **painted_)
    equipment(d, rect(-11, 6, -2.4, 20), roof_, 4, 1.0, big=False)
    # Three low pieces between the nave and the yard, the middle one with a hipped roof.
    for r, h, look in ((rect(-1.0, N0, 1.0, 5.9), 11.0, painted_), (rect(1.0, N0, 3.9, 5.9), 9.4, painted_), (rect(8.9, N0, 13.0, 5.2), 8.35, painted_)):
        house(b, r, -1.5, h, look, (206, 203, 196), 0.2)
    r = rect(3.9, N0, 8.9, 5.0)
    walls(b, r, -1.5, 10.3, **painted_)
    tent(b, r, 10.3, 11.5, 0.25, **ROOF)
    E = p.face((13.0, N0), (13.0, 5.2))
    E.pane(1.4, 2.0, 4.75, 6.75, 0.012, (1, 2), bar=0.06, frame=(120, 114, 104), use=OFFICE, level=0.0, color=painted_["color"])
    return ring


def trinity(p):
    """Rough pale ashlar with stepped buttresses, a carved porch, a square tower with a shingled spire and a bronze cross."""
    _nave(p)
    _south(p)
    _tower(p)
    _portal(p)
    _school(p)
    craggy(p.b, 0, (0.95, 1.65), ROUGH)  # courses of 11 to 17 cm, stones 40 to 80 cm long, as in the photographs
    t = HALF + 0.3
    p.place([(W0, S0), (TU - t, S0), (TU - t, -21.6), (TU + t, -21.6), (TU + t, S0), (E0, S0), (E0, N0), (13.0, N0), (13.0, 5.2), (3.0, 5.9), (3.0, 21.0), (-12.05, 21.0),
             (-12.05, 2.2), (-12.76, 2.2), (-12.76, -4.3), (W0, -4.3)], 29)


# Ornaments -----------------------------------------------------------------------------------------------------------
def _lantern(b):
    """Six-sided iron lantern with amber glass and a pointed cap, on a plate."""
    b.box((0, 0, 0.02), (0.13, 0.5, 0.04), **IRON)
    prism(b, (0, -0.17), 0.085, -0.17, 0.14, 6, color=(178, 104, 34), mat=LAMP, light=0.9, prog=WITH_LAMPS)
    for k in range(6):
        a = (k + 0.5) * np.pi / 3
        x, z = 0.095 * np.cos(a), 0.17 + 0.095 * np.sin(a)
        b.beam((x, -0.2, z), (x, 0.16, z), 0.022, 0.022, up=(1, 0, 0), **IRON)
    prism(b, (0, -0.17), 0.09, -0.27, -0.17, 6, top=0.115, cap=True, **IRON)
    prism(b, (0, -0.17), 0.125, 0.14, 0.4, 6, top=0, **IRON)
    b.beam((0, 0.1, 0.0), (0, 0.1, 0.1), 0.03, 0.03, **IRON)


LANTERN = Stamp(_lantern)
