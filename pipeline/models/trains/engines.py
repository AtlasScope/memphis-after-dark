"""Locomotives: two kinds of six-axle road engines, the four-axle engine of the yards, and Amtrak's new passenger engine.

Outlines follow published side views; panels, grilles, pipes and rails are placed as on photographs of the types. The
front is at -z. `Z` are the stations along the car, metres from its middle.
"""

import numpy as np
import shapely

from kit import BODY, BULB, DARK, FRAME, GRILLE, IRON, NOSE, PANE, ROOF, SKIN, STRIPE, TREAD, Stock, coach_truck, engine_truck, lamp, switcher_truck
from mesh_format import ALWAYS, GLASS, MATTE, METAL, PAINT, RUBBER

GLAZE = (18, 21, 24)
WHITE = (255, 250, 238)
box = shapely.box


def hood(half, y0, y1, corner=0.16):
    """Cross-section of an engine hood with rounded upper edges."""
    c = corner
    right = [(half, y0), (half, y1 - c), (half - c * 0.3, y1 - c * 0.3), (half - c, y1)]
    return right + [(-x, y) for x, y in right[::-1]]


def across(section, z, squeeze=1.0, lift=0.0):
    return [(x * squeeze, y + lift, z) for x, y in section]


def window(m, pts, frame=0.03, color=GLAZE):
    """A pane in a rubber seal, standing a little proud so that it never sinks into the sheet behind it."""
    p = np.asarray(pts, float)
    n = np.cross(p[1] - p[0], p[2] - p[0])
    n /= np.linalg.norm(n)
    c = p.mean(0)
    if m.lod == 0:
        o = p + (p - c) / np.linalg.norm(p - c, axis=1, keepdims=True) * frame * 1.4
        m.flat(o + n * 0.010, [tuple(range(len(p)))], color=(22, 22, 22), mat=RUBBER)
    return m.flat(p + n * 0.018, [tuple(range(len(p)))], color=color, mat=GLASS, light=0.02, prog=ALWAYS)


def deck(m, z0, z1, y, half=1.52, sill=0.46, inset=0.34):
    """The frame all stands on: walkway, side sill, and the steps at its corners."""
    m.box((0, y - 0.03, (z0 + z1) / 2), (2 * half, 0.06, z1 - z0), part=FRAME, mat=TREAD)
    for s in (-1, 1):
        m.slab(shapely.Polygon([(z0, y - 0.05), (z1, y - 0.05), (z1, y - sill * 0.55), (z1 - 1.2, y - sill), (z0 + 1.2, y - sill), (z0, y - sill * 0.55)]), *sorted((s * (half - 0.04), s * half)), part=STRIPE | SKIN, mat=PAINT)
    if m.lod < 2:
        m.box((0, y - sill * 0.7, (z0 + z1) / 2), (2 * (half - inset), sill * 0.9, z1 - z0 - 0.6), skip=("+y",), part=FRAME, mat=IRON)


def steps(m, z, out, y, half=1.50):
    """Stairwell at a corner: four treads between two plates."""
    if m.lod > 1:
        return
    s = np.sign(out)
    for k in (-1, 1):
        x = k * (half - 0.20)
        for i in range(4):
            m.box((x, 0.42 + i * (y - 0.42) / 4, z + s * 0.10 * (3 - i) / 3), (0.40, 0.04, 0.26), part=FRAME, mat=TREAD)
        if m.lod == 0:
            m.rod([(k * half, 0.50, z + s * 0.24), (k * half, y + 0.85, z + s * 0.12)], 0.018)
            m.rod([(k * half, 0.62, z - s * 0.20), (k * half, y + 1.0, z - s * 0.20)], 0.018)


def walk_rails(m, z0, z1, y, half=1.50, every=1.5):
    """Handrail of the walkways, on stanchions."""
    if m.lod:
        return
    n = max(1, int(round((z1 - z0) / every)))
    for s in (-1, 1):
        x = s * half
        m.rod([(x, y + 1.04, z0), (x, y + 1.04, z1)], 0.018)
        for z in np.linspace(z0, z1, n + 1):
            m.rod([(x, y - 0.20, z), (x, y + 1.04, z)], 0.016)


def end_rails(m, z, y, half=1.45, gap=0.45):
    if m.lod:
        return
    for s in (-1, 1):
        m.rod([(s * half, y, z), (s * half, y + 1.02, z), (s * gap, y + 1.02, z), (s * gap, y, z)], 0.018)
    m.rod([(-gap, y + 0.86, z), (0, y + 0.70, z), (gap, y + 0.86, z)], 0.010, slot=0, color=(120, 118, 112), mat=METAL)


