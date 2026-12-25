"""Glass tubes, bulbs, light boxes and the light they throw, for src/world/Neon.ts.

A Sign is what one switch turns on. A Face is one side of its board, with x to the right and y up from the lower left
corner as its readers see it, and d metres of standoff from the painted sheet. The faces draw their boards into the
ordinary meshes and their tubes into one list here; from that list the light on the board, on the wall beside it and on
the pavement below is summed up segment by segment and baked into a small atlas, so that it is the light of these very
tubes and can blink with them.

beale.neon.bin, gzip, little endian: u32 length of a JSON header, the header, then for all pieces of glass, simplified
ones first: where each starts, counted from the end of the one before (millimetres, zigzag u16 x 3), how far it runs (the
same), centimetres along the tube (i16), radius in hundredths of a millimetre (i16) and kind (u8 x 4: sign, gas, program,
phase); then the vertices of the sheets (56 bytes, see `sheet` in publish) and the steps between their indices (i32).
Bytes of equal rank stand together; records hold the difference to the record before. src/world/neon.decode.ts reads it.
"""
import hashlib
import json
import struct
import zlib

import numpy as np
import shapely
from numba import njit
from PIL import Image, ImageDraw
from scipy.ndimage import grey_closing

import kit
from mesh_format import METAL, PAINT, linear
from common import OUT, RAW, gz

# Switching programs, see neon.vert.glsl
STEADY, CHASE, SWAP, SPELL, FLICKER, TWINKLE, BREATHE, BLINK, CLIMB, STROBE = range(10)

# Kinds of sheets, see neon.sheet.frag.glsl
BOARD, WALL, GROUND, ROOM, PANEL, PICTURE = range(6)

# Colours of lit gas and coated glass, sRGB. Neon itself is orange red; everything else is argon behind phosphor.
GAS = {
    "red": (255, 60, 14), "ruby": (255, 24, 24), "orange": (255, 104, 18), "salmon": (255, 92, 52), "gold": (255, 176, 40), "yellow": (255, 214, 60), "cream": (255, 226, 160),
    "white": (236, 240, 255), "ice": (190, 224, 255), "blue": (44, 84, 255), "sky": (80, 170, 255), "aqua": (60, 240, 232), "green": (36, 255, 92), "lime": (160, 255, 40),
    "pink": (255, 70, 140), "rose": (255, 120, 170), "violet": (140, 60, 255), "lilac": (190, 140, 255), "bulb": (255, 197, 120), "led": (235, 242, 255),
    "magenta": (255, 30, 170), "peri": (104, 112, 255), "pool": (86, 196, 255), "amber": (255, 136, 32), "mint": (84, 255, 126), "clear": (255, 250, 236),
}
NAMES = list(GAS)
FLUX = 170.0  # lumens per metre of tube, for a colour whose strongest channel is 1
# How much of the calculated light a wall shows. Photographs of 2010 and 2016 have dark walls beside the signs: old gas,
# dusty glass and dimmed blue tubes give less than new ones.
WALLS = np.array([0.5, 0.45, 0.32])
# The pavement tells another story: below the band box it is as violet in 2016 as the street lamps make it amber. That takes
# what makers print for new glass, 200 to 1000 lumens a metre by colour, and here the figure for the street itself.
PAVING = 3.5
REST = 0.4  # share of a sign's light that falls farther away than the patches drawn here reach: left to the light map


def gas(name):
    c = linear(GAS[name])
    return c / c.max()


class Shade:
    """A lamp with a hood: it lights only the half of the world it is turned to."""

    def __init__(self, at, aim):
        self.corner, self.normal = np.asarray(at, float), np.asarray(aim, float) / np.linalg.norm(aim)


class Sign:
    all = []

    def __init__(self, key, place, mode="open", lift=1.0, reach=7.0):
        """mode: open (while its house is), dusk (from dusk till the street empties), night (with the street lamps),
        always (never switched off). lift: share of its light that is let fall on walls and ground. reach: how far beside
        it the ground gets that light here; what falls farther away is left to the light map of the city. With 0 the
        ground has its light already, or a photograph shows none."""
        self.key, self.place, self.mode, self.lift, self.reach = key, place, mode, lift, reach
        self.index = len(Sign.all)
        Sign.all.append(self)
        self.tubes, self.faces, self.lamps = [], [], []
        self.floor = None  # height of the pavement below
        self.wall = 1.0  # how strongly the wall beside it is lit, where a photograph shows it

    def tube(self, pts, color, r=0.0075, prog=STEADY, phase=0, face=None):
        """pts: scene points. A single point is a bulb."""
        p = np.asarray(pts, float).reshape(-1, 3)
        self.tubes.append((p, color, r, prog, phase, face))
        return self

    def lamp(self, p, lumens, color="bulb", face=None):
        """Light from a source that is drawn elsewhere, such as a spot over a painted board. face: the board that hides
        it from behind, or simply the direction into which it shines."""
        c = gas(color)
        if isinstance(face, np.ndarray):
            face = Shade(p, face)
        self.lamps.append((np.asarray(p, float), c * lumens / float(c @ [0.2126, 0.7152, 0.0722]), face))
        return self

    def bulbs(self, pts, color="bulb", r=0.026, prog=CHASE, phase=None, face=None, n=3):
        """Bulbs on n circuits in turn, which is what makes a border run."""
        for k, p in enumerate(np.asarray(pts, float).reshape(-1, 3)):
            self.tube([p], color, r, prog, (k % 15) * 16 + 15 if prog == TWINKLE else (k % n) * 16 + n if phase is None else phase, face)
        return self


