"""The trolley cars of Memphis: Melbourne's W2 with its lowered middle, a small four-wheel car with a raised roof, and the
long car built new in the dress of the 1920s. All can be entered: floors, seats, straps, lamps and panels are there.

The front end is at -z. Heights are above the rail. Shapes follow photographs taken on Main Street between 2007 and 2023.
"""

import numpy as np
import shapely

from kit import ADVERT, BOARDS, BODY, CEILING, CLOTH, DARK, DOOR, FRAME, INNER, INSIDE, IRON, LETTER, NOSE, PANE, POST, RAIL, ROLLSIGN, ROOF, SEAT, SKIN, STRIPE, TREAD, VARNISH, Stock, freight_truck, lamp
from mesh_format import GLASS, LAMP, MATTE, METAL, PAINT, RUBBER, WOOD

poly = shapely.Polygon
BRASS = (176, 138, 66)
IN = dict(mat=VARNISH, ao=0.42)
WARM = (255, 214, 158)

# Bays along the side, from the front: how long, and what: w window, d door with folding leaves, p panel. lamp: height of the
# headlight; red: that of the tail lamps; sign: width, place and height of the destination; line and sash: which paint the thin
# lines and the window frames have.
STEP = 0.46  # height of the step at the end doors
SPECS = {
    "w2": dict(
        half=1.35, floor=0.86, dip=0.52, sill=1.72, head=2.62, eave=2.82, top=3.34, low=0.62, ends=6.95, front=0.80,
        bays="p.10 d.86 p.10 w.80 w.80 w.80 w.80 w.80 p.14 | w.72 d1.10 w.72 w.72 | p.14 w.80 w.80 w.80 w.80 w.80 p.10 d.86 p.10",
        trucks=4.35, base=0.84375, wheel=0.42, roof="arch", boards=True, sign=(1.10, 0.0, 2.775, 0.17), lamp=1.13, red=1.34, line=LETTER, sash=POST,
    ),
    "gomaco": dict(
        half=1.35, floor=0.92, dip=None, sill=1.74, head=2.72, eave=2.98, top=3.50, low=0.66, ends=6.65, front=0.95,
        bays="p.12 d1.12 p.10 w.77 w.77 w.77 w.77 w.77 w.77 w.77 w.77 w.77 w.77 w.77 w.77 w.77 p.10 d1.12 p.12",
        trucks=3.75, base=0.84375, wheel=0.42, roof="arch", boards=False, sign=(0.56, 0.34, 2.49, 0.03), lamp=1.12, red=1.02, line=DOOR, sash=DOOR,
    ),
    "birney": dict(
        half=1.19, floor=0.88, dip=None, sill=1.66, head=2.50, eave=2.76, top=3.16, low=0.72, ends=4.40, front=0.70,
        bays="p.08 d.92 p.10 w.78 w.78 w.78 w.78 w.78 w.78 w.78 p.10 d.92 p.08",
        trucks=0.0, base=1.21875, wheel=0.42, roof="lantern", boards=False, sign=None, lamp=1.24, red=1.08, line=LETTER, sash=POST,
    ),
}


def parse(text, ends):
    """Bays as (kind, from, to, lowered), scaled to fill the length between the end posts."""
    items, low = [], False
    for word in text.split():
        if word == "|":
            low = not low
            continue
        items.append((word[0], float(word[1:]), low))
    k = 2 * ends / sum(w for _, w, _ in items)
    out, z = [], -ends
    for kind, w, low in items:
        out.append((kind, z, z + w * k, low))
        z += w * k
    return out


def plate(m, s, x, z0, z1, y0, y1, thick=0.05, out=BODY | SKIN, inside=True, outside=PAINT):
    """A piece of side wall: painted outside, varnished wood inside."""
    if y1 - y0 < 1e-3:
        return
    a = [(s * x, y0, z0), (s * x, y0, z1), (s * x, y1, z1), (s * x, y1, z0)]
    m.flat(a if s < 0 else a[::-1], [(0, 1, 2, 3)], part=out, mat=outside)
    if inside and m.lod == 0:
        b = [(s * (x - thick), y, z) for _, y, z in a]
        m.flat(b[::-1] if s < 0 else b, [(0, 1, 2, 3)], part=INNER | INSIDE, **IN)
        for za, zb, d in ((z0, z0, -1), (z1, z1, 1)):
            c = [(s * x, y0, za), (s * x, y1, za), (s * (x - thick), y1, za), (s * (x - thick), y0, za)]
            m.flat(c if d * s > 0 else c[::-1], [(0, 1, 2, 3)], part=POST, mat=PAINT)


def pane(m, v, outward, kind=5):
    """Window glass: seen through near by (drawn in its own pass), with a painted room behind it from afar."""
    v = np.asarray(v, float)
    n = np.cross(v[1] - v[0], v[2] - v[0])
    if n @ np.asarray(outward, float) < 0:
        v = v[::-1]
    if m.lod == 0:
        m.glass.append(v)
        return
    n = np.cross(v[1] - v[0], v[2] - v[0])
    m.add(v, np.tile(n / np.linalg.norm(n), (4, 1)), [(0, 1, 2), (0, 2, 3)], uv=[(p[2] + 40 if abs(n[0]) > abs(n[2]) else p[0] + 8, p[1]) for p in v], color=(24, 26, 28), mat=PANE, light=0.045)
    m.g[-1][:, 3] = kind