def doors(m, x, z0, z1, y0, y1, width=0.78, louvre=()):
    """A row of engine-room doors on the side of the hood, with latches; some of them slotted."""
    if m.lod:
        return
    n = max(1, int(round((z1 - z0) / width)))
    w = (z1 - z0) / n
    for s in (-1, 1):
        for i in range(n):
            z = z0 + (i + 0.5) * w
            m.box((s * (x + 0.004), (y0 + y1) / 2, z), (0.012, y1 - y0 + 0.02, w - 0.012), skip=("-x" if s > 0 else "+x",), color=(14, 13, 12), mat=RUBBER)
            m.box((s * (x + 0.012), (y0 + y1) / 2, z), (0.024, y1 - y0, w - 0.045), skip=("-x" if s > 0 else "+x",), part=BODY | SKIN, mat=GRILLE if i in louvre else PAINT)
            m.box((s * (x + 0.035), (y0 + y1) / 2 - 0.1, z + (w / 2 - 0.10) * (1 if i % 2 else -1)), (0.03, 0.14, 0.03), part=BODY | SKIN, mat=PAINT)


def grille(m, x, z0, z1, y0, y1, slope=0.0):
    """Radiator or air intake: dark slots in a frame. slope: how far the upper edge stands out beyond the lower."""
    for s in (-1, 1):
        v = np.array([(s * (x + 0.02), y0, z0), (s * (x + 0.02), y0, z1), (s * (x + slope + 0.02), y1, z1), (s * (x + slope + 0.02), y1, z0)])
        m.add(v, np.tile(np.array([s * (y1 - y0), -slope, 0]) / np.hypot(y1 - y0, slope), (4, 1)), [(0, 2, 1), (0, 3, 2)] if s > 0 else [(0, 1, 2), (0, 2, 3)], uv=[(0, 0), (z1 - z0, 0), (z1 - z0, y1 - y0), (0, y1 - y0)], color=(38, 38, 38), mat=GRILLE)


def fan(m, z, y, r=0.62, x=0.0):
    """Roof fan under its grille."""
    if m.lod > 1:
        return
    n = 16 if m.lod == 0 else 8
    m.lathe([(r + 0.05, y - 0.02), (r + 0.05, y + 0.14), (r, y + 0.16), (r, y + 0.10)], (x, 0, z), n, part=ROOF | SKIN, mat=PAINT)
    m.lathe([(r, y + 0.10), (0.0, y + 0.10)], (x, 0, z), n, color=(30, 30, 30), mat=GRILLE)
    m.lathe([(0.17, y + 0.10), (0.15, y + 0.17), (0, y + 0.18)], (x, 0, z), 8, part=ROOF | SKIN, mat=PAINT)


def horn(m, at):
    if m.lod:
        return
    x, y, z = at
    m.box((x, y + 0.05, z), (0.5, 0.06, 0.10), color=(70, 68, 64), mat=METAL)
    for k, (dx, long) in enumerate(((-0.18, 0.42), (0.0, 0.52), (0.18, 0.36))):
        s = 1 if k == 1 else -1
        m.cylinder((x + dx, y + 0.13, z), (x + dx, y + 0.13, z + s * long), 0.02, 8, True, r1=0.085, color=(96, 92, 84), mat=METAL)


def tank(m, z0, z1, y0, y1, half=1.42):
    """Fuel tank between the trucks, its lower edges cut off."""
    c = 0.30
    right = [(half * 0.55, y0), (half - 0.05, y0 + c), (half, y0 + c + 0.1), (half, y1)]
    ring = right + [(-x, y) for x, y in right[::-1]]
    m.skin([across(ring, z0), across(ring, z1)], part=FRAME, mat=PAINT)
    for z, s in ((z0, -1), (z1, 1)):
        m.lid(across(ring, z), s, part=FRAME, mat=PAINT)
    m.box((0, y0 + 0.01, (z0 + z1) / 2), (half * 1.1, 0.02, z1 - z0), color=DARK, mat=IRON)
    if m.lod == 0:
        for s in (-1, 1):
            m.cylinder((s * (half - 0.02), y0 + 0.62, z0 + 0.5), (s * (half + 0.05), y0 + 0.62, z0 + 0.5), 0.09, 10, True, color=(190, 60, 40), mat=PAINT)
            m.cylinder((s * (half - 0.30), y1 + 0.10, z0 + 0.4), (s * (half - 0.30), y1 + 0.10, z1 - 0.4), 0.17, 10, True, part=FRAME, mat=PAINT)