class Face:
    def __init__(self, sign, fr, corner, right, normal, w, h, wall_left=None, b=None, f=None, k=(1.0, 1.0)):
        """corner: scene point of (0, 0) on the sheet. fr: the front whose block the board is drawn into.

        w, h: the plan the sign is drawn in; k: how much it is stretched to reach the size that was measured.
        """
        self.sign, self.fr, self.k = sign, fr, k
        self.corner, self.right, self.normal = (np.asarray(v, float) for v in (corner, right, normal))
        self.up = np.array([0.0, 1.0, 0.0])
        self.w, self.h, self.wall_left = w, h, wall_left
        self.b, self.f = b or fr.m, f or fr.f
        self.off = np.array([fr.block.origin[0], 0.0, -fr.block.origin[1]])
        self.painted = []  # (shape, colour) in the order in which they cover each other
        self.lights = []  # panels
        self.share = None  # another face with the same layout, whose light can be used again
        self.glow = 1.0  # how strongly its tubes light the board itself
        sign.faces.append(self)

    def u(self, u):
        """x of a point u metres from the wall side."""
        return u if self.wall_left in (True, None) else self.w - u

    def at(self, x, y, d=0.0):
        return self.corner + self.right * (x * self.k[0]) + self.up * (y * self.k[1]) + self.normal * d

    def local(self, x, y, d=0.0):
        return self.at(x, y, d) - self.off

    # Painted sheet ------------------------------------------------------------
    def paint(self, shape, color, d=0.0, thick=0.0, mat=PAINT, light=0.0, fine=False, edge=None, glow=True, back=None, **kw):
        """A flat painted shape in face coordinates, standing d metres before the sheet. back: colour of its rear side, for
        boards that people also see from behind."""
        import mapbox_earcut as earcut

        b = self.f if fine else self.b
        shape = shapely.union_all(list(shape)) if isinstance(shape, (list, tuple)) else shape
        for g in getattr(shape, "geoms", [shape]):
            if g.is_empty or g.geom_type != "Polygon" or g.area < 1e-6:
                continue
            g = shapely.geometry.polygon.orient(g.simplify(0.0022))
            rings = [np.asarray(r.coords)[:-1] for r in [g.exterior, *g.interiors]]
            q = np.concatenate(rings)
            t = earcut.triangulate_float64(q, np.cumsum([len(r) for r in rings]).astype(np.uint32)).reshape(-1, 3)
            e1, e2 = q[t[:, 1]] - q[t[:, 0]], q[t[:, 2]] - q[t[:, 0]]
            t = np.where((e1[:, 0] * e2[:, 1] - e1[:, 1] * e2[:, 0] < 0)[:, None], t[:, ::-1], t)
            p = np.array([self.local(*k, d) for k in q])
            b.add(p, np.tile(self.normal, (len(p), 1)), t, uv=q - q.min(0), color=color, mat=mat, light=light, **kw)
            if back is not None:
                b.add(p - self.normal * thick, np.tile(-self.normal, (len(p), 1)), t[:, ::-1], uv=q - q.min(0), color=back, mat=mat)
            if thick:
                for r in rings:
                    for i in range(len(r)):
                        u, v = r[i], r[(i + 1) % len(r)]
                        b.flat([self.local(*u, d - thick), self.local(*v, d - thick), self.local(*v, d), self.local(*u, d)], [(0, 1, 2, 3)], color=edge or color, mat=mat)
        if glow:
            self.painted.append((shape, color))
        return self

    def text(self, words, x, y, cap, font="archivo-black", color=(230, 230, 224), d=0.006, align="center", spacing=0.0, fine=True, weight=None, width=None, thick=0.0, turn=0.0, arc=None, slant=0.0, **kw):
        """Painted letters; returns their outlines for the tubes. width: squeezes or stretches the line to so many metres.

        arc: (radius, angle in degrees of the middle) sets the letters on a circle around (x, y), reading clockwise, or
        counter-clockwise along its lower half when the radius is negative.
        """
        shapes, wide = kit.text_shape(words, font, cap, weight, spacing, align)
        k = 1.0 if width is None else width / max(wide, 1e-6)
        shapes = [shapely.affinity.scale(g, k, 1.0, origin=(0, 0)) for g in shapes]
        if slant:
            shapes = [shapely.affinity.skew(g, slant, 0, origin=(0, 0)) for g in shapes]
        if arc:
            r, mid = arc
            bent = []
            for g in shapes:
                c = (g.bounds[0] + g.bounds[2]) / 2
                g = shapely.affinity.translate(g, -c, 0)
                a = np.radians(mid) - c / abs(r) if r > 0 else np.radians(mid) + c / abs(r)
                rot = np.degrees(a) - 90 if r > 0 else np.degrees(a) + 90
                foot = abs(r) if r > 0 else abs(r) + 0.0
                g = shapely.affinity.rotate(g, rot, origin=(0, 0))
                bent.append(shapely.affinity.translate(g, foot * np.cos(a), foot * np.sin(a)))
            shapes = bent
        if turn:
            shapes = [shapely.affinity.rotate(g, turn, origin=(0, 0)) for g in shapes]
        shapes = [shapely.affinity.translate(g, x, y) for g in shapes]
        if color is not None:
            self.paint(shapes, color, d, fine=fine, thick=thick, **kw)
        return shapes

    def fit(self, words, x0, y0, x1, y1, font, color, d=0.006, turn=0.0, fine=True, **kw):
        """Letters stretched to fill a box, for lettering that dances."""
        shapes, _ = kit.text_shape(words, font, 1.0)
        a = shapely.union_all(shapes).bounds
        k = ((x1 - x0) / (a[2] - a[0]), (y1 - y0) / (a[3] - a[1]))
        shapes = [shapely.affinity.translate(shapely.affinity.scale(g, *k, origin=(a[0], a[1])), x0 - a[0], y0 - a[1]) for g in shapes]
        if turn:
            shapes = [shapely.affinity.rotate(g, turn, origin=((x0 + x1) / 2, (y0 + y1) / 2)) for g in shapes]
        if color is not None:
            self.paint(shapes, color, d, fine=fine, **kw)
        return shapes

    # Light ----------------------------------------------------------------------
    def line(self, pts, color, r=0.0075, d=0.05, prog=STEADY, phase=0, closed=False):
        p = np.asarray(pts, float)
        if closed:  # the glass ends beside its beginning, with a finger's breadth between the electrodes
            p = np.concatenate([p, p[:1]])
        z = p[:, 2] if p.shape[1] > 2 else np.full(len(p), d)
        self.sign.tube(np.array([self.at(x, y, q) for (x, y), q in zip(p[:, :2], z)]), color, r, prog, phase, self)
        return self

    def outline(self, shapes, color, inset=0.02, r=0.0075, d=0.05, prog=STEADY, phase=0, least=0.10, spell=False, smooth=0.004):
        """Tubes that follow the edge of painted letters, `inset` metres inside it (outside when negative)."""
        shapes = shapes if isinstance(shapes, (list, tuple)) else list(getattr(shapes, "geoms", [shapes]))
        n = len(shapes)
        for k, g in enumerate(shapes):
            g = g.buffer(-inset, join_style="mitre", mitre_limit=2.0) if inset else g
            for q in getattr(g, "geoms", [g]):
                if q.is_empty:
                    continue
                for ring in [q.exterior, *q.interiors]:
                    if ring.length < least:
                        continue
                    c = np.asarray(ring.simplify(smooth * 0.5).coords)[:-1]
                    if len(c) > 2:
                        self.line(c, color, r, d, SPELL if spell else prog, k * 16 + n if spell else phase, closed=True)
        return self

    def script(self, words, x, y, cap, font="yellowtail", color="white", r=0.0075, d=0.05, prog=STEADY, phase=0, align="center", width=None, weight=None, spacing=0.0, turn=0.0, spell=False, slant=0.0):
        """Single stroke letters: the middle line of the letters of a typeface."""
        shapes, wide = kit.text_shape(words, font, cap, weight, spacing, align)
        k = 1.0 if width is None else width / max(wide, 1e-6)
        n = len(shapes)
        for i, g in enumerate(shapes):
            for c in centreline(g, cap):
                c = np.stack([c[:, 0] * k + np.tan(np.radians(slant)) * c[:, 1], c[:, 1]], 1)
                if turn:
                    a = np.radians(turn)
                    c = np.stack([c[:, 0] * np.cos(a) - c[:, 1] * np.sin(a), c[:, 0] * np.sin(a) + c[:, 1] * np.cos(a)], 1)
                self.line(c + [x, y], color, r, d, SPELL if spell else prog, i * 16 + n if spell else phase)
        return self

    def bulbs(self, pts, color="bulb", r=0.026, d=0.03, prog=CHASE, n=3, phase=None):
        self.sign.bulbs([self.at(x, y, d) for x, y in pts], color, r, prog, phase, self, n)
        return self

    def panel(self, shape, color, kcd, d=0.012, prog=STEADY, phase=0):
        """A lit box: opal plastic with lamps behind it. Letters must stand at least a centimetre before it."""
        self.lights.append((shape, color, kcd, d, prog, phase))
        return self


def along(pts, step, closed=False, start=0.5):
    """Evenly spaced points on a line, for bulbs."""
    line = shapely.LinearRing(pts) if closed else shapely.LineString(pts)
    n = max(1, int(round(line.length / step)))
    s = (np.arange(n) + start) / n * line.length if closed or start else np.linspace(0, line.length, n + 1)
    return shapely.get_coordinates(shapely.line_interpolate_point(line, s))


def circle(x, y, r, n=40, a0=0.0, a1=360.0, ry=None):
    a = np.radians(np.linspace(a0, a1, n + 1 if abs(a1 - a0) < 359.9 else n, endpoint=abs(a1 - a0) < 359.9))
    return np.stack([x + r * np.cos(a), y + (ry or r) * np.sin(a)], 1)


