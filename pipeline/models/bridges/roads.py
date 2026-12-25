"""Road decks: cross-sections, girders, bents, lane layouts and lamps shared by the interstate bridges."""
import numpy as np

from . import lines as L
from .kit import *

C, R, LEFT = 0, 1, 2  # a lane line is measured from the centre line, the right curb or the left curb
# Kinds of paint. Hatched strips lie to the right of their offset (to the left of it when measured from the right curb);
# the points of chevrons look back along the deck, those of BACKWARDS look ahead.
WHITE, DASHED, YELLOW, DOTTED, HATCH, CHEVRONS, BACKWARDS, GOLD_HATCH, TIE_ROW, RAIL_LINE = range(10)
WHOLE = 600 * FT  # after so many metres dashes (40 ft), dots (12 ft), stripes (50 ft) and chevrons (20 ft) all begin anew
ALL = -1e4, 1e4
# Road surfaces: linear reflectance in the lanes, and how dark the tyre tracks are. Set by eye against photographs of 2023.
RIVER = (0.172, 0.153, 0.133, 0.8)  # brown-grey slab of the river spans
CITY = (0.262, 0.248, 0.222, 1.0)  # paler, newer concrete east of the arches
RAMP = (0.235, 0.215, 0.183, 0.9)
OLD = (0.150, 0.133, 0.116, 1.0)  # I-55
PLAIN_ROAD = (0.215, 0.197, 0.171, 1.0)
# These two from the aerial photo of June 2025, relative to the deck of I-55
BANK = (0.169, 0.146, 0.125, 1.0)  # I-40 on the embankment in Arkansas
RELIEF = (0.086, 0.084, 0.077, 0.6)  # fresh asphalt on the relief viaduct


class Layouts:
    """Painted lines and colour of the decks, as rows of a table the shader reads. A deck is cut into stretches that
    show the same few lines, so no pixel has to look at more than MOST of them."""

    MOST = 12

    def __init__(self):
        self.rows, self.index = [], {}

    def add(self, lines, tint=PLAIN_ROAD, tracks=(C, 1.2, 3.72, 3)):
        """A line: reference, offset, width, kind, from, to (metres along the deck) and, where it is not parallel to its
        reference, offset and width at the far end. tracks: where tyres have worn the lanes: reference, offset of the
        first lane, width and number of lanes."""
        full = [(*line, *(line[1], line[2])[len(line) - 6:]) for line in lines]
        return Look(self, np.array(full, float).reshape(-1, 8), (*tint, *tracks))

    def row(self, look, lines, base):
        """The number of the row for these lines, measured from `base` metres along the deck."""
        q = lines.copy()
        for i in (4, 5):
            far = np.abs(q[:, i]) > 9e3
            q[:, i] = np.where(far, q[:, i], q[:, i] - base)
        key = (look.colour, tuple(map(tuple, np.round(q, 3).tolist())))
        if key not in self.index:
            if len(q) > self.MOST:
                raise ValueError(f"{len(q)} painted lines on one stretch of road")
            self.index[key] = len(self.rows)
            self.rows.append([list(look.colour), *key[1]])
        return self.index[key]


class Look:
    def __init__(self, owner, lines, colour):
        self.owner, self.lines, self.colour = owner, lines, colour

    def on(self, s0, s1, left, right):
        """Which lines touch a piece of deck: s0, s1 are its ends, left and right its edges there, each a pair of
        distances (from the centre line, inside the right curb, inside the left curb)."""
        got = []
        for i, (ref, a, w, kind, y0, y1, a1, w1) in enumerate(self.lines):
            if y1 <= s0 or y0 >= s1:
                continue
            strip = kind in (HATCH, CHEVRONS, BACKWARDS, GOLD_HATCH)
            for s, e in ((max(s0, y0), 0), (min(s1, y1), 1)):
                k = min(max((s - y0) / (y1 - y0), 0), 1)
                o, wide = a + (a1 - a) * k, w + (w1 - w) * k
                lo, hi = (o, o + wide) if strip else (o - wide / 2, o + wide / 2)
                p, q = sorted((left[e][int(ref)], right[e][int(ref)]))
                if hi > p - 0.25 and lo < q + 0.25:
                    got.append(i)
                    break
        return tuple(got)