def pilot(m, z, y, plow=True):
    """End plate with the snow plough, hoses and uncoupling lever. z: its face; the car is on the other side."""
    s = np.sign(z)
    if m.lod > 1:
        return m.box((0, y * 0.55, z - s * 0.05), (2.9, y * 0.8, 0.10), part=FRAME, mat=PAINT)
    m.slab(box(-1.46, 0.62, 1.46, y) - box(-0.24, 0.6, 0.24, 1.16), *sorted((z - s * 0.06, z)), axis="z", part=FRAME, mat=PAINT)
    if plow:
        v = np.array([(-1.40, 0.10, z + s * 0.05), (0, 0.10, z + s * 0.42), (1.40, 0.10, z + s * 0.05), (1.40, 0.68, z + s * 0.02), (0.24, 0.68, z + s * 0.16), (-0.24, 0.68, z + s * 0.16), (-1.40, 0.68, z + s * 0.02)])
        for q in ((0, 1, 5, 6), (1, 2, 3, 4), (1, 4, 5)):
            f = v[list(q)]
            n = np.cross(f[1] - f[0], f[2] - f[0])
            m.flat(f if n[2] * s > 0 else f[::-1], [tuple(range(len(q)))], part=FRAME, mat=PAINT)
            m.flat((f if n[2] * s < 0 else f[::-1]) - (0, 0, s * 0.02), [tuple(range(len(q)))], part=FRAME, mat=PAINT)
    if m.lod == 0:
        m.rod([(-1.40, 0.98, z + s * 0.10), (-0.3, 1.0, z + s * 0.10), (0.3, 1.0, z + s * 0.10), (1.40, 0.98, z + s * 0.10)], 0.016)
        for k in (-0.85, -0.72, -0.60, 0.60, 0.72, 0.85):
            m.rod([(k, 1.06, z), (k, 0.96, z + s * 0.13), (k, 0.50, z + s * 0.17)], 0.022, slot=0, color=(22, 22, 22), mat=RUBBER)


def cab(m, z0, z1, y, top, nose_z, nose_top, half=1.55, rake=0.42):
    """Wide-nosed safety cab: the nose narrows to the front, two windshields, number boards above them, side windows."""
    roof = [(half, y), (half, top - 0.42), (half - 0.16, top - 0.12), (half - 0.55, top)]
    ring = roof + [(-a, b) for a, b in roof[::-1]]
    m.skin([across(ring, z0), across(ring, z1)], part=BODY | SKIN, mat=PAINT, cols={k: dict(part=ROOF | SKIN) for k in (2, 3, 4)})
    m.lid(across(ring, z1), 1, part=BODY | SKIN, mat=PAINT)
    # Face above the nose, leaning back.
    brow = top - 0.40
    # What shows of the front wall beside the nose, and the cheeks that close the gap to the leaning face.
    m.lid(across([(half, y), (half, nose_top + 0.3), (-half, nose_top + 0.3), (-half, y)], z0), -1, part=NOSE | SKIN, mat=PAINT)
    meet = nose_top + (brow - nose_top) * 0.07 / (rake * 0.35)
    for s in (-1, 1):
        v = [(s * (half - 0.02), nose_top, z0 - 0.07), (s * (half - 0.02), nose_top, z0), (s * (half - 0.02), meet, z0)]
        m.flat(v[::-1] if s > 0 else v, [(0, 1, 2)], part=NOSE | SKIN, mat=PAINT)
    face = [(-half + 0.02, nose_top, z0 - 0.02), (half - 0.02, nose_top, z0 - 0.02), (half - 0.02, brow, z0 + rake * 0.35), (-half + 0.02, brow, z0 + rake * 0.35)]
    m.flat(np.array(face)[[1, 0, 3, 2]] - (0, 0, 0.05), [(0, 1, 2, 3)], part=NOSE | SKIN, mat=PAINT)
    m.flat([(half - 0.02, brow, z0 + rake * 0.35 - 0.05), (-half + 0.02, brow, z0 + rake * 0.35 - 0.05), (-half + 0.55, top, z0 + rake * 0.35), (half - 0.55, top, z0 + rake * 0.35)], [(0, 1, 2, 3)], part=ROOF | SKIN, mat=PAINT)
    lean = lambda yy: z0 - 0.07 + rake * 0.35 * (yy - nose_top) / (brow - nose_top)
    a, b = nose_top + 0.10, brow - 0.07
    for s in (-1, 1):
        x = sorted((s * 0.12, s * (half - 0.14)))
        window(m, [(x[1], a, lean(a)), (x[0], a, lean(a)), (x[0], b, lean(b)), (x[1], b, lean(b))])
        # Side windows: one that slides, one fixed.
        for p, q in ((z0 + 0.42, z0 + 1.12), (z0 + 1.18, z0 + 1.88)):
            v = [(s * half, nose_top - 0.02, p), (s * half, nose_top - 0.02, q), (s * half, brow - 0.05, q), (s * half, brow - 0.05, p)]
            window(m, v[::-1] if s > 0 else v)
        if m.lod == 0:
            m.box((s * (half + 0.13), brow, z0 + 1.15), (0.26, 0.03, 1.6), part=BODY, mat=PAINT)  # sun visor
            m.box((s * (half + 0.18), nose_top + 0.30, z0 + 0.30), (0.05, 0.50, 0.28), color=(26, 26, 26), mat=RUBBER)  # mirror
    # Nose.
    w0, w1 = half * 0.80, half - 0.03
    low = y + 0.02
    front = [(w0, low), (w0, nose_top - 0.50), (w0 * 0.92, nose_top - 0.22), (w0 * 0.70, nose_top - 0.16)]
    back = [(w1, low), (w1, nose_top - 0.20), (w1 * 0.96, nose_top - 0.02), (w1 * 0.80, nose_top + 0.02)]
    mid = [(w1 * 0.985, low), (w1 * 0.985, nose_top - 0.28), (w1 * 0.93, nose_top - 0.10), (w1 * 0.76, nose_top - 0.05)]
    mirror = lambda r: r + [(-p, q) for p, q in r[::-1]]
    m.skin([across(mirror(front), nose_z), across(mirror(mid), nose_z + (z0 - nose_z) * 0.45), across(mirror(back), z0)], crease=28, part=NOSE | SKIN, mat=PAINT)
    m.lid(across(mirror(front), nose_z), -1, part=NOSE | SKIN, mat=PAINT)
    if m.lod == 0:
        # Door in the nose, its handle, seams.
        m.box((0.60, y + 0.52, nose_z - 0.012), (0.56, 0.86, 0.03), part=NOSE | SKIN, mat=PAINT)
        m.rod([(0.36, y + 0.7, nose_z - 0.05), (0.36, y + 1.05, nose_z - 0.05)], 0.014)
        for s in (-1, 1):
            m.rod([(s * (w0 - 0.10), y + 0.25, nose_z - 0.06), (s * (w0 - 0.10), y + 1.2, nose_z - 0.06)], 0.016)
    # Number boards.
    for s in (-1, 1):
        board(m, (s * (half - 0.72), top - 0.22, z0 + rake * 0.35 - 0.13), 0.62, 0.24, -1)