def smoothed(pts, rounds=2, closed=False):
    """Rounds the corners of a polyline as bent glass has them."""
    p = np.asarray(pts, float)
    for _ in range(rounds):
        q = np.concatenate([p, p[:1]]) if closed else p
        a, b = q[:-1] * 0.75 + q[1:] * 0.25, q[:-1] * 0.25 + q[1:] * 0.75
        m = np.stack([a, b], 1).reshape(-1, p.shape[1])
        p = m if closed else np.concatenate([p[:1], m, p[-1:]])
    return p


_lines = {}


def centreline(shape, cap):
    """The middle lines of a letter as polylines."""
    from skimage.morphology import skeletonize

    key = (shapely.to_wkb(shape.normalize()), cap)
    if key in _lines:
        return [c.copy() for c in _lines[key]]
    res = cap / 90
    x0, y0, x1, y1 = shape.buffer(res * 4).bounds
    size = (int((x1 - x0) / res) + 1, int((y1 - y0) / res) + 1)
    im = Image.new("L", size, 0)
    d = ImageDraw.Draw(im)
    px = lambda r: [((x - x0) / res, (y - y0) / res) for x, y in r.coords]
    for g in getattr(shape, "geoms", [shape]):
        d.polygon(px(g.exterior), fill=1)
        for h in g.interiors:
            d.polygon(px(h), fill=0)
    sk = skeletonize(np.asarray(im) > 0)
    pts = set(map(tuple, np.argwhere(sk)))
    near = lambda p: [q for q in ((p[0] + i, p[1] + j) for i in (-1, 0, 1) for j in (-1, 0, 1) if i or j) if q in pts]
    # A diagonal step beside a straight one is the same path: keep only the straight one.
    def links(p):
        n = near(p)
        return [q for q in n if abs(q[0] - p[0]) + abs(q[1] - p[1]) == 1 or not any(abs(r[0] - p[0]) + abs(r[1] - p[1]) == 1 and abs(r[0] - q[0]) + abs(r[1] - q[1]) == 1 for r in n)]
    node = {p for p in pts if len(links(p)) != 2}
    seen, paths = set(), []
    for p in list(node) + list(pts):
        if p not in node and (p in seen or any(q in seen for q in links(p))):
            continue
        for q in links(p):
            if (p, q) in seen:
                continue
            path = [p, q]
            seen |= {(p, q), (q, p)}
            while path[-1] not in node and path[-1] != p:
                nxt = [r for r in links(path[-1]) if r != path[-2]]
                if not nxt:
                    break
                seen |= {(path[-1], nxt[0]), (nxt[0], path[-1]), path[-1]}
                path.append(nxt[0])
            paths.append(path)
        seen.add(p)
    stroke = 2 * shape.area / max(shape.length, 1e-6)
    out = []
    for path in paths:
        c = np.array([(x0 + (q + 0.5) * res, y0 + (p + 0.5) * res) for p, q in path])
        free = (len(links(path[0])) < 2) + (len(links(path[-1])) < 2)
        length = float(np.sum(np.hypot(*np.diff(c, axis=0).T)))
        if free and length < stroke * 0.9 and len(paths) > 1:
            continue
        if len(c) > 6:  # take the stairs of the pixels out
            k = np.ones(5) / 5
            pad = np.concatenate([np.repeat(c[:1], 2, 0), c, np.repeat(c[-1:], 2, 0)])
            c = np.stack([np.convolve(pad[:, i], k, "valid") for i in (0, 1)], 1)
        line = shapely.LineString(c).simplify(res * 0.55)
        out.append(np.asarray(line.coords))
    _lines[key] = [c.copy() for c in out]
    return out


# Blades and flat signs ---------------------------------------------------------------
def blade(sign, fr, s, y0, w, h, gap=0.25, thick=0.16, board=None, color=(30, 30, 32), edge=None, mat=PAINT, size=None):
    """A board square to the wall, `gap` metres off it, readable from both directions. Returns its two faces.

    board: outline in (u, y) with u counted from the wall side; a plain rectangle by default. w, h: the plan it is drawn
    in; size: its true width and height, if they are others.
    """
    board = board if board is not None else shapely.box(0, 0, w, h)
    k = (1.0, 1.0) if size is None else (size[0] / w, size[1] / h)
    faces = []
    for side in (-1, 1):
        normal = np.array([fr.t[0], 0.0, -fr.t[1]]) * side
        out = np.array([fr.o[0], 0.0, -fr.o[1]])
        if side < 0:  # read by people walking towards higher s: the wall is on their left
            corner, right, left = fr.world(s - thick / 2, y0, gap), out, True
        else:
            corner, right, left = fr.world(s + thick / 2, y0, gap + w * k[0]), -out, False
        face = Face(sign, fr, corner, right, normal, w, h, wall_left=left, k=k)
        shape = board if left else shapely.affinity.scale(board, -1.0, 1.0, origin=(w / 2, 0))
        face.board = shape
        face.paint(shape, color, 0.0, mat=mat)
        faces.append(face)
    # Rim between the two sheets
    for g in getattr(board, "geoms", [board]):
        r = np.asarray(shapely.geometry.polygon.orient(g).exterior.coords)[:-1] * k
        for i in range(len(r)):
            p, q = r[i], r[(i + 1) % len(r)]
            v = [fr.at(s - thick / 2, y0 + p[1], gap + p[0]), fr.at(s + thick / 2, y0 + p[1], gap + p[0]), fr.at(s + thick / 2, y0 + q[1], gap + q[0]), fr.at(s - thick / 2, y0 + q[1], gap + q[0])]
            fr.m.flat(v, [(0, 1, 2, 3)], color=edge or color, mat=mat)
    faces[1].share = faces[0]
    sign.floor = fr.y
    return faces


def flat_sign(sign, fr, s0, y0, w, h, out=0.15, thick=0.12, board=None, color=(30, 30, 32), edge=None, mat=PAINT):
    """A board parallel to the wall."""
    board = board if board is not None else shapely.box(0, 0, w, h)
    face = Face(sign, fr, fr.world(s0, y0, out), fr.right, fr.face, w, h)
    face.board = board
    face.paint(board, color, 0.0, thick=thick, edge=edge, mat=mat)
    sign.floor = fr.y
    return face


def hangers(fr, s, y0, w, h, gap=0.25, arms=(0.12, 0.92), guys=True, color=(58, 60, 62), stay=1.3):
    """Steel arms from the wall to a blade and wires that keep it from swinging."""
    kw = {"color": color, "mat": PAINT}
    for k in arms:
        y = y0 + h * k
        fr.beam(fr.f, (s, y, 0.0), (s, y, gap + 0.05), 0.07, 0.07, **kw)
        fr.box(fr.f, s - 0.13, s + 0.13, y - 0.13, y + 0.13, 0.0, 0.02, **kw)
    if guys:
        for side in (-1, 1):
            fr.rod(fr.f, [(s, y0 + h * 0.96, gap + w * 0.86), (s + side * min(stay, w * 0.6), y0 + h + 0.35, 0.02)], 0.006, sides=3, color=(120, 122, 122), mat=METAL)