def window(m, s, x, z0, z1, sill, head, sash=POST):
    """Two sashes, the upper one a little behind the lower."""
    w = 0.045
    if m.lod == 0:
        for y0, y1, back in ((sill, (sill + head) / 2 + 0.02, 0.020), ((sill + head) / 2, head, 0.034)):
            for a, b, c, d in ((z0, z1, y0, y0 + w), (z0, z1, y1 - w, y1), (z0, z0 + w, y0, y1), (z1 - w, z1, y0, y1)):
                m.box((s * (x - back), (c + d) / 2, (a + b) / 2), (0.022, d - c, b - a), part=sash, mat=PAINT)
        m.box((s * (x - 0.015), sill - 0.012, (z0 + z1) / 2), (0.11, 0.03, z1 - z0 + 0.02), part=POST, mat=PAINT)
        # Brass bars at the height of an arm.
        for k in (0.10, 0.19):
            m.rod([(s * (x - 0.055), sill + k, z0), (s * (x - 0.055), sill + k, z1)], 0.007, slot=INSIDE, color=BRASS, mat=METAL)
    pane(m, [(s * (x - 0.028), sill, z0), (s * (x - 0.028), sill, z1), (s * (x - 0.028), head, z1), (s * (x - 0.028), head, z0)], (s, 0, 0))


def entrance(m, s, x, z0, z1, floor):
    """The step behind an end door, with its yellow edge, and the walls of the well it lies in."""
    mid, long = (z0 + z1) / 2, z1 - z0
    m.box((s * (x - 0.21), STEP - 0.03, mid), (0.42, 0.06, long), color=(62, 60, 56), mat=TREAD)
    m.box((s * (x + 0.012), STEP - 0.03, mid), (0.03, 0.07, long), color=(204, 164, 40), mat=PAINT)
    if m.lod:
        return
    deep = x - 0.42
    v = [(s * deep, STEP, z0), (s * deep, STEP, z1), (s * deep, floor, z1), (s * deep, floor, z0)]
    m.flat(v if s < 0 else v[::-1], [(0, 1, 2, 3)], part=INSIDE, color=(120, 116, 108), mat=METAL, ao=0.5)
    for z, d in ((z0, 1), (z1, -1)):
        v = [(s * deep, STEP - 0.1, z), (s * x, STEP - 0.1, z), (s * x, floor, z), (s * deep, floor, z)]
        m.flat(v if d * s > 0 else v[::-1], [(0, 1, 2, 3)], part=INSIDE, color=(96, 92, 86), mat=METAL, ao=0.5)


def door(m, s, x, z0, z1, y0, y1, panel=0.55):
    """Folding leaves with tall panes over a closed panel. They fold together towards their outer posts."""
    if m.lod == 2:
        return pane(m, [(s * (x - 0.02), y0, z0), (s * (x - 0.02), y0, z1), (s * (x - 0.02), y1, z1), (s * (x - 0.02), y1, z0)], (s, 0, 0))
    mid = (z0 + z1) / 2
    for a, b, hinge in ((z0, mid, z0), (mid, z1, z1)):
        leaf = Stock("leaf", m.lod)
        for p, q, c, d in ((a, a + 0.06, y0, y1), (b - 0.06, b, y0, y1), (a, b, y0, y0 + panel), (a, b, y1 - 0.08, y1), (a, b, 1.72, 1.78)):
            leaf.box((s * (x - 0.03), (c + d) / 2, (p + q) / 2), (0.032, d - c, q - p), part=DOOR, mat=PAINT)
        for p, u in zip(leaf.p, leaf.uv):
            p[:, 3] = DOOR | 64
            u[:] = (hinge + 32, 0)
        for g in leaf.g:
            g[:, 3] = 0
        m.p += leaf.p; m.n += leaf.n; m.c += leaf.c; m.g += leaf.g; m.uv += leaf.uv
        m.i += [i + m.count for i in leaf.i]
        m.count += leaf.count
        v = [(s * (x - 0.03), y0 + panel - 0.05, a + 0.05), (s * (x - 0.03), y0 + panel - 0.05, b - 0.05), (s * (x - 0.03), y1 - 0.08, b - 0.05), (s * (x - 0.03), y1 - 0.08, a + 0.05)]
        if m.lod == 0:
            m.folds.append((v if s < 0 else v[::-1], hinge))
        else:
            pane(m, v, (s, 0, 0))


def lining(m, corners, normal, inset=0.07, wide=0.014, slot=LETTER):
    """A thin painted frame inside the edges of a panel. corners: lower left, lower right, upper right, upper left as seen."""
    c = np.asarray(corners, float)
    n = np.asarray(normal, float) / np.linalg.norm(normal)
    u, v = c[1] - c[0], c[3] - c[0]
    U, V = np.linalg.norm(u), np.linalg.norm(v)
    u, v = u / U, v / V
    at = lambda a, b: c[0] + u * a + v * b + n * 0.007
    for a0, a1, b0, b1 in ((inset, U - inset, inset, inset + wide), (inset, U - inset, V - inset - wide, V - inset), (inset, inset + wide, inset + wide, V - inset - wide), (U - inset - wide, U - inset, inset + wide, V - inset - wide)):
        m.flat([at(a0, b0), at(a1, b0), at(a1, b1), at(a0, b1)], [(0, 1, 2, 3)], part=slot, mat=PAINT)