def board(m, at, w, h, facing, prog=ALWAYS):
    """Lit number board: a white pane with dark figures, the figures from the shader."""
    x, y, z = at
    if m.lod < 2:
        m.box((x, y, z - facing * 0.03), (w + 0.05, h + 0.05, 0.10), part=ROOF, mat=PAINT)
    o = 0.025 * facing
    v = [(x - w / 2, y - h / 2, z + o), (x + w / 2, y - h / 2, z + o), (x + w / 2, y + h / 2, z + o), (x - w / 2, y + h / 2, z + o)]
    # uv counts from the lower left corner as read, in metres; the middle of the board is at (8, 8).
    uv = [(8 - w / 2, 8 - h / 2), (8 + w / 2, 8 - h / 2), (8 + w / 2, 8 + h / 2), (8 - w / 2, 8 + h / 2)]
    if facing < 0:
        v, uv = v[::-1], [(16 - a, b) for a, b in uv[::-1]]
    m.add(v, np.tile([0, 0, facing], (4, 1)), [(0, 1, 2), (0, 2, 3)], uv=uv, color=WHITE, mat=BULB, light=0.35, prog=prog)


def headlights(m, z, y, gap=0.28, x=0.0, flat=False):
    """Two sealed beams in one housing, facing outwards at the end z."""
    s = -1 if z < 0 else 1
    if m.lod < 2:
        m.box((x, y, z - s * 0.02), (gap + 0.40, 0.40, 0.12) if not flat else (0.40, gap + 0.40, 0.12), part=NOSE | SKIN if s < 0 else BODY | SKIN, mat=PAINT)
    for k in (-1, 1):
        lamp(m, (x + (0 if flat else k * gap / 2 * 1.15), y + (k * gap / 2 * 1.15 if flat else 0), z + s * 0.06), 0.105, s)
        m.lamps.append(["head", x + (0 if flat else k * 0.16), y + (k * 0.16 if flat else 0), z + s * 0.10, s])


def ditch(m, z, y, x=1.05):
    s = -1 if z < 0 else 1
    for k in (-1, 1):
        lamp(m, (k * x, y, z + s * 0.06), 0.10, s)
        m.lamps.append(["ditch", k * x, y, z + s * 0.10, s])
        if m.lod == 0:
            m.box((k * x, y, z), (0.28, 0.28, 0.08), part=FRAME, mat=PAINT)


# Types ------------------------------------------------------------------------------------------------------------------