# Light on boards, walls and pavement ---------------------------------------------------
def pieces(sign, step=0.12, face=None, hidden=True, gain=1.0):
    """The tubes of a sign as short pieces: middle, vector, colour flux, program, phase, face. Without `hidden` only the
    glass itself, not its lamps and light boxes. gain: how much stronger tubes and boxes are taken than FLUX says."""
    out = [(p, np.zeros(3), flux, STEADY, 0, fc) for p, flux, fc in sign.lamps if hidden and (face is None or fc is face)]
    for p, color, r, prog, phase, fc in sign.tubes:
        if face is not None and fc is not face:
            continue
        c = gas(color)
        if fc is not None and (p[0] - fc.corner) @ fc.normal < -0.02:
            fc = None  # it stands free between the two faces of its sign and shines to both sides
        if len(p) == 1:
            out.append((p[0], np.zeros(3), c * 60.0 * (r / 0.026) ** 2, prog, phase, fc))
            continue
        d = np.diff(p, axis=0)
        L = np.linalg.norm(d, axis=1)
        for a, v, l in zip(p[:-1], d, L):
            n = max(1, int(np.ceil(l / step)))
            for k in range(n):
                out.append((a + v * (k + 0.5) / n, v / n, c * gain * FLUX * l / n * (r / 0.0075), prog, phase, fc))
    for fc in sign.faces if hidden else ():
        if face is not None and fc is not face:
            continue
        for shape, color, kcd, d, prog, phase in fc.lights:
            c = linear(color) if not isinstance(color, str) else gas(color)
            c = c / max(c.max(), 1e-6)
            x0, y0, x1, y1 = shape.bounds
            nx, ny = max(1, int((x1 - x0) / 0.4)), max(1, int((y1 - y0) / 0.4))
            for i in range(nx):
                for j in range(ny):
                    x, y = x0 + (i + 0.5) * (x1 - x0) / nx, y0 + (j + 0.5) * (y1 - y0) / ny
                    if shape.contains(shapely.Point(x, y)):
                        out.append((fc.at(x, y, 0.06), np.zeros(3), c * gain * kcd * 1000 * np.pi * (x1 - x0) * (y1 - y0) * fc.k[0] * fc.k[1] / nx / ny * 1.3, prog, phase, fc))
    return out


def light_at(points, normals, src):
    """Coloured lux at points from short pieces of tube; the board of a face hides its tubes from behind."""
    if not src:
        return np.zeros((len(points), 3))
    # Summing takes minutes for the whole street, and most signs are the same as in the last run.
    h = hashlib.sha1(np.ascontiguousarray(np.round(points, 4)).tobytes() + np.ascontiguousarray(np.round(normals, 4)).tobytes())
    for q in src:
        h.update(np.round(np.concatenate([q[0], q[1], q[2], q[5].normal if q[5] is not None else (0, 0, 0), q[5].corner if q[5] is not None else (0, 0, 0)]), 5).tobytes())
    kept = RAW / "beale" / "cache" / f"{h.hexdigest()}.npy"
    if kept.exists():
        return np.load(kept).astype(float)
    E = sum_light(points, normals, src)
    kept.parent.mkdir(parents=True, exist_ok=True)
    np.save(kept, E.astype(np.float32))
    return E


def sum_light(points, normals, src):
    face = [(s[5].normal, s[5].corner) if s[5] is not None else (np.zeros(3), np.zeros(3)) for s in src]
    P, V, F = (np.array([s[k] for s in src], float) for k in range(3))
    return _sum_light(np.asarray(points, float), np.asarray(normals, float), P, V, F, np.array([f[0] for f in face], float), np.array([f[1] for f in face], float))


@njit(cache=True, fastmath=True)
def _sum_light(q, n, P, V, F, N, B):
    E = np.zeros((len(q), 3))
    half = np.sqrt((V * V).sum(1)) / 2
    has = (N * N).sum(1) > 0.25
    for i in range(len(q)):
        for j in range(len(P)):
            x, y, z = P[j, 0] - q[i, 0], P[j, 1] - q[i, 1], P[j, 2] - q[i, 2]
            c = x * n[i, 0] + y * n[i, 1] + z * n[i, 2]
            if c <= 0:
                continue
            if has[j] and (q[i, 0] - B[j, 0]) * N[j, 0] + (q[i, 1] - B[j, 1]) * N[j, 1] + (q[i, 2] - B[j, 2]) * N[j, 2] <= -0.01:
                continue
            r2 = max(x * x + y * y + z * z, 1e-8)
            r = np.sqrt(r2)
            w = 1.0
            if half[j] > 0:  # a tube sends nothing along its own line
                a = (x * V[j, 0] + y * V[j, 1] + z * V[j, 2]) / (r * half[j] * 2)
                w = 1.27 * np.sqrt(max(1 - a * a, 0.0))
            # and is a line, not a point: near it the light falls off more slowly
            w *= c / r / (4 * np.pi * (r2 + half[j] * half[j] * 0.6))
            for k in range(3):
                E[i, k] += w * F[j, k]
    return E


class Atlas:
    def __init__(self, width=1024):
        self.width, self.x, self.y, self.row = width, 1, 1, 0
        self.items = []

    def put(self, img):
        h, w = img.shape[:2]
        if self.x + w + 1 > self.width:
            self.x, self.y, self.row = 1, self.y + self.row + 2, 0
        at = (self.x, self.y)
        self.items.append((at, img))
        self.x += w + 2
        self.row = max(self.row, h)
        return at

    def image(self):
        height = 64
        while height < self.y + self.row + 2:
            height *= 2
        out = np.zeros((height, self.width, 3))
        for (x, y), img in self.items:
            h, w = img.shape[:2]
            big = np.pad(img, ((1, 1), (1, 1), (0, 0)), mode="edge")
            out[y - 1:y + h + 1, x - 1:x + w + 1] = big
        return out


class Sheets:
    """Flat things that glow or are lit: vertices for neon.sheet.vert.glsl."""

    def __init__(self):
        self.v, self.i, self.n = [], [], 0

    def add(self, pos, uv, tri, kind, sign, prog=0, phase=0, tint=(1, 1, 1), extra=(0, 0, 0, 0), nrm=(0, 1, 0)):
        pos = np.asarray(pos, float)
        k = len(pos)
        extra = np.broadcast_to(np.asarray(extra, float), (k, 4))
        nrm = np.broadcast_to(np.asarray(nrm, float), (k, 3))
        self.v.append((pos, np.asarray(uv, float), np.broadcast_to(np.asarray(tint, float), (k, 3)), np.broadcast_to([kind, sign, prog, phase], (k, 4)), extra, nrm))
        self.i.append((kind, np.asarray(tri, int).reshape(-1, 3) + self.n))
        self.n += k


def encode_patch(E):
    """Splits light into a picture 0..1 with a gentle curve and its scale."""
    top = float(np.percentile(E.max(-1), 99.7)) or 1e-9
    return np.clip(E / max(top, 1e-9), 0, 1) ** (1 / 2.2), top


def cover(g, nx, ny, x0, y0, res):
    """A polygon as a picture of how much of each square it covers."""
    hole = Image.new("L", (nx * 2, ny * 2), 0)
    h = ImageDraw.Draw(hole)
    px = lambda r: [((x - x0) / res * 2 - 0.5, (y - y0) / res * 2 - 0.5) for x, y in r.coords]
    h.polygon(px(g.exterior), fill=255)
    for q in g.interiors:
        h.polygon(px(q), fill=0)
    return hole.resize((nx, ny), Image.BOX)


def board_albedo(face, nx, ny, x0, y0, res):
    im = Image.new("RGB", (nx, ny), (0, 0, 0))
    for shape, color in face.painted:
        for g in getattr(shape, "geoms", [shape]):
            if not g.is_empty and g.geom_type == "Polygon":
                im.paste(tuple(int(c) for c in color), (0, 0, nx, ny), cover(g, nx, ny, x0, y0, res))
    return linear(np.asarray(im, float))


def boxed(color, kcd):
    """What a light box gives off, kcd/m2."""
    c = linear(color) if not isinstance(color, str) else gas(color)
    return c / max(float(c @ [0.2126, 0.7152, 0.0722]), 1e-3) * kcd