def linings(m, c, bays, base):
    """Frames on the panels between the doors, on both sides."""
    half, sill, low, dip = c["half"], c["sill"], c["low"], c["dip"]
    runs, start = [], None
    for kind, a, b, down in bays:
        if kind == "w":
            if start is None or start[2] != down:
                if start:
                    runs.append(start)
                start = [a, b, down]
            start[1] = b
        elif start:
            runs.append(start)
            start = None
    if start:
        runs.append(start)
    for a, b, down in runs:
        y0, y1 = (dip - 0.10 if down else low), sill - 0.075
        for s in (-1, 1):
            x = s * half
            # Seen from the right side the front is on the right hand.
            v = [(x, y0, b), (x, y0, a), (x, y1, a), (x, y1, b)] if s > 0 else [(x, y0, a), (x, y0, b), (x, y1, b), (x, y1, a)]
            lining(m, v, (s, 0, 0), slot=c["line"])
    return runs


def card(m, corners, normal, words, **kw):
    """An advertising card or a row of them. The picture comes from the shader: uv counts cards, the last byte says how long one is."""
    c = np.asarray(corners, float)
    long, high = np.linalg.norm(c[1] - c[0]), np.linalg.norm(c[3] - c[0])
    m.add(c, np.tile(np.asarray(normal, float) / np.linalg.norm(normal), (4, 1)), [(0, 1, 2), (0, 2, 3)], uv=[(1, 1), (1 + words, 1), (1 + words, 2), (1, 2)], color=(224, 214, 190), mat=ADVERT, **kw)
    m.g[-1][:, 3] = int(np.clip(round(long / words / high * 10), 1, 255))


def seat(m, x, y, z, w, back):
    """Two places on wooden slats with a leather back; the back leans to where it is not looking."""
    d = back
    m.box((x, y + 0.44, z), (w, 0.07, 0.42), part=SEAT | INSIDE, mat=CLOTH, ao=0.55)
    m.beam((x - w / 2, y + 0.70, z + d * 0.25), (x + w / 2, y + 0.70, z + d * 0.25), 0.06, 0.46, up=(0, 1, 0.22 * d), caps=True, part=SEAT | INSIDE, mat=CLOTH, ao=0.6)
    for k in (-1, 1):
        q = x + k * (w / 2 - 0.05)
        m.box((q, y + 0.21, z), (0.045, 0.42, 0.30), color=(40, 38, 36), mat=IRON, part=INSIDE, ao=0.4)
    m.rod([(x + np.sign(-x) * (w / 2 - 0.02), y + 0.93, z + d * 0.26), (x + np.sign(-x) * (w / 2 - 0.16), y + 0.95, z + d * 0.26)], 0.016, slot=INSIDE, color=BRASS, mat=METAL)


def straps(m, x, z0, z1, y):
    """A rod under the ceiling with leather loops."""
    m.rod([(x, y, z0), (x, y, z1)], 0.014, slot=INSIDE, color=BRASS, mat=METAL)
    for z in np.arange(z0 + 0.25, z1 - 0.1, 0.42):
        m.rod([(x, y, z), (x, y - 0.17, z)], 0.012, slot=INSIDE, color=(92, 60, 36), mat=VARNISH)
        m.rod([(x, y - 0.17, z), (x, y - 0.24, z - 0.05), (x, y - 0.30, z), (x, y - 0.24, z + 0.05), (x, y - 0.17, z)], 0.010, slot=INSIDE, color=(206, 198, 178), mat=MATTE)


def basket(m, z, s):
    """The fender of the small car: a basket of iron pipe that would scoop up whoever fell before the wheels."""
    at = lambda y: [(-0.86, y, z + s * 0.10), (-0.66, y, z + s * 0.50), (0.66, y, z + s * 0.50), (0.86, y, z + s * 0.10)]
    if m.lod:
        return m.box((0, 0.30, z + s * 0.48), (1.4, 0.22, 0.03), color=(40, 38, 36), mat=IRON)
    for y in (0.17, 0.31, 0.47):
        m.rod(at(y), 0.016, slot=0, color=(30, 30, 30), mat=IRON)
    for x in np.linspace(-0.66, 0.66, 9):
        m.rod([(x, 0.47, z + s * 0.50), (x, 0.17, z + s * 0.50), (x, 0.13, z + s * 0.12)], 0.009, slot=0, color=(30, 30, 30), mat=IRON)
    for x in (-0.86, 0.86):
        m.rod([(x, 0.47, z + s * 0.10), (x * 0.9, 0.56, z - s * 0.06)], 0.018, slot=0, color=(30, 30, 30), mat=IRON)