def road_engine(name, lod, kind):
    """GEVO: flat sides, thick radiator that overhangs at the rear. SD70: narrower hood, three fans on a flared radiator."""
    ge = kind == "gevo"
    m = Stock(name, lod)
    L = 22.3 if ge else 22.6
    end = L / 2 - 0.62
    y, top, half = 1.80, 4.58, 0.93 if ge else 0.90
    truck = 6.95 if ge else 7.3
    nose_z, cab0, cab1 = -end + 0.75, -end + 2.15, -end + 4.45
    hood_top = 4.42 if ge else 4.30
    deck(m, -end, end, y)
    cab(m, cab0, cab1, y, top, nose_z, 3.02)
    sec = lambda h, t, c=0.16: hood(h, y, t, c)
    if ge:
        # Cabinets behind the cab, wide on the engineer's side, then the hood of the engine and the radiator.
        m.skin([across(sec(1.30, 4.36, 0.30), cab1), across(sec(1.30, 4.36, 0.30), cab1 + 2.5)], part=BODY | SKIN, mat=PAINT, caps=(False, True), cols={k: dict(part=ROOF | SKIN) for k in (1, 2, 3, 4, 5)})
        a, b, c = cab1 + 2.5, 4.55, end - 0.35
        m.skin([across(sec(half, hood_top), a), across(sec(half, hood_top), b)], part=BODY | SKIN, mat=PAINT, caps=(True, False), cap=dict(part=ROOF | SKIN), cols={k: dict(part=ROOF | SKIN) for k in (1, 2, 3, 4, 5)})
        rad = [(half + 0.02, y), (half + 0.02, 3.02), (1.52, 3.72), (1.52, 4.62), (1.40, 4.72)]
        ring = rad + [(-p, q) for p, q in rad[::-1]]
        m.skin([across(ring, b), across(ring, c)], part=BODY | SKIN, mat=PAINT, caps=(True, True), cols={k: dict(part=ROOF | SKIN) for k in (3, 4, 5)})
        grille(m, 1.52, b + 0.25, c - 0.25, 3.80, 4.56)
        grille(m, half + 0.06, b + 0.30, c - 0.30, 3.10, 3.66, 0.42)
        for z in np.linspace(b + 0.9, c - 0.9, 4) if lod < 2 else ():
            m.box((0, 4.735, z), (2.5, 0.05, 0.95), color=(44, 44, 44), mat=GRILLE)
        doors(m, half, a + 0.15, b - 0.15, y + 0.12, 3.72)
        doors(m, half, b + 0.2, c - 0.2, y + 0.12, 2.92)
        if lod == 0:
            for s in (-1, 1):
                for k in range(3):
                    m.box((s * 1.312, 3.05, cab1 + 0.45 + k * 0.82), (0.025, 2.1, 0.74), skip=("-x" if s > 0 else "+x",), part=BODY | SKIN, mat=PAINT if k else GRILLE)
            m.box((0, 4.47, 1.4), (0.75, 0.22, 1.0), part=ROOF | SKIN, mat=PAINT)  # exhaust
            m.box((0, 4.60, 1.4), (0.42, 0.10, 0.70), color=(16, 15, 14), mat=MATTE)
            m.box((0, 4.46, -1.2), (1.2, 0.18, 1.5), part=ROOF | SKIN, mat=PAINT)
            horn(m, (0.55, 4.62, b + 0.4))
        rear, light_y = c, 3.55
    else:
        a, b, c = cab1, 5.0, end - 0.35
        m.skin([across(sec(1.12, 4.34, 0.24), a), across(sec(1.12, 4.34, 0.24), a + 1.7)], part=BODY | SKIN, mat=PAINT, caps=(False, True), cols={k: dict(part=ROOF | SKIN) for k in (1, 2, 3, 4, 5)})
        m.skin([across(sec(half, hood_top), a + 1.7), across(sec(half, hood_top), c)], part=BODY | SKIN, mat=PAINT, caps=(False, True), cols={k: dict(part=ROOF | SKIN) for k in (1, 2, 3, 4, 5)})
        # Dynamic brake: a bulge on the roof with grilles in its flanks.
        blister = [(half + 0.02, 3.70), (1.18, 3.92), (1.18, 4.36), (0.98, 4.56)]
        ring = blister + [(-p, q) for p, q in blister[::-1]]
        m.skin([across(ring, a + 2.2), across(ring, a + 5.0)], part=BODY | SKIN, mat=PAINT, caps=(True, True), cols={k: dict(part=ROOF | SKIN) for k in (2, 3, 4)})
        grille(m, 1.18, a + 2.4, a + 4.8, 3.95, 4.32)
        fan(m, a + 2.95, 4.56, 0.55)
        fan(m, a + 4.25, 4.56, 0.55)
        flare = [(half + 0.02, 3.10), (1.50, 3.80), (1.50, 4.42), (1.15, 4.66)]
        ring = flare + [(-p, q) for p, q in flare[::-1]]
        m.skin([across(ring, b), across(ring, c - 0.05)], part=BODY | SKIN, mat=PAINT, caps=(True, True), cols={k: dict(part=ROOF | SKIN) for k in (2, 3, 4)})
        grille(m, 1.50, b + 0.2, c - 0.25, 3.86, 4.38)
        for z in np.linspace(b + 0.85, c - 0.95, 3):
            fan(m, z, 4.66, 0.66)
        doors(m, half, a + 1.85, c - 0.2, y + 0.12, 3.05)
        doors(m, half, a + 1.85, b - 0.3, 3.12, 3.62, 1.1, (1, 2))
        if lod == 0:
            m.box((0, 4.42, a + 5.9), (0.9, 0.20, 1.0), part=ROOF | SKIN, mat=PAINT)
            m.cylinder((0, 4.4, a + 5.9), (0, 4.72, a + 5.9), 0.26, 12, True, color=(20, 19, 18), mat=MATTE)
            horn(m, (0.5, 4.32, a + 7.2))
        rear, light_y = c, 3.62
    if lod < 2:
        # Air intake boxes, blower ducts and the sand filler that break the long side.
        for s in (-1, 1):
            m.box((s * (half + 0.16), y + 0.30, 0.6), (0.30, 0.60, 1.3), part=BODY | SKIN, mat=PAINT)
            m.box((s * (half + 0.10), 3.42 if ge else 3.36, -2.9 if ge else -2.7), (0.22, 0.60, 1.1), part=BODY | SKIN, mat=GRILLE)
    board(m, (-0.62, light_y + 0.62, rear + 0.05), 0.55, 0.22, 1)
    board(m, (0.62, light_y + 0.62, rear + 0.05), 0.55, 0.22, 1)
    headlights(m, rear + 0.02, light_y)
    headlights(m, nose_z - 0.03, 2.62)
    m.lamps[-2][0] = m.lamps[-1][0] = "nose"
    headlights(m, cab0 - 0.02, top - 0.19)
    ditch(m, -end - 0.02, y - 0.24)
    ditch(m, end + 0.02, y - 0.24)
    for s in (-1, 1):
        pilot(m, s * end, y - 0.04)
        steps(m, s * (end - 0.28), s, y)
        m.coupler(s * (end - 0.1), s * L / 2)
        end_rails(m, s * (end - 0.03), y)
    walk_rails(m, cab1 + 0.1, end - 0.65, y)
    tank(m, -2.9 if ge else -3.2, 3.1 if ge else 3.0, 0.38, 1.40)
    if lod == 0:
        for s in (-1, 1):
            m.cylinder((s * 1.05, 1.18, 3.5), (s * 1.05, 1.18, 4.6), 0.20, 12, True, part=FRAME, mat=PAINT)
    else:
        for s in (-1, 1):
            engine_truck(m, s * truck)
    m.marks = dict(trucks=truck, bogie="truck_c", stack=[0, 4.75, 1.4 if ge else a + 5.9])
    return m