def bake_board(face, atlas, sheets, res=0.025):
    """The glow of a face's own tubes on its painted sheet, one patch per circuit."""
    if face.board is None:  # tubes in a window
        return
    m = face.board.buffer(0)
    x0, y0, x1, y1 = m.bounds
    nx, ny = max(2, int(np.ceil((x1 - x0) / res)) + 1), max(2, int(np.ceil((y1 - y0) / res)) + 1)
    src = pieces(face.sign, 0.05, face)
    if not src:
        return
    groups = {}
    for s in src:
        groups.setdefault(circuit(face, s[3], s[4]), []).append(s)
    gx, gy = np.meshgrid(x0 + np.arange(nx) * res, y0 + np.arange(ny) * res)
    pts = face.corner + gx.reshape(-1, 1) * face.right * face.k[0] + gy.reshape(-1, 1) * face.up * face.k[1]
    albedo = board_albedo(face, nx, ny, x0, y0, res)
    for (prog, phase), part in groups.items():
        P = np.array([s[0] for s in part])
        lx, ly = (P - face.corner) @ face.right / face.k[0], (P - face.corner) @ face.up / face.k[1]
        reach = 0.6
        i0, i1 = max(0, int((lx.min() - reach - x0) / res)), min(nx, int((lx.max() + reach - x0) / res) + 2)
        j0, j1 = max(0, int((ly.min() - reach - y0) / res)), min(ny, int((ly.max() + reach - y0) / res) + 2)
        if i1 - i0 < 2 or j1 - j0 < 2:
            continue
        sel = (gx * 0).astype(bool)
        sel[j0:j1, i0:i1] = True
        E = light_at(pts[sel.reshape(-1)], np.tile(face.normal, (int(sel.sum()), 1)), part).reshape(j1 - j0, i1 - i0, 3)
        lum = E * albedo[j0:j1, i0:i1] / np.pi / 1000  # kcd/m2
        img, top = encode_patch(lum)
        at = atlas.put(img)
        clip = m.intersection(shapely.box(x0 + i0 * res, y0 + j0 * res, x0 + (i1 - 1) * res, y0 + (j1 - 1) * res))
        twins = [face] + [g for g in face.sign.faces if g.share is face]
        for g in twins:
            for q in getattr(clip, "geoms", [clip]):
                if q.geom_type != "Polygon" or q.area < 1e-5:
                    continue
                add_shape(sheets, g, q, lambda x, y: ((x - x0) / res - i0 + at[0], (y - y0) / res - j0 + at[1]), BOARD, prog, phase, top * face.glow, 0.016)


def circuit(face, prog, phase):
    """Chasing lamps and running letters leave a steady average; only what blinks as a whole is kept apart."""
    return (prog, phase) if prog in (SWAP, BLINK, FLICKER, BREATHE) or (prog == SPELL and len(face.painted) < 40) else (STEADY, 0)


def bake_picture(face, atlas, sheets, res=0.08):
    """What a face looks like from far away: the brightness of its tubes averaged over small squares.

    Drawn in place of the tubes in the distance, mirrored on wet asphalt and seen in the windows across the street.
    """
    src = pieces(face.sign, 0.04, face, hidden=False)
    panels = [(g, boxed(color, kcd), circuit(face, prog, phase)) for shape, color, kcd, _, prog, phase in face.lights for g in getattr(shape, "geoms", [shape])]
    if not src and not panels:
        return
    P = np.array([q[0] for q in src]).reshape(-1, 3) - face.corner
    lx, ly = P @ face.right / face.k[0], P @ face.up / face.k[1]
    ends = np.array([g.bounds for g, _, _ in panels]).reshape(-1, 2)
    ax, ay = np.concatenate([lx, ends[:, 0]]), np.concatenate([ly, ends[:, 1]])
    pad = 0.24
    x0, y0, x1, y1 = ax.min() - pad, ay.min() - pad, ax.max() + pad, ay.max() + pad
    nx, ny = int(np.ceil((x1 - x0) / res)) + 1, int(np.ceil((y1 - y0) / res)) + 1
    groups = {}
    for k, q in enumerate(src):
        groups.setdefault(circuit(face, q[3], q[4]), []).append(k)
    for _, _, own in panels:
        groups.setdefault(own, [])
    from scipy.ndimage import gaussian_filter

    for (prog, phase), ks in groups.items():
        img = np.zeros((ny, nx, 3))
        ks = np.array(ks, int)
        mean = np.array([{CHASE: 0.4, SPELL: 0.6 if (prog, phase) == (STEADY, 0) else 1.0, CLIMB: 0.6, TWINKLE: 0.7}.get(src[k][3], 1.0) for k in ks])
        fx, fy = (lx[ks] - x0) / res, (ly[ks] - y0) / res
        i, j = np.floor(fx).astype(int), np.floor(fy).astype(int)
        # A glowing cylinder sends 1 / pi^2 of its flux straight ahead.
        F = np.array([src[k][2] for k in ks]).reshape(-1, 3) * mean[:, None] / np.pi ** 2 / (res * res * face.k[0] * face.k[1]) / 1000
        for di, dj in ((0, 0), (1, 0), (0, 1), (1, 1)):
            w = np.abs(1 - di - (fx - i)) * np.abs(1 - dj - (fy - j))
            np.add.at(img, (np.clip(j + dj, 0, ny - 1), np.clip(i + di, 0, nx - 1)), F * w[:, None])
        for g, light, own in panels:
            if own == (prog, phase) and g.geom_type == "Polygon":
                img += (np.asarray(cover(g, nx, ny, x0, y0, res), float) / 255)[..., None] * light
        img = np.stack([gaussian_filter(img[..., c], 0.85) for c in range(3)], -1)
        img[[0, -1]] = 0
        img[:, [0, -1]] = 0
        code, top = encode_patch(img)
        at = atlas.put(code)
        box = shapely.box(x0, y0, x0 + (nx - 1) * res, y0 + (ny - 1) * res)
        rect = (at[0], at[1], at[0] + nx - 1, at[1] + ny - 1)
        for g in [face] + [g for g in face.sign.faces if g.share is face]:
            add_shape(sheets, g, box, lambda x, y: ((x - x0) / res + at[0], (y - y0) / res + at[1]), PICTURE, prog, phase, top, 0.05, rect)


def add_shape(sheets, face, shape, uv, kind, prog, phase, tint, d, extra=(0, 0, 0, 0)):
    import mapbox_earcut as earcut

    g = shapely.geometry.polygon.orient(shape)
    rings = [np.asarray(r.coords)[:-1] for r in [g.exterior, *g.interiors]]
    q = np.concatenate(rings)
    t = earcut.triangulate_float64(q, np.cumsum([len(r) for r in rings]).astype(np.uint32)).reshape(-1, 3)
    e1, e2 = q[t[:, 1]] - q[t[:, 0]], q[t[:, 2]] - q[t[:, 0]]
    t = np.where((e1[:, 0] * e2[:, 1] - e1[:, 1] * e2[:, 0] < 0)[:, None], t[:, ::-1], t)
    pos = np.array([face.at(*k, d) for k in q])
    sheets.add(pos, [uv(*k) for k in q], t, kind, face.sign.index, prog, phase, np.ones(3) * tint, extra, face.normal)


