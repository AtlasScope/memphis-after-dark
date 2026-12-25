"""Amtrak's two-storey cars: stainless steel, 25.9 metres long, the door in the middle of the lower floor.

The four kinds differ in their windows. Places of doors are those of the real cars: one on each side, at the middle.
"""

import numpy as np
import shapely

from engines import across
from kit import BODY, DARK, DOOR, FLUTED, FRAME, INNER, INSIDE, IRON, PANE, ROOF, SKIN, TREAD, Stock, coach_truck, lamp
from mesh_format import MATTE, METAL, PAINT, RUBBER

HALF, LOW, OVER, EAVE, TOP = 1.55, 0.42, 1.12, 4.18, 4.92
END, TRUCK = 12.78, 9.05
SMOKE = (24, 27, 30)
ROOM, HALL, TABLE, VIEW = 1, 2, 3, 4  # what the shader puts behind a pane: a compartment, rows of seats, laid tables, the lounge


def span(n, pitch, width, middle=0.0):
    """n windows of a width, evenly spaced about a middle."""
    return [(middle + (k - (n - 1) / 2) * pitch - width / 2, middle + (k - (n - 1) / 2) * pitch + width / 2) for k in range(n)]


# Upper row, lower row; both as (front edge, rear edge).
WINDOWS = {
    "sleeper": (span(5, 1.16, 0.80, -9.35) + span(5, 1.16, 0.80, -3.1) + [(0.55, 1.35)] + span(5, 2.05, 1.40, 6.9), span(4, 1.16, 0.80, -4.0) + span(2, 1.16, 0.80, 2.6) + [(4.7, 5.9)], ROOM),
    "coach": (span(12, 1.92, 1.42), span(3, 1.75, 1.25, -4.2) + span(2, 1.75, 1.25, 2.9), HALL),
    "diner": (span(5, 1.92, 1.42, -6.9) + span(5, 1.92, 1.42, 6.9), span(2, 1.2, 0.7, -4.0), TABLE),
    "lounge": (span(14, 1.52, 1.36), span(4, 1.6, 1.15, -3.9) + span(3, 1.6, 1.15, 3.6), VIEW),
}


def side(y):
    """Half width at a height: upright below, leaning in above the upper windows."""
    return HALF if y < 3.72 else HALF - (y - 3.72) ** 1.7 * 0.40


def pane(m, s, a, b, y0, y1, kind, rows=1):
    """One window: rubber seal, then glass with a room behind it (drawn by the shader from uv, metres along and up)."""
    ys = np.linspace(y0, y1, rows + 1)
    for p, q in zip(ys, ys[1:]):
        for grow, off, look in ((0.045, 0.006, dict(color=(20, 21, 22), mat=RUBBER)), (0.0, 0.012, dict(color=SMOKE, mat=PANE, light=0.055))):
            if grow and m.lod:
                continue
            v = [(s * (side(p) + off), p - grow, a - grow), (s * (side(p) + off), p - grow, b + grow), (s * (side(q) + off), q + grow, b + grow), (s * (side(q) + off), q + grow, a - grow)]
            v = v if s < 0 else v[::-1]
            n = np.cross(np.subtract(v[1], v[0]), np.subtract(v[2], v[0]))
            m.add(v, np.tile(n / np.linalg.norm(n), (4, 1)), [(0, 1, 2), (0, 2, 3)], uv=[(t[2] + 40, t[1]) for t in v], **look)
            if not grow:
                m.g[-1][:, 3] = kind