def deck(solid, k, layout, surface=ROAD, concrete="deck_concrete", slab=0.25, parapet=(0.81, 0.81), sides=(True, True), edge=0.45, drop=0.45, s0=0.0, under="deck_under", top_steel=None):
    """A slab with its road surface and parapets. k is a loft: centre, right, left curb. parapet: heights right and left."""
    c, r, l = k[:, 0], k[:, 1], k[:, 2]
    s = s0 + L.along(k)
    out = r - l
    out[:, 1] = 0
    wide = np.linalg.norm(out, axis=1)
    out = out / np.maximum(wide[:, None], 1e-6)
    # Strips of at most 820 m keep the texture numbers small; they start on whole dashes, dots and stripes at once
    cuts = [0]
    for i in range(1, len(s)):
        if s[i] - s[cuts[-1]] > 820 or i == len(s) - 1:
            cuts.append(i)
    dr = np.sum((r - c) * out, 1)
    dl = np.sum((c - l) * out, 1)
    refs = lambda x: np.stack([x, dr - x, dl + x], 1)  # from the centre line, inside the right curb, inside the left curb
    for a, b in zip(cuts[:-1], cuts[1:]):
        base = np.floor(s[a] / WHOLE) * WHOLE
        for left, right, xl, xr in ((l, c, -dl, 0 * dr), (c, r, 0 * dr, dr)):
            ql, qr = refs(xl), refs(xr)
            seen = [layout.on(s[i], s[i + 1], ql[i:i + 2], qr[i:i + 2]) for i in range(a, b)]
            i = a
            while i < b:
                j = i + 1
                while j < b and seen[j - a] == seen[i - a]:
                    j += 1
                q = slice(i, j + 1)
                y = s[q] - base
                pos = np.stack([left[q], right[q]], 1)
                uv = np.stack([np.stack([x[q, 0], y, x[q, 1], x[q, 2]], 1) for x in (ql, qr)], 1)
                solid.grid(pos, uv, surface, layout.owner.row(layout, layout.lines[list(seen[i - a])], base))
                i = j

    def strip(p, q, mat, paint, v0, v1):
        for a, b in zip(cuts[:-1], cuts[1:]):
            z = slice(a, b + 1)
            yy = s[z] - np.floor(s[a] / 10) * 10
            uv = np.stack([np.stack([yy, np.full(len(yy), v0)], 1), np.stack([yy, np.full(len(yy), v1)], 1)], 1)
            solid.grid(np.stack([p[z], q[z]], 1), uv, mat, paint)

    for side, h, on in ((1, parapet[0], sides[0]), (-1, parapet[1], sides[1])):
        base = r if side > 0 else l
        o = out * side
        if on:
            pts = [base, base + o * 0.06 + UP * min(h, 0.33), base + o * 0.14 + UP * h, base + o * (edge - 0.04) + UP * h, base + o * edge - UP * drop, base + o * (edge - 0.3) - UP * drop, base + o * (edge - 0.3) - UP * slab]
        else:
            pts = [base, base - UP * slab]
        t = 0.0
        for p, q in zip(pts[:-1], pts[1:]):
            d = float(np.median(np.linalg.norm(q - p, axis=1)))
            strip(*((p, q) if side > 0 else (q, p)), CONCRETE, concrete, *((t, t + d) if side > 0 else (t + d, t)))
            t += d
    a, b = (r if not sides[0] else r + out * (edge - 0.3)) - UP * slab, (l if not sides[1] else l - out * (edge - 0.3)) - UP * slab
    strip(a, b, CONCRETE, under, 0, float(np.median(wide)))


def end_face(solid, k, i, depth, paint, outward):
    """Closes a deck that stops in the air."""
    r, l = k[i, 1], k[i, 2]
    a, b = (l, r) if outward > 0 else (r, l)
    solid.quad(a - UP * depth, b - UP * depth, b, a, CONCRETE, paint)


JERSEY = np.array([[-0.30, 0.0], [-0.30, 0.06], [-0.17, 0.26], [-0.09, 0.80], [0.09, 0.80], [0.17, 0.26], [0.30, 0.06], [0.30, 0.0]])


def barrier(solid, line, paint="barrier", height=0.80, offset=0.0, width=1.0, mat=BARRIER):
    line = np.asarray(line, float)
    right = L.right_of(L.directions(line))
    prof = JERSEY * [width, height / 0.80]
    long = lambda q: np.sum(np.linalg.norm(np.diff(q, axis=0), axis=1))
    # the shader finds slots and foot by the way over the section, so that always adds up to the same length
    solid.sweep(line + right * offset - UP * 0.02, right, prof, mat, paint, caps=True, t_scale=long(JERSEY) / long(prof))