def bake_wall(sign, atlas, sheets, res=0.22, reach=5.5):
    """Coloured light of a sign on the fronts beside it, cut out around their openings."""
    src = pieces(sign, 0.3)
    if not src:
        return
    P = np.array([s[0] for s in src])
    mid = P.mean(0)
    for fr, holes, albedo, brick, y0, y1 in kit.LIT:
        w0 = fr.world(0, 0, 0)
        s = (mid - w0) @ fr.right
        c = mid[1] - fr.y
        if not 0.02 < (mid - w0) @ fr.face < 7.0 or not -reach < s < fr.length + reach:
            continue
        half = np.array([np.ptp((P - w0) @ fr.right), np.ptp(P[:, 1])]) / 2
        s0, s1 = max(0.0, s - half[0] - reach), min(fr.length, s + half[0] + reach)
        v0, v1 = max(y0, c - half[1] - reach), min(y1, c + half[1] + reach)
        if s1 - s0 < 0.3 or v1 - v0 < 0.3:
            continue
        nx, ny = max(2, int((s1 - s0) / res) + 1), max(2, int((v1 - v0) / res) + 1)
        gx, gy = np.meshgrid(np.linspace(s0, s1, nx), np.linspace(v0, v1, ny))
        pts = w0 + gx.reshape(-1, 1) * fr.right + gy.reshape(-1, 1) * np.array([0, 1.0, 0]) + fr.face * 0.02
        E = light_at(pts, np.tile(fr.face, (len(pts), 1)), src).reshape(ny, nx, 3)
        fade = np.minimum(1, np.minimum.reduce([np.where(s0 > 0, (gx - s0) / 1.2, 1), np.where(s1 < fr.length, (s1 - gx) / 1.2, 1), np.where(v1 < y1, (v1 - gy) / 1.2, 1), np.where(v0 > y0, (gy - v0) / 1.2, 1)]))
        E *= np.clip(fade, 0, 1)[..., None] * WALLS * sign.wall
        if E.max() < 3:
            continue
        img, top = encode_patch(E / 1000)
        at = atlas.put(img)
        shape = shapely.box(s0, v0, s1, v1)
        if holes:
            shape = shape.difference(shapely.union_all(holes))
        a = linear(albedo) / np.pi
        import mapbox_earcut as earcut

        for g in getattr(shape, "geoms", [shape]):
            if g.geom_type != "Polygon" or g.area < 1e-4:
                continue
            g = shapely.geometry.polygon.orient(g)
            rings = [np.asarray(r.coords)[:-1] for r in [g.exterior, *g.interiors]]
            q = np.concatenate(rings)
            t = earcut.triangulate_float64(q, np.cumsum([len(r) for r in rings]).astype(np.uint32)).reshape(-1, 3)
            e1, e2 = q[t[:, 1]] - q[t[:, 0]], q[t[:, 2]] - q[t[:, 0]]
            t = np.where((e1[:, 0] * e2[:, 1] - e1[:, 1] * e2[:, 0] < 0)[:, None], t[:, ::-1], t)
            pos = np.array([fr.world(*k, 0.012) for k in q])
            uv = np.stack([(q[:, 0] - s0) / (s1 - s0) * (nx - 1) + at[0], (q[:, 1] - v0) / (v1 - v0) * (ny - 1) + at[1]], 1)
            ex = np.stack([q[:, 0], q[:, 1] - y0, np.full(len(q), 1.0 if brick else 0.0), np.zeros(len(q))], 1)
            sheets.add(pos, uv, t, WALL, sign.index, STEADY, 0, a * top, ex, fr.face)


def behind(mid, e, n):
    """Points of the ground that a lamp does not reach: those under a house and those with a house before them."""
    if not HOUSES:
        rings = [s["ring"] for key, s in kit.SITE.items() if (s.get("roof") or key in SHUT) and key not in OPEN]
        # Neighbours are joined so that no light falls through the seams.
        HOUSES.append(shapely.union_all([shapely.Polygon(r).buffer(0.15) for r in rings]).buffer(-0.23))
        shapely.prepare(HOUSES[0])
    p = np.stack([np.ravel(e), np.ravel(n)], 1)
    dark = shapely.contains_xy(HOUSES[0], p)
    lamp = np.array([mid[0], -mid[2]])
    if HOUSES[0].contains(shapely.Point(lamp)):
        out = np.array(shapely.shortest_line(shapely.Point(lamp), HOUSES[0].boundary).coords)[1] - lamp
        far = np.linalg.norm(out)
        if far > 1.5:  # the middle of a line of lamps that goes round a corner
            return dark.reshape(np.shape(e))
        lamp = lamp + out * (1 + 0.05 / max(far, 0.01))  # a sign in a window shines out of it
    lines = shapely.linestrings(np.stack([np.broadcast_to(lamp, p.shape), p], 1))
    for cloth, top in kit.SCREENS:
        if mid[1] < top:
            dark |= shapely.intersects(cloth, lines)
    return (dark | shapely.intersects(HOUSES[0], lines)).reshape(np.shape(e))


HOUSES = []
OPEN = ("marquee", "lansky_terrace", "alfreds_patio", "tin_roof_yard")  # roofs and decks that one can walk under
SHUT = ("alfreds_back", "handy_house", "silky_shed")  # houses whose roofs the table does not describe


def clusters(P, size=3.0):
    """Numbers of the lamps that hang close together, so that each group has its own shadow of the houses."""
    left = np.arange(len(P))
    while len(left):
        near = np.hypot(*(P[left] - P[left[0]])[:, [0, 2]].T) < size
        yield left[near]
        left = left[~near]


def bake_floor(sign, atlas, sheets, floor, res=0.35, cell=2.2):
    """The same on the pavement and the street. floor is the Ground of paving.py."""
    src = pieces(sign, 0.4, gain=PAVING)
    if not src or not sign.reach:
        return None
    P = np.array([s[0] for s in src])
    mid = P.mean(0)
    if sign.floor is not None and sign.floor - float(floor(np.array([mid[0]]), np.array([-mid[2]]))[0]) > 1.5:
        return mid  # it hangs over a deck
    x0, x1 = P[:, 0].min() - sign.reach, P[:, 0].max() + sign.reach
    z0, z1 = P[:, 2].min() - sign.reach, P[:, 2].max() + sign.reach
    nx, nz = int((x1 - x0) / res) + 1, int((z1 - z0) / res) + 1
    gx, gz = np.meshgrid(np.linspace(x0, x1, nx), np.linspace(z0, z1, nz))
    y = floor(gx, -gz)
    pts = np.stack([gx, y, gz], -1).reshape(-1, 3)
    up = np.tile([0.0, 1.0, 0.0], (len(pts), 1))
    E = np.zeros((nz, nx, 3))
    for k in clusters(P):
        one = light_at(pts, up, [src[i] for i in k]).reshape(nz, nx, 3)
        # Neither face of a sign lights the strip right below its box; from the ends of the tubes some light gets there.
        E += grey_closing(one, (3, 3, 1)) * ~behind(P[k].mean(0), gx, -gz)[..., None]
    r = np.sqrt(np.maximum(np.abs(gx - (x0 + x1) / 2) / ((x1 - x0) / 2), 0) ** 4 + np.maximum(np.abs(gz - (z0 + z1) / 2) / ((z1 - z0) / 2), 0) ** 4)
    E *= np.clip((1 - r) / 0.35, 0, 1)[..., None]
    if E.max() < 3:
        return mid
    img, top = encode_patch(E / 1000)
    at = atlas.put(img)
    for size in (cell, cell / 2):  # smaller cells where steps between terraces would lift it off the ground
        cx, cz = max(2, int((x1 - x0) / size) + 1), max(2, int((z1 - z0) / size) + 1)
        vx, vz = np.meshgrid(np.linspace(x0, x1, cx), np.linspace(z0, z1, cz))
        vy, gap = floor.drape(vx, -vz)
        if gap < 0.07:
            break
    pos = np.stack([vx, vy, vz], -1).reshape(-1, 3)
    uv = np.stack([(vx - x0) / (x1 - x0) * (nx - 1) + at[0], (vz - z0) / (z1 - z0) * (nz - 1) + at[1]], -1).reshape(-1, 2)
    i = np.arange(cx * cz).reshape(cz, cx)
    a, b, c, d = i[:-1, :-1].ravel(), i[:-1, 1:].ravel(), i[1:, 1:].ravel(), i[1:, :-1].ravel()
    tri = np.concatenate([np.stack([a, d, c], 1), np.stack([a, c, b], 1)])
    sheets.add(pos, uv, tri, GROUND, sign.index, STEADY, 0, np.ones(3) * top, (floor.slack, 0, 0, 0), (0, 1, 0))
    return mid