def pantograph(m, z, base, wire=5.75, facing=1):
    """One lower arm, one elbow, a light upper frame, and the shoe that slides along the wire."""
    up = (base + wire) / 2 + 0.10
    e = z + facing * 1.25
    dark = dict(color=(34, 34, 36), mat=METAL)
    for s in (-1, 1):
        m.box((s * 0.42, base + 0.06, z), (0.07, 0.10, 1.7), **dark)
        m.beam((s * 0.40, base + 0.12, z - facing * 0.45), (s * 0.16, up, e), 0.055, 0.055, **dark)
        m.beam((s * 0.16, up, e), (s * 0.44, wire - 0.14, z - facing * 0.20), 0.032, 0.032, **dark)
        if m.lod == 0:
            m.cylinder((s * 0.42, base - 0.12, z - 0.7), (s * 0.42, base + 0.03, z - 0.7), 0.06, 8, True, color=(110, 66, 44), mat=PAINT)
            m.cylinder((s * 0.42, base - 0.12, z + 0.7), (s * 0.42, base + 0.03, z + 0.7), 0.06, 8, True, color=(110, 66, 44), mat=PAINT)
    m.beam((-0.18, up, e), (0.18, up, e), 0.06, 0.06, **dark)
    shoe = [(-0.86, wire - 0.18, 0), (-0.66, wire - 0.02, 0), (0.66, wire - 0.02, 0), (0.86, wire - 0.18, 0)]
    for d in (-0.16, 0.16):
        q = [(x, y, z - facing * 0.20 + d) for x, y, _ in shoe]
        for a, b in zip(q, q[1:]):
            m.beam(a, b, 0.05, 0.03, **dark)
    if m.lod == 0:
        for x in (-0.44, 0.44):
            m.beam((x, wire - 0.14, z - facing * 0.20 - 0.16), (x, wire - 0.14, z - facing * 0.20 + 0.16), 0.03, 0.03, **dark)
        m.cylinder((0.0, base + 0.16, z - facing * 0.45), (0.0, base + 0.16, z + facing * 0.35), 0.06, 8, True, color=(120, 118, 112), mat=METAL)


def roof_rings(c, z_end, front):
    """Sections of the roof from end to end: full in the middle, bending down to the brow over the end windows."""
    h, e, t = c["half"], c["eave"], c["top"]
    n = 9
    a = np.linspace(0, np.pi, 2 * n - 1)

    def ring(k, drop, z, width):
        return [((width + 0.05) * np.sign(np.cos(v)) * abs(np.cos(v)) ** 0.62, e - 0.02 - drop * 0.02 + (t - e) * k * np.sin(v) ** 0.9, z) for v in a]

    end = z_end + front
    out = []
    for s in (-1, 1):
        rows = [ring(0.30, 1, s * (end + 0.05), 0.60 * h), ring(0.62, 1, s * (end - 0.12), 0.80 * h), ring(0.84, 0, s * (end - 0.48), 0.95 * h), ring(0.95, 0, s * (end - 1.0), h), ring(1.0, 0, s * (end - 1.7), h)]
        out += rows if s < 0 else rows[::-1]
    return out