def yard_engine(name, lod):
    """GP38 type: short low nose, a cab with plain square windows, long narrow hood with two fans at the rear."""
    m = Stock(name, lod)
    L, y = 18.0, 1.62
    end = L / 2 - 0.55
    half, top = 0.88, 4.05
    truck = 5.2
    c0, c1 = -5.75, -4.05
    deck(m, -end, end, y, 1.50, 0.40)
    nose = hood(half, y, 2.80, 0.14)
    m.skin([across(nose, -end + 1.05), across(nose, c0)], part=NOSE | SKIN, mat=PAINT)
    m.lid(across(nose, -end + 1.05), -1, part=NOSE | SKIN, mat=PAINT)
    roof = [(1.52, y), (1.52, 3.95), (1.30, 4.22), (0.6, 4.38)]
    ring = roof + [(-p, q) for p, q in roof[::-1]]
    m.skin([across(ring, c0), across(ring, c1)], crease=40, part=BODY | SKIN, mat=PAINT, caps=(True, True), cap=dict(part=NOSE | SKIN), cols={k: dict(part=ROOF | SKIN) for k in (1, 2, 3, 4, 5)})
    for s in (-1, 1):
        x = sorted((s * 0.10, s * 0.74))
        window(m, [(x[1], 3.02, c0), (x[0], 3.02, c0), (x[0], 3.68, c0), (x[1], 3.68, c0)])
        x = sorted((s * 0.98, s * 1.40))
        window(m, [(x[1], 2.75, c0), (x[0], 2.75, c0), (x[0], 3.62, c0), (x[1], 3.62, c0)])
        for p, q in ((c0 + 0.20, c0 + 0.82), (c0 + 0.88, c0 + 1.50)):
            v = [(s * 1.52, 2.85, p), (s * 1.52, 2.85, q), (s * 1.52, 3.62, q), (s * 1.52, 3.62, p)]
            window(m, v[::-1] if s > 0 else v)
        if lod == 0:
            m.box((s * 1.62, 3.72, c0 + 0.85), (0.22, 0.03, 1.4), part=BODY, mat=PAINT)
        board(m, (s * 0.95, 4.02, c0 - 0.05), 0.56, 0.22, -1)
    long = hood(half, y, top, 0.14)
    z1 = end - 0.95
    m.skin([across(long, c1), across(long, z1)], part=BODY | SKIN, mat=PAINT, caps=(False, True), cols={k: dict(part=ROOF | SKIN) for k in (1, 2, 3, 4, 5)})
    blister = [(half + 0.01, 3.55), (1.14, 3.68), (1.14, 4.10), (0.95, 4.28)]
    ring = blister + [(-p, q) for p, q in blister[::-1]]
    m.skin([across(ring, -0.6), across(ring, 1.9)], part=BODY | SKIN, mat=PAINT, caps=(True, True), cols={k: dict(part=ROOF | SKIN) for k in (2, 3, 4)})
    grille(m, 1.14, -0.4, 1.7, 3.70, 4.06)
    fan(m, 0.65, 4.28, 0.58)
    for z in (z1 - 0.95, z1 - 2.45):
        fan(m, z, top, 0.58)
    grille(m, half, z1 - 3.3, z1 - 0.3, 3.30, 3.86)
    doors(m, half, c1 + 0.15, z1 - 3.4, y + 0.10, 3.20, 0.62)
    doors(m, half, z1 - 3.35, z1 - 0.1, y + 0.10, 3.20, 0.62)
    if lod == 0:
        for z in (-1.6, 2.9):
            m.cylinder((0, top - 0.02, z), (0, top + 0.22, z), 0.19, 12, True, color=(24, 23, 22), mat=MATTE)
        horn(m, (0.45, top + 0.02, -2.4))
        m.box((0, 2.2, z1 + 0.02), (0.65, 1.0, 0.04), part=BODY | SKIN, mat=PAINT)
    board(m, (-0.58, 3.78, z1 + 0.04), 0.5, 0.2, 1)
    board(m, (0.58, 3.78, z1 + 0.04), 0.5, 0.2, 1)
    headlights(m, z1 + 0.02, 3.42)
    headlights(m, c0 - 0.03, 4.02)
    ditch(m, -end - 0.02, y - 0.22)
    ditch(m, end + 0.02, y - 0.22)
    for s in (-1, 1):
        pilot(m, s * end, y - 0.04)
        steps(m, s * (end - 0.28), s, y)
        m.coupler(s * (end - 0.1), s * L / 2)
        end_rails(m, s * (end - 0.03), y)
    walk_rails(m, c1 + 0.05, end - 0.65, y)
    tank(m, -1.9, 1.9, 0.42, 1.22, 1.38)
    if lod:
        for s in (-1, 1):
            switcher_truck(m, s * truck)
    m.marks = dict(trucks=truck, bogie="truck_b", stack=[0, 4.3, -1.6])
    return m