def rooms(sheets, index):
    """The lit rooms behind the shop windows."""
    for r in kit.Rooms.panes:
        a, w = r["a"], float(np.linalg.norm(r["right"]))
        up = np.array([0, r["h"], 0])
        pos = [a, a + r["right"], a + r["right"] + up, a + up]
        s = index(r["place"], r["look"])
        base = a[1] - r["floor"]
        # All the panes of one front look into the same room
        seed = zlib.crc32(f"{r['place']} {r['look']} {r['face'][0]:.1f}".encode()) % 97 / 97
        sheets.add(pos, [(0, base), (w, base), (w, base + r["h"]), (0, base + r["h"])], [(0, 1, 2), (0, 2, 3)], ROOM, s, STEADY, 0, (w, r["h"], 0), (r["open"], LOOKS.index(r["look"]), seed, base), r["face"])


# What a shop window of each kind gives off on average, kcd/m2: the rooms of src/world/Neon.ts, seen from the pavement
SPILL = {
    "bar": (0.0015, 0.0008, 0.0004), "club": (0.0013, 0.0007, 0.0009), "stage": (0.0014, 0.0006, 0.0012), "shop": (0.0037, 0.0028, 0.0017), "diner": (0.0021, 0.0012, 0.0006),
    "kitchen": (0.0029, 0.0028, 0.0025), "candy": (0.0036, 0.0025, 0.0023), "blue": (0.0003, 0.0006, 0.0013), "museum": (0.0017, 0.0013, 0.0008),
}


@njit(cache=True, fastmath=True)
def _window_light(q, P, N, F):
    """klx on level ground from small pieces of window."""
    E = np.zeros((len(q), 3))
    for i in range(len(q)):
        for j in range(len(P)):
            x, y, z = P[j, 0] - q[i, 0], P[j, 1] - q[i, 1], P[j, 2] - q[i, 2]
            s = -(x * N[j, 0] + y * N[j, 1] + z * N[j, 2])
            if y > 0 and s > 0:
                r2 = x * x + y * y + z * z + 0.04
                for k in range(3):
                    E[i, k] += F[j, k] * y * s / (r2 * r2)
    return E


def spill(atlas, sheets, index, floor, reach=5.0, res=0.3):
    """Light that falls out of the shop windows and open doors of a house onto the pavement before it."""
    groups = {}
    for r in kit.Rooms.panes:
        if r["look"] in SPILL and r["face"][1] == 0:
            groups.setdefault((r["place"], *(int(round(v * 4)) for v in r["face"])), []).append(r)
    out = []
    for (place, *_), panes in groups.items():
        n = panes[0]["face"]
        t = np.array([n[2], 0, -n[0]])
        P, F = [], []
        for r in panes:
            w = np.linalg.norm(r["right"])
            nx, ny = max(1, int(w / 0.5 + 0.5)), max(1, int(r["h"] / 0.5 + 0.5))
            for i in range(nx):
                for j in range(ny):
                    P.append(r["a"] + r["right"] * (i + 0.5) / nx + np.array([0, r["h"] * (j + 0.5) / ny, 0]))
                    F.append(np.array(SPILL[r["look"]]) * w * r["h"] / nx / ny)
        P, F = np.array(P), np.array(F)
        s, o = P @ t, P @ n
        s0, s1, o0, o1 = s.min() - reach * 0.8, s.max() + reach * 0.8, o.min() + 0.05, o.max() + reach
        nx, ny = int((s1 - s0) / res) + 1, int((o1 - o0) / res) + 1
        gs, go = np.meshgrid(np.linspace(s0, s1, nx), np.linspace(o0, o1, ny))
        at = lambda a, b: (a[..., None] * t + b[..., None] * n)
        p = at(gs, go)
        p[..., 1] = floor(p[..., 0], -p[..., 2])
        E = _window_light(p.reshape(-1, 3), P, np.tile(n.astype(float), (len(P), 1)), F).reshape(ny, nx, 3)
        E *= (np.clip((o1 - go) / 2.0, 0, 1) * np.clip(np.minimum(gs - s0, s1 - gs) / 2.0, 0, 1))[..., None]
        if E.max() < 0.0015:
            continue
        img, top = encode_patch(E)
        a = atlas.put(img)
        cx, cy = max(2, int((s1 - s0) / 2.0) + 1), max(2, int((o1 - o0) / 2.0) + 1)
        vs, vo = np.meshgrid(np.linspace(s0, s1, cx), np.linspace(o0, o1, cy))
        v = at(vs, vo)
        v[..., 1] = floor.drape(v[..., 0], -v[..., 2])[0]
        uv = np.stack([(vs - s0) / (s1 - s0) * (nx - 1) + a[0], (vo - o0) / (o1 - o0) * (ny - 1) + a[1]], -1).reshape(-1, 2)
        i = np.arange(cx * cy).reshape(cy, cx)
        q0, q1, q2, q3 = i[:-1, :-1].ravel(), i[:-1, 1:].ravel(), i[1:, 1:].ravel(), i[1:, :-1].ravel()
        tri = np.concatenate([np.stack([q0, q3, q2], 1), np.stack([q0, q2, q1], 1)])
        e1, e2 = v.reshape(-1, 3)[tri[0, 1]] - v.reshape(-1, 3)[tri[0, 0]], v.reshape(-1, 3)[tri[0, 2]] - v.reshape(-1, 3)[tri[0, 0]]
        if np.cross(e1, e2)[1] < 0:
            tri = tri[:, ::-1]
        sheets.add(v.reshape(-1, 3), uv, tri, GROUND, index(place, None), STEADY, 0, np.ones(3) * top, (floor.slack, 0, 0, 0), (0, 1, 0))
        f = F.sum(0) * np.pi * 1000
        c = P.mean(0)
        out.append({"e": round(float(c[0]), 2), "n": round(float(-c[2]), 2), "height": round(float(c[1] - floor(np.array([c[0]]), np.array([-c[2]]))[0]), 2), "kind": f"room {place}", "rgb": [round(float(v), 3) for v in f / f.max()], "lumens": round(float(f @ [0.2126, 0.7152, 0.0722]) * REST)})
    return out


LOOKS = ["bar", "club", "stage", "shop", "diner", "dark", "kitchen", "candy", "blue", "museum"]


def simplify3(p, eps):
    """Ramer-Douglas-Peucker in space: shapely only looks at two coordinates."""
    if len(p) < 3:
        return p
    keep = np.zeros(len(p), bool)
    keep[[0, -1]] = True
    stack = [(0, len(p) - 1)]
    if np.allclose(p[0], p[-1]):
        k = int(np.argmax(np.linalg.norm(p - p[0], axis=1)))
        keep[k] = True
        stack = [(0, k), (k, len(p) - 1)]
    while stack:
        i, j = stack.pop()
        if j - i < 2:
            continue
        a, d = p[i], p[j] - p[i]
        L = np.linalg.norm(d)
        q = p[i + 1:j] - a
        e = np.linalg.norm(q - np.outer(q @ d / max(L * L, 1e-12), d), axis=1) if L > 1e-9 else np.linalg.norm(q, axis=1)
        k = int(np.argmax(e))
        if e[k] > eps:
            k += i + 1
            keep[k] = True
            stack += [(i, k), (k, j)]
    return p[keep]


def records(eps, least=0.004):
    rows = []
    for s in Sign.all:
        for p, color, r, prog, phase, _ in s.tubes:
            c = NAMES.index(color)
            if len(p) == 1:
                rows.append((s.index, *p[0], *p[0], r, c, prog, phase, 0.0))
                continue
            q = simplify3(p, eps)
            length = 0.0
            for a, b in zip(q[:-1], q[1:]):
                L = float(np.linalg.norm(b - a))
                if L < least:
                    continue
                rows.append((s.index, *a, *b, r, c, prog, phase, length))
                length += L
    return np.array(rows, float).reshape(-1, 12)


def planes(a, steps=True):
    """Bytes of equal rank side by side, as differences to the record before."""
    b = np.ascontiguousarray(a).view(np.uint8).reshape(len(a), -1).astype(np.int16)
    return (np.diff(b, axis=0, prepend=np.zeros((1, b.shape[1]), np.int16)) if steps else b).astype(np.uint8).T.tobytes()