def tram(name, lod):
    c = SPECS[name]
    m = Stock(name, lod)
    m.glass, m.folds = [], []
    half, floor, sill, head, eave, top, low, ends, front = (c[k] for k in ("half", "floor", "sill", "head", "eave", "top", "low", "ends", "front"))
    bays = parse(c["bays"], ends)
    dip = c["dip"]
    if lod == 2:
        for s in (-1, 1):
            a = [(s * half, low, -ends), (s * half, low, ends), (s * half, sill, ends), (s * half, sill, -ends)]
            m.flat(a if s < 0 else a[::-1], [(0, 1, 2, 3)], part=BODY | SKIN, mat=PAINT)
            a = [(s * half, head, -ends), (s * half, head, ends), (s * half, eave, ends), (s * half, eave, -ends)]
            m.flat(a if s < 0 else a[::-1], [(0, 1, 2, 3)], part=BODY | SKIN, mat=PAINT)
            pane(m, [(s * half, sill, -ends), (s * half, sill, ends), (s * half, head, ends), (s * half, head, -ends)], (s, 0, 0))
    for s in (-1, 1) if lod < 2 else ():
        for k, (kind, a, b, down) in enumerate(bays):
            y0 = (dip - 0.10 if down else low) if dip else low
            y1 = floor if not down else dip
            if kind == "d":
                if down:
                    plate(m, s, half, a, b, y0, y1, out=STRIPE | SKIN)
                else:
                    entrance(m, s, half, a, b, floor)
                door(m, s, half, a + 0.03, b - 0.03, (y1 if down else STEP) + 0.02, head, 0.55 if down else 0.78)
                plate(m, s, half, a, b, head, eave)
            elif kind == "w":
                plate(m, s, half, a, b, y0, sill)
                window(m, s, half, a + 0.05, b - 0.05, sill, head, c["sash"])
                for p, q in ((a, a + 0.05), (b - 0.05, b)):
                    plate(m, s, half, p, q, sill, head, out=POST | SKIN)
                plate(m, s, half, a, b, head, eave)
            else:
                # Posts beside doors are light down to the step, others only between the windows.
                door_side = k in (0, 2, len(bays) - 3, len(bays) - 1)
                plate(m, s, half, a, b, y0, sill, out=(POST if door_side else BODY) | SKIN)
                plate(m, s, half, a, b, sill, head, out=POST | SKIN)
                plate(m, s, half, a, b, head, eave)
        if lod == 0:
            # Mouldings: belt rail under the windows, a strip along the bottom, the edge of the letter board.
            for y, t in ((sill - 0.05, 0.05), (head + 0.03, 0.03)):
                m.box((s * (half + 0.012), y, 0), (0.030, t, 2 * ends), skip=("-x" if s > 0 else "+x",), part=STRIPE, mat=PAINT)
    # The ends: three facets, each with a window; the middle one carries the lamp, the number and the destination.
    corner, nose = half * (0.58 if name == "w2" else 0.52), ends + front
    for s in (-1, 1):
        pts = [(half, ends), (corner, nose), (-corner, nose), (-half, ends)]
        for k, ((xa, za), (xb, zb)) in enumerate(zip(pts, pts[1:])):
            A, B = np.array([xa, 0, s * za]), np.array([xb, 0, s * zb])
            out = np.array([(xa + xb) / 2, 0, s * (za + zb) / 2]) - (0, 0, s * (ends - 1.0))
            slot = NOSE | SKIN if k == 1 else BODY | SKIN
            q = lambda u, y, off=0.0: A + (B - A) * u + np.array([0, y, 0]) + np.cross(B - A, (0, 1, 0)) / np.linalg.norm(B - A) * off * (1 if s < 0 else -1) * -1

            def face(u0, u1, y0, y1, off=0.0, both=True, **kw):
                v = np.array([q(u0, y0, off), q(u1, y0, off), q(u1, y1, off), q(u0, y1, off)])
                n = np.cross(v[1] - v[0], v[2] - v[0])
                v = v if n @ out > 0 else v[::-1]
                m.flat(v, [(0, 1, 2, 3)], **kw)
                if both and lod == 0:
                    m.flat(v[::-1] - out / np.linalg.norm(out) * 0.03, [(0, 1, 2, 3)], part=INNER | INSIDE, **IN)

            g = 0.055 if k == 1 else 0.10
            base_y = floor - 0.24
            face(0, 1, base_y, sill, part=slot, mat=PAINT)
            face(0, 1, head, eave + 0.02, part=BODY | SKIN, mat=PAINT)
            if lod < 2:
                for u0, u1 in ((0, g), (1 - g, 1)):
                    face(u0, u1, sill, head, part=POST | SKIN, mat=PAINT)
                if k == 1 and name != "w2":
                    face(0.49, 0.51, sill, head, part=POST | SKIN, mat=PAINT)
                v = [q(g, sill), q(1 - g, sill), q(1 - g, head), q(g, head)]
                pane(m, v, out, 6)
                if lod == 0:
                    face(0, 1, sill - 0.04, sill + 0.01, 0.02, False, part=STRIPE, mat=PAINT)
            else:
                pane(m, [q(0, sill), q(1, sill), q(1, head), q(0, head)], out, 6)
        z = s * nose
        lamp(m, (0, c["lamp"], z + s * 0.05), 0.115, s, (255, 236, 200), 5.0)
        m.lamps.append(["head", 0, c["lamp"], z + s * 0.10, s])
        for x in (-corner + 0.10, corner - 0.10):
            y = c["red"]
            lamp(m, (x, y, z + s * 0.03), 0.05, s, (255, 40, 30), 0.0, 1)
            m.lamps.append(["marker", x, y, z + s * 0.06, s])
        if lod < 2:
            if lod == 0:
                m.cylinder((0, c["lamp"], z - s * 0.02), (0, c["lamp"], z + s * 0.05), 0.15, 14, False, part=RAIL, mat=METAL)
                x, y0, y1 = corner * s, floor - 0.24, sill - 0.04
                lining(m, [(-x, y0, z), (x, y0, z), (x, y1, z), (-x, y1, z)], (0, 0, s), 0.06, 0.013, c["line"])
            # Destination, lit from behind.
            if c["sign"]:
                # A box on the brow, or a pane in the top of the window on the car's right.
                w, x, y, f = c["sign"]
                x, f = x * -s, z + s * f
                m.box((x, y + 0.10, f - s * 0.112), (w + 0.08, 0.26, 0.22), color=(30, 30, 32), mat=PAINT)
                v = [(x - w / 2, y, f), (x + w / 2, y, f), (x + w / 2, y + 0.20, f), (x - w / 2, y + 0.20, f)]
                uv = [(8 - w / 2, 7.9), (8 + w / 2, 7.9), (8 + w / 2, 8.1), (8 - w / 2, 8.1)]
                if s < 0:
                    v, uv = v[::-1], [(16 - a, b) for a, b in uv[::-1]]
                m.add(v, np.tile([0, 0, s], (4, 1)), [(0, 1, 2), (0, 2, 3)], uv=uv, color=(18, 18, 18), mat=ROLLSIGN, light=0.06)
                m.g[-1][:, 3] = round(w * 20)  # how much room the words have
            if name == "gomaco" and lod == 0:
                for x in (-0.22, 0.14):
                    lamp(m, (x, eave - 0.12, z + s * 0.03), 0.045, s, (255, 40, 30), 0.0, 1)
            # Bumper and the slatted tray before the wheels.
            bump = poly([(-half * 0.98, ends + 0.05), (-corner - 0.02, nose + 0.16), (corner + 0.02, nose + 0.16), (half * 0.98, ends + 0.05), (half * 0.90, ends - 0.02), (corner - 0.08, nose + 0.02), (-corner + 0.08, nose + 0.02), (-half * 0.90, ends - 0.02)])
            m.slab(shapely.affinity.scale(bump, 1, s, origin=(0, 0)), floor - 0.36, floor - 0.18, axis="y", part=FRAME, mat=PAINT)
            if name == "birney":
                basket(m, z, s)
            else:
                # Slats that hang before the wheels.
                for k in range(3 if lod == 0 else 1):
                    m.box((0, 0.20 + 0.11 * k, z - s * (0.02 + 0.03 * k)), (1.9 - 0.16 * k, 0.07, 0.045), color=(40, 38, 36), mat=IRON)
                for x in (-0.72, 0.72) if lod == 0 else ():
                    m.box((x, 0.36, z - s * 0.08), (0.05, 0.40, 0.05), color=(40, 38, 36), mat=IRON)
            m.coupler(s * (nose - 0.3), s * (nose + 0.14), 0.42, False) if lod == 0 else None
        # Floor of the platform.
        ring = [(half - 0.02, ends), (corner, nose - 0.02), (-corner, nose - 0.02), (-half + 0.02, ends)]
        m.slab(poly([(x, s * z) for x, z in ring]), floor - 0.10, floor, axis="y", part=INSIDE, color=(96, 78, 60), mat=BOARDS, ao=0.5)
    # Roof.
    rings = roof_rings(c, ends, front)
    m.skin(rings if lod == 0 else [r[::4] for r in rings], crease=60, part=ROOF | SKIN, mat=PAINT, caps=(True, True))
    if lod == 0:
        m.skin([[(x * 0.975, y - 0.05, z) for x, y, z in r] for r in rings], crease=60, flip=True, part=CEILING | INSIDE, mat=PAINT, ao=0.5)
    if c["roof"] == "lantern":
        # A raised part along the middle with small panes in its sides.
        L = ends - 0.35
        for s in (-1, 1):
            v = [(s * 0.62, top - 0.09, -L), (s * 0.62, top - 0.09, L), (s * 0.62, top + 0.17, L), (s * 0.62, top + 0.17, -L)]
            m.flat(v if s < 0 else v[::-1], [(0, 1, 2, 3)], part=POST, mat=PAINT)
            for k in range(10 if lod == 0 else 0):
                q = -L + 0.35 + k * (2 * L - 0.7) / 9
                v = [(s * 0.626, top - 0.05, q - 0.26), (s * 0.626, top - 0.05, q + 0.26), (s * 0.626, top + 0.13, q + 0.26), (s * 0.626, top + 0.13, q - 0.26)]
                m.add(v if s < 0 else v[::-1], np.tile([s, 0, 0], (4, 1)), [(0, 1, 2), (0, 2, 3)], uv=[(p[2] + 40, p[1]) for p in (v if s < 0 else v[::-1])], color=(60, 70, 66), mat=PANE, light=0.03)
                m.g[-1][:, 3] = 7
        # Its roof bends down at both ends until it meets the one below; the sides close with it.
        cap = lambda k, down, z: [(x * k, top + y - down, z) for x, y in ((0.72, 0.17), (0.55, 0.27), (0, 0.32), (-0.55, 0.27), (-0.72, 0.17))]
        bend = ((0.0, 1.0, 0.0), (0.28, 0.99, 0.05), (0.52, 0.95, 0.16), (0.74, 0.88, 0.33), (0.88, 0.80, 0.50)) if lod == 0 else ((0.0, 1.0, 0.0), (0.52, 0.95, 0.16), (0.88, 0.80, 0.50))
        rows = [cap(k, d, -L - a) for a, k, d in bend[::-1]] + [cap(k, d, L + a) for a, k, d in bend]
        m.skin(rows, crease=50, part=ROOF | SKIN, mat=PAINT)
        for s in (-1, 1):
            for e in (-1, 1) if lod < 2 else ():
                v = [(s * 0.62, top - 0.30, e * L)] + [(s * 0.62 * k, top + 0.17 - d, e * (L + a)) for a, k, d in bend]
                m.flat(v if s * e > 0 else v[::-1], [tuple(range(len(v)))], part=POST, mat=PAINT)
        base = top + 0.44
    else:
        base = top + 0.20
        if lod < 2:
            for s in (-1, 1):
                # Planks to walk on, resistor boxes between them.
                m.box((s * 0.42, top + 0.10, 0), (0.24, 0.035, 2 * ends - (0.6 if c["boards"] else 3.0)), color=(118, 116, 110), mat=WOOD)
            m.box((0, top + 0.10, 2.6), (0.55, 0.20, 1.5), color=(70, 70, 70), mat=METAL)
            m.box((0, top + 0.08, -3.0), (0.50, 0.16, 1.0), color=(70, 70, 70), mat=METAL)
    pantograph(m, 0.35, base)
    # Below the floor.
    if lod < 2:
        m.box((0, floor - 0.22, 0), (2 * half - 0.5, 0.24, 2 * ends), color=DARK, mat=IRON) if not dip else [m.box((0, floor - 0.22, s * 4.4), (2 * half - 0.5, 0.24, 5.0), color=DARK, mat=IRON) for s in (-1, 1)]
        for x, z, w in ((-0.7, -0.9, 0.9), (0.75, 0.6, 1.3), (-0.72, 1.2, 0.7)) if not dip else ():
            m.box((x, 0.50, z), (0.5, 0.34, w), part=FRAME, mat=PAINT)
    if c["trucks"]:
        if lod:
            for s in (-1, 1):
                freight_truck(m, s * c["trucks"], c["base"], c["wheel"])
        m.marks = dict(trucks=c["trucks"], bogie="truck_t")
    else:
        single_truck(m, c["base"], c["wheel"])
        m.marks = dict(trucks=1.2)
    if lod < 2:
        # The board for advertisements under the forward windows.
        runs = linings(m, c, bays, floor) if lod == 0 else linings(Stock("none"), c, bays, floor)
        a, b, _ = runs[0]
        a, b = (a, min(b - 0.12, a + 4.0)) if dip else (-1.75, 1.60)
        a, y0, y1 = a + 0.12, low + 0.12, sill - 0.13
        if name != "birney":
            for s in (-1, 1):
                x, (p, q) = s * (half + 0.012), (b, a) if s > 0 else (a, b)
                card(m, [(x, y0, p), (x, y0, q), (x, y1, q), (x, y1, p)], (s, 0, 0), 1)
    if lod < 2 and dip:
        # A board on the edge of the roof over the middle door.
        z = next((a + b) / 2 for k, a, b, down in bays if k == "d" and down)
        for s in (-1, 1):
            x, y, w = s * (half + 0.045), eave + 0.115, 1.5
            m.box((x, y, z), (0.05, 0.20, w + 0.08), color=(28, 28, 30), mat=PAINT)
            v = [(x + s * 0.032, y - 0.09, z + s * w / 2), (x + s * 0.032, y - 0.09, z - s * w / 2), (x + s * 0.032, y + 0.09, z - s * w / 2), (x + s * 0.032, y + 0.09, z + s * w / 2)]
            m.add(v, np.tile([s, 0, 0], (4, 1)), [(0, 1, 2), (0, 2, 3)], uv=[(8 - w / 2, 7.9), (8 + w / 2, 7.9), (8 + w / 2, 8.1), (8 - w / 2, 8.1)], color=(18, 18, 18), mat=ROLLSIGN)
            m.g[-1][:, 3] = 30 + 128  # as wide as that, painted and not lit
    if lod == 0:
        interior(m, c, bays, corner, nose)
        # The gong under the platform, mirrors.
        for s in (-1, 1):
            m.lathe([(0.02, 0.60), (0.13, 0.62), (0.15, 0.56)], (-0.4, 0, s * (nose - 0.45)), 10, color=BRASS, mat=METAL)
            m.box((s * (half + 0.16), sill + 0.55, -s * (ends + 0.10)), (0.16, 0.24, 0.04), color=(28, 28, 30), mat=RUBBER)
    m.marks["wire"] = 5.75
    m.marks["doors"] = [[s * half, (dip or floor) if k == "d" and d else floor, (a + b) / 2] for s in (-1, 1) for k, a, b, d in bays if k == "d"]
    m.marks["eye"] = [0.0, (floor + 1.62), -ends * 0.72]
    return m