def charger(name, lod):
    """Amtrak's passenger engine: one smooth body, a sloping nose, a tall windshield, big grilles behind."""
    m = Stock(name, lod)
    L = 21.9
    end = L / 2 - 0.35
    half, low, top = 1.50, 1.02, 4.42

    def body(w, t, base=low, r=0.42):
        right = [(w * 0.965, base), (w, base + 0.35), (w, t - r - 0.35), (w - r * 0.28, t - r * 0.45), (w - r * 1.3, t - 0.05), (0.35, t)]
        return right + [(-p, q) for p, q in right[::-1]]

    f = -end
    # The nose: low and narrow in front, reaching the full section behind the windshield.
    rings = [across(body(half * 0.62, 2.35, 0.95, 0.30), f), across(body(half * 0.80, 2.62, 0.95, 0.34), f + 0.28), across(body(half * 0.91, 2.86, 0.98, 0.36), f + 0.80), across(body(half * 0.96, 3.06, low, 0.38), f + 1.30), across(body(half * 0.985, 4.02, low), f + 2.35), across(body(half, 4.34, low), f + 3.05), across(body(half, top), f + 3.9), across(body(half, top), end)]
    m.skin(rings, crease=50, part=BODY | SKIN, mat=PAINT, caps=(True, True), cols={k: dict(part=ROOF | SKIN) for k in (4, 5, 6)})
    # Windshield, lying on the slope between the fourth and fifth ring.
    z = lambda t: f + 1.30 + 1.05 * t + 0.0
    yy = lambda t: 3.06 + 0.96 * t
    for s in (-1, 1):
        a, b, hi = sorted((s * 0.04, s * 1.02)), 0.10, 0.90
        w0, w1 = a, sorted((s * 0.04, s * 0.98))
        window(m, [(w0[1], yy(b) + 0.03, z(b) - 0.03), (w0[0], yy(b) + 0.03, z(b) - 0.03), (w1[0], yy(hi) + 0.03, z(hi) - 0.03), (w1[1], yy(hi) + 0.03, z(hi) - 0.03)])
        v = [(s * half, 2.72, f + 3.15), (s * half, 2.72, f + 3.95), (s * half, 3.62, f + 3.95), (s * half, 3.62, f + 3.35)]
        window(m, v[::-1] if s > 0 else v)
        # The two tall windows of the engine room, lit from inside at night.
        for p, q in ((1.90, 2.85), (3.00, 5.20)):
            v = np.array([(s * (half + 0.012), 2.08, p), (s * (half + 0.012), 2.08, q), (s * (half + 0.012), 3.62, q), (s * (half + 0.012), 3.62, p)])
            m.flat(v[::-1] if s > 0 else v, [(0, 1, 2, 3)], color=(150, 190, 235), mat=PANE, light=0.10, prog=0)
        lamp(m, (s * 0.56, 2.02, f - 0.02), 0.085, -1)
        lamp(m, (s * 0.77, 2.02, f - 0.02), 0.085, -1)
        m.lamps += [["head", s * 0.66, 2.02, f - 0.08, -1], ["ditch", s * 0.66, 1.36, f - 0.08, -1]]
        lamp(m, (s * 0.66, 1.36, f - 0.02), 0.085, -1)
        # Air intakes low on the flank, doors, and the marker lamps at the rear.
        for p, q in ((-2.1, -0.4), (5.9, 8.7)):
            m.box((s * (half + 0.005), 3.45, (p + q) / 2), (0.05, 0.95, q - p), skip=("-x" if s > 0 else "+x",), color=(30, 34, 44), mat=GRILLE)
        if lod == 0:
            for p in (f + 4.35, end - 1.1):
                m.box((s * (half + 0.006), 2.35, p), (0.02, 2.0, 0.72), skip=("-x" if s > 0 else "+x",), part=BODY | SKIN, mat=PAINT)
                for q in (-0.47, 0.47):
                    m.rod([(s * (half + 0.06), 1.35, p + q), (s * (half + 0.06), 2.9, p + q)], 0.016, color=(180, 180, 176), slot=0, mat=METAL)
            m.box((s * 1.32, 0.86, f + 4.35), (0.34, 0.05, 0.66), part=FRAME, mat=TREAD)
        lamp(m, (s * 1.22, 3.95, end + 0.03), 0.06, 1, (255, 40, 30), 0.0)
    m.box((0, 4.30, f + 1.62 + 0.75), (0.9, 0.16, 0.10), part=ROOF | SKIN, mat=PAINT)
    # Skirt, pilot and tank.
    for s in (-1, 1):
        m.slab(shapely.Polygon([(f + 0.5, 0.62), (f + 0.9, 0.42), (f + 1.55, 0.42), (f + 1.55, 1.05), (f + 0.3, 1.05)]), *sorted((s * 1.30, s * 1.36)), part=FRAME, mat=PAINT)
    m.skin([[(1.25, 0.30, f + 0.30), (1.32, 1.05, f + 0.12), (0.62, 1.05, f - 0.06), (-0.62, 1.05, f - 0.06), (-1.32, 1.05, f + 0.12), (-1.25, 0.30, f + 0.30)], [(1.25, 0.30, f + 0.31), (1.25, 0.31, f + 0.31), (0.55, 0.30, f + 0.05), (-0.55, 0.30, f + 0.05), (-1.25, 0.31, f + 0.31), (-1.25, 0.30, f + 0.31)]], flip=True, part=FRAME, mat=PAINT)
    m.slab(shapely.Polygon([(-1.32, 0.30), (1.32, 0.30), (1.32, 1.05), (-1.32, 1.05)]) - box(-0.22, 0.6, 0.22, 1.0), f + 0.10, f + 0.16, axis="z", part=FRAME, mat=PAINT)
    tank(m, -2.9, 2.9, 0.40, 1.05, 1.40)
    if lod < 2:
        for k, z0 in enumerate((-4.5, -1.5, 5.5, 7.6)):
            m.box((0, top + 0.05, z0), (1.7, 0.10, 1.6), part=ROOF | SKIN, mat=GRILLE if k > 1 else PAINT)
        fan(m, 6.6, top + 0.02, 0.6)
    horn(m, (0.0, top + 0.02, f + 4.4))
    m.coupler(f + 0.1, -L / 2)
    m.coupler(end - 0.1, L / 2)
    for s in (-1, 1):
        if lod:
            coach_truck(m, s * 6.55, 1.40625)
    m.marks = dict(trucks=6.55, bogie="truck_p", stack=[0, 4.5, 2.4])
    return m


TRUCKS = {
    "truck_c": lambda: engine_truck(Stock("truck_c")),
    "truck_b": lambda: switcher_truck(Stock("truck_b")),
    "truck_p": lambda: coach_truck(Stock("truck_p"), 0.0, 1.40625),
}
ENGINES = {
    "gevo": lambda n, lod: road_engine(n, lod, "gevo"),
    "sd70": lambda n, lod: road_engine(n, lod, "sd70"),
    "gp38": yard_engine,
    "charger": charger,
}