def chain(start, end, kind):
    """The pieces of glass, each beginning where the last one of the same sign ended."""
    a, b = start.astype(np.int32), end.astype(np.int32)
    same = np.concatenate([[False], kind[1:, 0] == kind[:-1, 0]])[:, None]
    last = np.where(same, np.concatenate([b[:1], b[:-1]]), 0)
    out = b""
    for step in ((a - last)[:, :3], (b - a)[:, :3]):
        step = ((step + 0x8000) & 0xFFFF) - 0x8000
        zig = (((step << 1) ^ (step >> 31)) & 0xFFFF).astype("<u2")
        out += b"".join(planes(zig[:, k], False) for k in range(3))
    return out + planes(start[:, 3]) + planes(end[:, 3]) + planes(kind)


def publish(floor, extra_lamps=()):
    """Bakes all light and writes beale.neon.bin, beale.glow.webp and the list of ground light for the light map."""
    atlas, sheets = Atlas(), Sheets()
    signs = Sign.all
    where = {}

    def index(place, look):
        """Rooms hang on a switch of their own: the house is open or it is not."""
        key = f"room:{place}"
        if key not in where:
            where[key] = Sign(key, place, "room").index
        return where[key]

    lamps = []
    for s in list(signs):
        for f in s.faces:
            if f.share is None:
                bake_board(f, atlas, sheets)
                bake_picture(f, atlas, sheets)
            for shape, color, kcd, d, prog, phase in f.lights:
                for g in getattr(shape, "geoms", [shape]):
                    add_shape(sheets, f, g, lambda x, y: (x, y), PANEL, prog, phase, boxed(color, kcd), d)
        bake_wall(s, atlas, sheets)
        bake_floor(s, atlas, sheets, floor)
        src = pieces(s, 0.5, gain=PAVING)
        if src:
            F = np.array([q[2] for q in src])
            P = np.array([q[0] for q in src])
            w = F.sum(1, keepdims=True)
            s.centre, s.flux = (P * w).sum(0) / w.sum(), F.sum(0)
            s.radius = float(np.linalg.norm(P - s.centre, axis=1).max())
            c = s.flux / s.flux.max()
            lamps.append({"e": round(float(s.centre[0]), 2), "n": round(float(-s.centre[2]), 2), "height": round(float(s.centre[1] - (s.floor if s.floor is not None else 18.0)), 2), "kind": s.key, "rgb": [round(float(v), 3) for v in c], "lumens": round(float(s.flux @ [0.2126, 0.7152, 0.0722]) * REST * s.lift)})
        else:
            s.centre, s.flux, s.radius = np.zeros(3), np.zeros(3), 0.0
    rooms(sheets, index)
    lamps += spill(atlas, sheets, index, floor)
    for s in signs:
        if not hasattr(s, "centre"):
            s.centre, s.flux, s.radius = np.zeros(3), np.zeros(3), 0.0
    assert len(signs) < 256, "the number of a switch has to fit one byte"
    lamps += list(extra_lamps)
    img = atlas.image()
    Image.fromarray(np.round(img * 255).astype(np.uint8)).save(OUT / "models" / "beale.glow.webp", quality=88, method=6)

    fine, coarse = records(0.0016), records(0.010, 0.02)
    # Positions are stored in millimetres from the middle of their sign.
    def pack(rows):
        c = np.array([s.centre for s in signs])[rows[:, 0].astype(int)]
        a = np.concatenate([(rows[:, 1:4] - c) * 1000, (rows[:, 11:12] * 100) % 32000], 1)
        b = np.concatenate([(rows[:, 4:7] - c) * 1000, rows[:, 7:8] * 1e5], 1)
        return [np.clip(np.round(q), -32767, 32767).astype("<i2") for q in (a, b)] + [np.stack([rows[:, 0], rows[:, 8], rows[:, 9], rows[:, 10]], 1).astype("u1")]

    v = [np.concatenate([p[k] for p in sheets.v]) for k in range(6)]
    # Light on surfaces first, then panels and rooms: light of the same kind may be drawn in any order.
    order = {GROUND: 0, WALL: 1, ROOM: 2, BOARD: 3, PANEL: 4, PICTURE: 5}
    tri = np.concatenate([t for _, t in sorted(sheets.i, key=lambda q: order[q[0]])])
    pictures = sum(t.size for k, t in sheets.i if k == PICTURE)
    H = img.shape[0]
    uv = v[1].copy()
    baked = np.isin(v[3][:, 0], (BOARD, WALL, GROUND, PICTURE))
    uv[baked] = (uv[baked] + 0.5) / [atlas.width, H]
    whole = v[3][:, 0] == PICTURE
    v[4][whole] = (v[4][whole] + 0.5) / [atlas.width, H, atlas.width, H]
    origin = np.array([720.0, 18.0, 595.0])
    sheet = np.zeros(sheets.n, dtype=[("p", "<f4", 3), ("uv", "<f4", 2), ("t", "<f4", 3), ("e", "<f4", 4), ("n", "i1", 4), ("k", "u1", 4)])
    sheet["p"], sheet["uv"], sheet["t"], sheet["e"] = v[0] - origin, uv, v[2], v[4]
    sheet["n"][:, :3] = np.round(v[5] * 127)
    sheet["k"] = v[3]
    tubes = pack(np.concatenate([coarse, fine]))
    head = {
        "origin": origin.tolist(),
        "signs": [{"id": s.key, "place": s.place, "mode": s.mode, "at": [round(float(q), 3) for q in s.centre], "radius": round(s.radius, 2), "flux": [round(float(q), 1) for q in s.flux], "lift": s.lift, "floor": round(float(s.floor if s.floor is not None else floor(np.array([s.centre[0]]), np.array([-s.centre[2]]))[0] if s.radius else 0.0), 3)} for s in signs],
        "gas": [[round(float(q), 4) for q in gas(n)] for n in NAMES],
        "looks": LOOKS,
        "pieces": len(tubes[0]), "coarse": len(coarse), "vertices": len(sheet), "indices": int(tri.size), "pictures": int(pictures),
    }
    text = json.dumps(head, separators=(",", ":")).encode()
    # Numbers no finer than anyone can see, so that their last bits do not fill the file
    sheet["p"] = np.round(sheet["p"] * 1024) / 1024
    fine_ = np.where(sheet["k"][:, :1] == ROOM, 256, 65536)
    sheet["uv"] = np.round(sheet["uv"] * fine_) / fine_
    sheet["t"], sheet["e"] = sheet["t"].astype("f2"), sheet["e"].astype("f2")
    flat = tri.astype(np.int64).reshape(-1)
    data = gz(struct.pack("<I", len(text)) + text + chain(*tubes) + planes(sheet) + planes(np.diff(flat, prepend=0).astype("<i4"), False))
    (OUT / "models" / "beale.neon.bin").write_bytes(data)
    metres = sum(float(np.linalg.norm(np.diff(t[0], axis=0), axis=1).sum()) for s in signs for t in s.tubes if len(t[0]) > 1)
    bulbs = sum(len(t[0]) == 1 for s in signs for t in s.tubes)
    print(f"neon: {len(signs)} switches, {metres:.0f} m of tube, {bulbs} bulbs, {len(coarse)} + {len(fine)} pieces, {len(sheet)} sheet vertices, {tri.size // 3} triangles, atlas {atlas.width} x {H}, {len(data) / 1000:.0f} KB + {(OUT / 'models' / 'beale.glow.webp').stat().st_size / 1000:.0f} KB")
    d = RAW / "beale"
    d.mkdir(parents=True, exist_ok=True)
    (d / "lamps.json").write_text(json.dumps(lamps, indent=0))
    return lamps