def single_truck(m, base, r):
    """The four-wheel truck of the small car: long side bars with leaf springs."""
    if m.lod == 2:
        return m.box((0, 0.42, 0), (1.9, 0.6, 3.6), skip=("+y",), color=(44, 40, 36), mat=IRON)
    for s in (-1, 1):
        m.axle(s * base, r, 0.92, 16)
        m.box((s * 0.95, 0.44, 0), (0.09, 0.16, 3.9), part=FRAME, mat=IRON)
        for k in (-1, 1):
            m.box((s * 0.95, r, k * base), (0.18, 0.28, 0.30), part=FRAME, mat=IRON)
            if m.lod == 0:
                for j in range(4):
                    m.box((s * 0.95, 0.60 + 0.03 * j, k * (base + 0.55)), (0.09, 0.022, 0.95 - 0.18 * j), part=FRAME, mat=IRON)
                    m.box((s * 0.95, 0.60 + 0.03 * j, k * (base - 0.55)), (0.09, 0.022, 0.95 - 0.18 * j), part=FRAME, mat=IRON)
    return m


def interior(m, c, bays, corner, nose):
    half, floor, sill, head, eave, top, ends = (c[k] for k in ("half", "floor", "sill", "head", "eave", "top", "ends"))
    dip = c["dip"]
    x = half - 0.06
    boards = dict(part=INSIDE, color=(110, 82, 58), mat=BOARDS, ao=0.45)
    low = [(a, b) for _, a, b, d in bays if d]
    d0, d1 = (low[0][0], low[-1][1]) if low else (0.0, 0.0)
    for a, b, y in ((-ends, d0, floor), (d1, ends, floor), (d0, d1, dip)) if dip else ((-ends, ends, floor),):
        m.flat([(-x, y, b), (x, y, b), (x, y, a), (-x, y, a)], [(0, 1, 2, 3)], **boards)
    if dip:
        for z, s in ((d0, 1), (d1, -1)):
            v = [(-x, dip, z), (x, dip, z), (x, floor, z), (-x, floor, z)]
            m.flat(v if s > 0 else v[::-1], [(0, 1, 2, 3)], part=INNER | INSIDE, **IN)
    # Partitions with an opening in the middle: behind the platforms, and at the lowered part.
    walls = [bays[2][2], bays[-3][1]] + ([d0, d1] if dip else [])
    for z in walls:
        for s in (-1, 1):
            p = [(s * x, floor), (s * x, eave + 0.10), (s * 0.40, top - 0.16), (s * 0.40, floor)]
            shape = poly(p) - shapely.box(*sorted((s * 0.50, s * (x - 0.08)))[:1], sill, sorted((s * 0.50, s * (x - 0.08)))[1], head)
            m.slab(shape, z - 0.02, z + 0.02, axis="z", part=INNER | INSIDE, **IN)
            m.rod([(s * 0.40, floor, z), (s * 0.40, top - 0.2, z)], 0.02, slot=INSIDE, color=BRASS, mat=METAL)
        m.slab(poly([(-0.40, 2.62), (0.40, 2.62), (0.40, top - 0.16), (0.0, top - 0.08), (-0.40, top - 0.16)]), z - 0.02, z + 0.02, axis="z", part=INNER | INSIDE, **IN)
    # Seats: pairs on both sides of the aisle in the saloons, benches along the walls where the floor is low.
    rooms = [(walls[0], d0), (d1, walls[1])] if dip else [(walls[0], walls[1])]
    wide = 0.86 if half > 1.3 else 0.74
    for a, b in rooms:
        n = int((b - a - 0.25) / 0.78)
        pitch = (b - a - 0.15) / n
        for k in range(n):
            z = a + 0.10 + (k + 0.5) * pitch
            for s in (-1, 1):
                seat(m, s * (x - wide / 2 - 0.02), floor, z, wide, 1 if (a + b) / 2 <= 0 or not dip else -1)
        for s in (-1, 1):
            straps(m, s * 0.44, a + 0.1, b - 0.1, min(top - 0.42, 2.92))
            # Cards above the windows. Seen from inside the right wall runs from front to back.
            lo, hi, (p, q) = (s * (x - 0.02), head + 0.05), (s * (x - 0.13), eave + 0.16), (a + 0.05, b - 0.05) if s > 0 else (b - 0.05, a + 0.05)
            card(m, [(*lo, p), (*lo, q), (*hi, q), (*hi, p)], (-s, -0.35, 0), max(2, round((b - a) / 0.78)), part=INSIDE, ao=0.5)
    if dip:
        for s in (-1, 1):
            for a, b in ((d0 + 0.08, bays[[i for i, q in enumerate(bays) if q[3] and q[0] == "d"][0]][1] - 0.04), (bays[[i for i, q in enumerate(bays) if q[3] and q[0] == "d"][0]][2] + 0.04, d1 - 0.08)):
                m.box((s * (x - 0.21), dip + 0.44, (a + b) / 2), (0.40, 0.07, b - a), part=SEAT | INSIDE, mat=CLOTH, ao=0.55)
                m.box((s * (x - 0.03), dip + 0.76, (a + b) / 2), (0.05, 0.46, b - a), part=SEAT | INSIDE, mat=CLOTH, ao=0.55)
                m.box((s * (x - 0.36), dip + 0.21, (a + b) / 2), (0.03, 0.40, b - a), part=INNER | INSIDE, **IN)
    # Bare bulbs along the ceiling, and one over each platform.
    n = 7 if half > 1.3 else 5
    y = top - 0.13
    m.marks["bulbs"] = []
    for z in [*np.linspace(walls[0] + 0.5, walls[1] - 0.5, n), -ends - 0.1, ends + 0.1]:
        yy = y if abs(z) < ends else y - 0.12
        m.lathe([(0.0, yy - 0.10), (0.035, yy - 0.075), (0.042, yy - 0.045), (0.022, yy)], (0, 0, z), 8, color=WARM, mat=LAMP, light=9.0)
        m.lathe([(0.03, yy - 0.01), (0.06, yy + 0.03)], (0, 0, z), 8, color=BRASS, mat=METAL, part=INSIDE)
        m.marks["bulbs"].append([0.0, yy - 0.08, z])
    # What the driver holds, at both ends: controller with its brass handle, brake valve, stool, gong pedal.
    for s in (-1, 1):
        z = s * (nose - 0.34)
        m.box((-0.36, floor + 0.50, z), (0.30, 1.0, 0.26), part=INSIDE, color=(44, 60, 50), mat=PAINT, ao=0.6)
        m.cylinder((-0.36, floor + 1.0, z), (-0.36, floor + 1.05, z), 0.15, 12, True, color=BRASS, mat=METAL, part=INSIDE)
        m.beam((-0.36, floor + 1.08, z), (-0.20, floor + 1.08, z - s * 0.12), 0.03, 0.03, caps=True, color=BRASS, mat=METAL, part=INSIDE)
        m.cylinder((0.30, floor, z), (0.30, floor + 1.0, z), 0.03, 8, False, color=(60, 60, 58), mat=METAL, part=INSIDE)
        m.beam((0.30, floor + 1.02, z), (0.14, floor + 1.02, z - s * 0.14), 0.03, 0.03, caps=True, color=BRASS, mat=METAL, part=INSIDE)
        m.cylinder((0.0, floor, s * (nose - 0.85)), (0.0, floor + 0.62, s * (nose - 0.85)), 0.025, 8, False, color=(60, 60, 58), mat=METAL, part=INSIDE)
        m.cylinder((0.0, floor + 0.62, s * (nose - 0.85)), (0.0, floor + 0.68, s * (nose - 0.85)), 0.17, 12, True, part=SEAT | INSIDE, mat=CLOTH)
        m.box((0.62, floor + 0.55, z + s * 0.05), (0.26, 0.50, 0.24), color=(150, 150, 146), mat=METAL, part=INSIDE, ao=0.6)  # fare box


def glass(name):
    """The panes of a car as a model of their own, for the pass that blends."""
    car = tram(name, 0)
    m = Stock(f"{name}.glass")
    for v in car.glass:
        v = np.asarray(v, float)
        n = np.cross(v[1] - v[0], v[2] - v[0])
        m.add(v, np.tile(n / np.linalg.norm(n), (4, 1)), [(0, 1, 2), (0, 2, 3)], color=(180, 196, 190), mat=GLASS)
    for v, hinge in car.folds:
        v = np.asarray(v, float)
        n = np.cross(v[1] - v[0], v[2] - v[0])
        m.add(v, np.tile(n / np.linalg.norm(n), (4, 1)), [(0, 1, 2), (0, 2, 3)], color=(180, 196, 190), mat=GLASS, part=64, uv=[(hinge + 32, 0)] * 4)
        m.g[-1][:, 3] = 0
    return m


TROLLEYS = {name: tram for name in SPECS}
TRUCKS = {"truck_t": lambda: freight_truck(Stock("truck_t"), 0.0, 0.84375, 0.42)}