def superliner(name, lod):
    m = Stock(name, lod)
    up, down, kind = WINDOWS[name]
    roof = [(side(EAVE), EAVE), (1.20, 4.60), (0.72, 4.83), (0.0, TOP)]
    if lod:
        roof = [roof[0], roof[2]]
    full = lambda y0: [(HALF - 0.03, y0), (HALF, y0 + 0.10), (HALF, 3.72), *roof] + [(-x, y) for x, y in ([(HALF - 0.03, y0), (HALF, y0 + 0.10), (HALF, 3.72), *roof])[:: -1][0 if lod else 1:]]
    ring_mid, ring_end = full(LOW), full(OVER)
    n = len(ring_mid) - 1
    tops = {k: dict(part=ROOF | SKIN, mat=PAINT) for k in range(3, n - 3)}
    inner = 6.55
    kw = dict(crease=36, part=BODY | SKIN, mat=FLUTED, cols=tops)
    m.skin([across(ring_mid, -inner), across(ring_mid, inner)], **kw)
    for s in (-1, 1):
        a, b = sorted((s * inner, s * END))
        m.skin([across(ring_end, a), across(ring_end, b)], **kw)
        m.lid(across(ring_end, s * END), s, part=BODY | SKIN, mat=PAINT)
        # Wall that closes the lower floor towards the truck.
        v = [(-HALF, LOW, s * inner), (HALF, LOW, s * inner), (HALF, OVER + 0.1, s * inner), (-HALF, OVER + 0.1, s * inner)]
        m.flat(v if s > 0 else v[::-1], [(0, 1, 2, 3)], part=FRAME, mat=PAINT, ao=0.5)
        if lod < 2:
            # The bellows around the door between the cars, on the upper floor.
            m.box((0, 3.55, s * (END + 0.09)), (1.10, 2.10, 0.18), color=(26, 26, 27), mat=RUBBER)
            m.box((0, 0.95, s * (END - 0.35)), (2.4, 0.26, 0.7), part=FRAME, mat=PAINT)
        if lod == 0:
            m.box((0, 3.5, s * (END + 0.18)), (0.74, 1.86, 0.02), color=(150, 152, 154), mat=METAL)
            for x in (-1.32, 1.32):
                m.rod([(x, 1.3, s * (END + 0.08)), (x, 2.5, s * (END + 0.08))], 0.016)
            for x in (-0.95, 0.95):
                for k in range(8):
                    m.rod([(x - 0.17, 1.45 + 0.4 * k, s * (END + 0.07)), (x + 0.17, 1.45 + 0.4 * k, s * (END + 0.07))], 0.012)
            for x in (-0.8, -0.65, 0.65, 0.8):
                m.rod([(x, 1.0, s * END), (x, 0.72, s * (END + 0.16)), (x * 0.95, 0.60, s * (END + 0.17))], 0.03, slot=0, color=(22, 22, 22), mat=RUBBER)
            m.lathe([(0.0, 0.0), (0.0, 0.0)], (0, 0, 0), 3) if False else None
        for x in (-1.30, 1.30):
            lamp(m, (x, 4.02, s * (END + 0.02)), 0.06, s, (255, 36, 28), 0.0, 1)
            m.lamps.append(["marker", x, 4.02, s * (END + 0.05), s])
        m.coupler(s * (END - 0.2), s * 12.955, 0.876)
        if lod:
            coach_truck(m, s * TRUCK)
    m.box((0, LOW + 0.02, 0), (2.9, 0.04, 2 * inner), color=DARK, mat=IRON)
    for s in (-1, 1):
        if lod == 2:
            pane(m, s, up[0][0], up[-1][1], 3.2 if kind != VIEW else 3.05, 3.72, kind)
            m.g[-1][:, 0] -= 10
            continue
        for a, b in up:
            if kind == VIEW:
                pane(m, s, a, b, 2.98, 4.42, kind, 1 if lod else 3)
            else:
                pane(m, s, a, b, 3.14, 3.74, kind)
        for a, b in down:
            pane(m, s, a, b, 1.22, 1.80, kind if kind != VIEW else TABLE)
        # Door in the middle: a lit vestibule behind two leaves that fold back to its front edge.
        a, b, y0, y1 = -0.46, 0.46, 0.52, 2.44
        x = s * (HALF + 0.004)
        hole = [(x, y0, a), (x, y0, b), (x, y1, b), (x, y1, a)]
        hole = hole if s < 0 else hole[::-1]
        m.add(hole, np.tile([s, 0, 0], (4, 1)), [(0, 1, 2), (0, 2, 3)], uv=[(t[2] + 40, t[1]) for t in hole], color=(196, 188, 170), mat=PANE, light=0.09)
        m.g[-1][:, 3] = 9
        x = s * (HALF + 0.016)
        leaf = [(x, y0, a), (x, y0, b), (x, y1, b), (x, y1, a)]
        fold(m, leaf if s < 0 else leaf[::-1], a, part=DOOR | SKIN, mat=PAINT)
        x = s * (HALF + 0.024)
        leaf = [(x, 1.42, a + 0.22), (x, 1.42, b - 0.22), (x, 2.12, b - 0.22), (x, 2.12, a + 0.22)]
        fold(m, leaf if s < 0 else leaf[::-1], a, color=SMOKE, mat=PANE, light=0.05)
        if lod == 0:
            for q in (a - 0.09, b + 0.09):
                m.rod([(s * (HALF + 0.05), 1.0, q), (s * (HALF + 0.05), 1.75, q)], 0.017, slot=0, color=(190, 190, 186), mat=METAL)
            m.box((s * (HALF - 0.05), y0 - 0.06, 0), (0.30, 0.04, 0.9), color=(196, 160, 40), mat=TREAD)
    if lod < 2:
        # Air conditioners and vents on the roof.
        for z in (-7.4, 7.4):
            m.box((0, TOP - 0.02, z), (1.5, 0.10, 2.4), part=ROOF | SKIN, mat=PAINT)
    m.marks = dict(trucks=TRUCK, bogie="truck_s", doors=[[HALF, LOW + 0.1, 0.0], [-HALF, LOW + 0.1, 0.0]])
    return m


def fold(m, quad, hinge, **kw):
    """A door leaf: the shader draws it together towards the hinge as the doors open."""
    q = np.asarray(quad, float)
    n = np.cross(q[1] - q[0], q[2] - q[0])
    kw["part"] = kw.get("part", 0) | 64
    m.add(q, np.tile(n / np.linalg.norm(n), (4, 1)), [(0, 1, 2), (0, 2, 3)], uv=[(hinge + 32, 0.094)] * 4, **kw)  # folded it stands out so far
    m.g[-1][:, 3] = 0
    return m


COACHES = {k: superliner for k in WINDOWS}
TRUCKS = {"truck_s": lambda: coach_truck(Stock("truck_s"))}