def girders(steel, k, offsets, depth, top, paint="girder", flange=0.5, step=None, cls=BRACE, spans=None, pattern=WEB):
    """I-girders below a deck. offsets: metres from the centre line, or a function of the station's right and left width,
    from one edge to the other."""
    a = L.resample(k, step) if step else k
    c = a[:, 0]
    out = a[:, 1] - a[:, 2]
    out[:, 1] = 0
    out /= np.linalg.norm(out, axis=1, keepdims=True)
    dr = np.sum((a[:, 1] - c) * out, 1)
    dl = np.sum((c - a[:, 2]) * out, 1)
    rows = offsets(dr, dl) if callable(offsets) else [np.full(len(a), o) for o in offsets]
    for i, o in enumerate(rows):
        y = np.where(o >= 0, c[:, 1] + (a[:, 1, 1] - c[:, 1]) * o / dr, c[:, 1] - (a[:, 2, 1] - c[:, 1]) * o / dl)
        p = c + out * o[:, None]
        p[:, 1] = y - top - depth / 2
        steel.bars(p[:-1], p[1:], L.right_of(L.directions(c))[:-1], flange, depth, shape=IBEAM, pat=(pattern, PLAIN, PLAIN), period=1.55, paint=paint, cls=cls, under=0 < i < len(rows) - 1)


def ring(x, z, y, r, n=20):
    t = np.linspace(0, 2 * np.pi, n, endpoint=False)
    return np.stack([x + r * np.cos(t), np.full(n, y), z - r * np.sin(t)], 1)


def column(solid, x, z, y0, y1, r0, r1, paint, n=20, top=True, mat=CONCRETE):
    solid.prism(ring(x, z, y0, r0, n), ring(x, z, y1, r1, n), mat, paint, top=top, smooth=np.ones(n, bool))


def rect(cx, cz, y, a, b, ax=(1, 0), chamfer=0.0):
    """Outline of a rectangle with half sizes a along ax (x, z) and b across it."""
    ax = np.array(ax, float)
    ay = np.array([ax[1], -ax[0]])  # keeps the outline counter-clockwise seen from above
    if chamfer > 0:
        q = [(a, -b + chamfer), (a, b - chamfer), (a - chamfer, b), (-a + chamfer, b), (-a, b - chamfer), (-a, -b + chamfer), (-a + chamfer, -b), (a - chamfer, -b)]
    else:
        q = [(a, -b), (a, b), (-a, b), (-a, -b)]
    return np.array([[cx + ax[0] * u + ay[0] * v, y, cz + ax[1] * u + ay[1] * v] for u, v in q])


def block(solid, cx, cz, y0, y1, a, b, paint, ax=(1, 0), chamfer=0.0, a1=None, b1=None, bottom=True, mat=CONCRETE, course=0.0, top=0.0):
    lower = rect(cx, cz, y0, a, b, ax, chamfer)
    solid.prism(lower, rect(cx, cz, y1, a1 or a, b1 or b, ax, chamfer), mat, paint, bottom=bottom, more=[[course, top]] * len(lower))


def lamp_post(steel, solid, foot, head, paint="lamp_post", lamps=None, candela=2600.0, lamp_paint="lamp_head", cls=MINOR, arm_rise=0.9):
    """A tapered pole with one curved arm and a cobra-head lamp. foot and head are points; the pole stands at the foot."""
    foot, head = np.asarray(foot, float), np.asarray(head, float)
    top = foot + UP * (head[1] - foot[1] - arm_rise)
    level = (head - foot) * [1, 0, 1]
    steel.bars([foot, foot + (top - foot) * 0.45], [foot + (top - foot) * 0.45, top], [1, 0, 0], [0.19, 0.15], [0.19, 0.15], shape=ROUND, paint=paint, cls=cls)
    steel.bars([foot], [foot + UP * 0.35], [1, 0, 0], 0.34, 0.34, shape=BOX, paint=paint, cls=FINE)
    a = [top + level * t + UP * arm_rise * np.sin(t * np.pi / 2) for t in np.linspace(0, 1, 5)]
    steel.path(a, UP, 0.07, 0.07, shape=ROUND, paint=paint, cls=cls)
    f = unit(level)
    steel.bars([head - f * 0.15], [head + f * 0.6], np.cross(f, UP), 0.32, 0.16, shape=BOX, paint=lamp_paint, cls=cls)
    if lamps is not None:
        lamps.append([*(head + f * 0.25 - UP * 0.1).tolist(), candela, foot[1] - 0.9])
