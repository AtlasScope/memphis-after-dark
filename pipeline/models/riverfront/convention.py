"""Renasant Convention Center: a hall designed in 1967, wrapped in copper-coloured and dark metal from 2018 to 2021.

Plan points are (u, v) with u to the east along Poplar Avenue's direction and v to the north, metres from the middle of
the hall; heights are above 80.0 m NAVD88, Front Street being at about 0.5 and Main Street at 1.0. Outlines and roof
levels come from the 2017 lidar where the rebuilding left them alone, the new south-west corner and the shortened annex
from the June 2025 imagery, the faces from street photographs of May 2026 and views from the Pyramid.
"""
import numpy as np
import shapely
from shapely.geometry import Polygon

from .kit import *

CENTER = (818.7, 791.7, -18.2)
TOP, HALL, STRIP = 26.9, 29.9, 19.1  # parapet, raised hall roof, the glass wing along the south
BAND = 22.2  # foot of the dark band
SOFFIT = 5.4  # underside of what bridges Front Street

COPPER, SLATE, METAL_WHITE = (152, 110, 80), (86, 89, 98), (212, 213, 210)
LIGHT_GREY, MEMBRANE = (150, 149, 144), (222, 219, 212)
BLUE, LEAF = (38, 70, 140), (150, 206, 172)
TEAL = dict(frame=(168, 182, 180), glass=(44, 78, 80), bar=0.05, recess=0.06)

BODY = [(-78.2, -62.5), (72.6, -62.5), (72.6, 47.9), (31.7, 47.9), (31.7, 83.5), (-18.4, 65.9), (-18.4, 52.6), (-15.6, 52.6), (-15.6, 47.9), (-67.3, 47.9), (-67.3, 38.6), (-78.2, 38.6)]
RAISED = rect(-63, -48.8, 59.2, 34.5)
WELL = rect(4.0, 53.4, 29.5, 71.0)  # open plant court in the annex
WING = [(-84.5, -71.0), (-19.4, -71.0), (-19.4, -62.5), (-78.2, -62.5), (-78.2, -57.0), (-84.5, -57.0)]
TUNNEL = (-53.0, -24.0)  # where Front Street passes below


def clad(b, p, q, y0, y1, w=1.15, h=5.3, light=0.0, prog=WITH_POWER, **kw):
    """Metal sheets w wide and h high on the wall from p to q."""
    x, y = np.linalg.norm(np.subtract(q, p)) * 1.25 / w, (y1 - y0) * 2.6 / h
    quad(b, [up(p, y0), up(q, y0), up(q, y1), up(p, y1)], uv=[(0, 0), (x, 0), (x, y), (0, y)], mat=CLADDING, light=light, prog=prog, **kw)


def letters(b, s, frame, y0, y1, u0, u1, font="cinzel", weight=700, depth=0.18, side=None, **kw):
    """A word filling u0..u1 and y0..y1 on a wall. frame: (origin, right) in the plan, the wall's left end and direction."""
    at, right = frame
    for g in word(s, font, weight, u0, u1, y0, y1):
        sheet(b, g.simplify((y1 - y0) * 0.012), up(at, 0), (right[0], 0, -right[1]), (0, 1, 0), depth, back=0.0, side=side, **kw)


def logo(b, frame, u0, y0, w, h, blue=BLUE, leaf=LEAF, light=0.0):
    """The bank's mark: a flame of two leaves on a blue plate."""
    at, right = frame
    kw = dict(right=(right[0], 0, -right[1]), upward=(0, 1, 0))
    shape = shapely.box(u0, y0, u0 + w, y0 + h)
    t = np.linspace(0, 1, 9)
    leaves = []
    for a, k in ((0.16, 0.95), (0.40, 0.78), (0.62, 0.6)):
        x0, x1 = u0 + w * a, u0 + w * (a + 0.34)
        mid = np.stack([x0 + (x1 - x0) * (t + 0.55 * np.sin(np.pi * t)) * 0.8, y0 + h * (1 - 0.1 - k * 0.8 * t)], 1)
        wide = w * 0.05 * np.sin(np.pi * np.clip(t, 0.04, 0.96))
        leaves.append(Polygon(np.concatenate([mid + np.stack([wide, 0 * t], 1), (mid - np.stack([wide, 0 * t], 1))[::-1]])).buffer(0))
    sheet(b, shape, up(at, 0), front=0.16, back=0.0, color=blue, mat=PAINT, light=light, prog=WITH_POWER, **kw)
    sheet(b, shapely.union_all(leaves), up(at, 0), front=0.18, color=leaf, mat=PAINT, light=light * 1.2, prog=WITH_POWER, **kw)


def signs(b):
    """The name on three sides. At night the north one glows blue, the west one white, the one over Main Street is dark."""
    main = (72.6, -62.5), (0, 1)
    logo(b, main, 7.0, 22.7, 2.2, 3.5)
    letters(b, "RENASANT", main, 23.6, 25.5, 9.5, 21.4, color=BLUE, mat=PAINT)
    letters(b, "CONVENTION CENTER", main, 21.9, 23.0, 9.5, 21.6, color=BLUE, mat=PAINT)
    a, c = np.array((31.7, 83.5)), np.array((-18.4, 65.9))
    north = a, (c - a) / np.linalg.norm(c - a)
    logo(b, north, 21.4, 22.9, 2.1, 3.3, blue=(46, 120, 200), light=0.09)
    letters(b, "RENASANT", north, 24.1, 25.7, 24.0, 32.4, color=(70, 150, 226), mat=PAINT, light=0.10, prog=WITH_POWER)
    letters(b, "CONVENTION CENTER", north, 22.9, 23.6, 24.0, 32.4, color=(70, 150, 226), mat=PAINT, light=0.10, prog=WITH_POWER)
    west = (-78.2, 38.6), (0, -1)
    logo(b, west, 14.4, 19.0, 3.4, 5.2, blue=(52, 84, 146), light=0.12)
    letters(b, "RENASANT", west, 21.2, 23.6, 18.4, 37.0, color=(60, 84, 132), mat=PAINT, side=(60, 84, 132))
    letters(b, "CONVENTION CENTER", west, 19.3, 20.2, 18.4, 37.0, color=(60, 84, 132), mat=PAINT)
    # The letters are cut open and lit from inside: dark by day, white by night.
    for s, y0, y1, u0, u1 in (("RENASANT", 21.2, 23.6, 18.4, 37.0), ("MEMPHIS", 20.4, 24.8, 52.0, 82.5)):
        for g in word(s, "cinzel" if s == "RENASANT" else "josefin-sans", 700, u0, u1, y0, y1):
            g = g.simplify((y1 - y0) * 0.012)
            if s == "MEMPHIS":
                sheet(b, g, up(west[0], 0), (0, 0, 1), (0, 1, 0), 0.24, back=0.0, color=(66, 70, 78), mat=PAINT)
            core = g.buffer(-0.07 if s == "RENASANT" else -0.16, join_style="mitre").simplify(0.02)
            sheet(b, core, up(west[0], 0), (0, 0, 1), (0, 1, 0), 0.26, color=(226, 234, 240), mat=PAINT, light=0.09, prog=WITH_POWER)


def west_front(b, fine):
    """White metal over the railway: two long rows of windows, a field of blue light above them, blue lines at the corners."""
    p = lambda s: (-78.2, 38.6 - s)  # s metres from the north corner
    lit = b.glazing(8.25, 5.0, 7.7, 4.7, recess=0.35, mull=(1.54, 0), bar=0.05, frame=(196, 198, 196), glass=(40, 48, 54), mirror=0.35, blinds=0.12, level=0.016, cool=0.2, use=CIVIC)
    part = b.glazing(4.125, 5.0, 2.6, 4.7, recess=0.35, mull=(1.3, 0), bar=0.05, frame=(196, 198, 196), glass=(40, 48, 54), mirror=0.35, blinds=0.12, level=0.016, cool=0.2, use=CIVIC)
    slot = b.glazing(3.2, 10.6, 3.0, 10.4, recess=0.5, mull=(1.5, 2.6), bar=0.05, frame=(120, 124, 128), glass=(30, 36, 42), mirror=0.4, blinds=0.0, level=0.012, use=CIVIC)
    kw = dict(color=METAL_WHITE)
    a, c = 23.4, 89.4  # the rows of windows
    start = len(b.uv)
    clad(b, p(0), p(a - 3.2), -2.5, 19.0, w=2.4, **kw)
    clad(b, p(c), p(101.1), -2.5, 19.0, w=2.4, **kw)
    clad(b, p(a - 3.2), p(c), 11.0, 19.0, w=2.4, **kw)
    clad(b, p(0), p(101.1), 19.0, TOP, w=2.4, **kw)
    # After dark the whole field behind the letters stands in blue light (photograph from the Pyramid's deck, August 2024).
    wash(b, start, 0.97, lambda q: np.interp(q[:, 1], (-2.5, 11.0, 19.0, TOP), (0.30, 0.46, 0.40, 0.13)))
    for k in np.arange(2.4, 101, 2.4):  # joints between the sheets
        face(fine, p(k), p(k + 0.05), 11.0 if a - 3.2 < k < c else -2.5, TOP, color=(150, 152, 150), mat=PAINT)
        fine.p[-1][:, 0] -= 0.02
    face(b, p(a - 3.2), p(a), 0.4, 11.0, part=slot, cols=1, rows=1, color=(160, 162, 162), mat=PAINT)
    clad(b, p(a - 3.2), p(a), -2.5, 0.4, w=2.4, **kw)
    face(b, p(a), p(c), 6.0, 11.0, part=part, color=METAL_WHITE, mat=PAINT)
    clad(b, p(a), p(c), 4.4, 6.0, w=2.4, **kw)
    face(b, p(a), p(c), -0.6, 4.4, part=lit, color=METAL_WHITE, mat=PAINT)
    clad(b, p(a), p(c), -2.5, -0.6, w=2.4, **kw)
    for y in (11.0, 4.4):
        m = (a + c) / 2
        b.box((-78.55, y + 0.12, -(38.6 - m)), (0.7, 0.24, c - a), color=(196, 197, 194), mat=PAINT)
    for s in np.arange(a + 2, c, 4.125):
        fine.box((-78.6, 11.4, -(38.6 - s)), (0.35, 0.3, 0.5), color=(70, 72, 76), mat=PAINT)
        fine.box((-78.6, 11.56, -(38.6 - s)), (0.25, 0.04, 0.4), color=(96, 132, 255), mat=LAMP, light=0.8, prog=WITH_POWER)
    led = dict(color=(40, 60, 255), mat=LAMP, light=1.1, prog=WITH_POWER)
    b.box((-78.3, -2.3, -(38.6 - 10)), (0.16, 0.12, 20), **led)
    b.box((-78.3, 11.05, -(38.6 - 10)), (0.16, 0.10, 20), **led)
    b.box((-78.3, 12.6, -(38.6 - 95.4)), (0.16, 0.12, 11.4), **led)
    for y, h in ((4.3, 13.2), (19.6, 14.0)):
        b.box((-78.3, y, -(38.6 - (0.2 if y < 10 else 101.0))), (0.16, h, 0.10), **led)
    # Below hangs the dark undercroft over the tracks, on columns.
    face(b, (-73.5, 38.6), (-73.5, -57), -8.5, -2.5, color=(92, 88, 84), mat=CONCRETE, ao=0.45, light=0.0008, prog=WITH_POWER)
    under(b, Polygon([(-78.2, -62.5), (-72.0, -62.5), (-72.0, -57.0), (-73.5, -57.0), (-73.5, 38.6), (-78.2, 38.6)]), -2.5, color=(118, 114, 108), mat=CONCRETE, ao=0.4)
    face(b, (-73.5, -57), (-72, -57), -8.5, -2.5, color=(92, 88, 84), mat=CONCRETE, ao=0.45)
    face(b, (-78.2, 38.3), (-73.5, 38.3), -8.5, -2.5, color=(92, 88, 84), mat=CONCRETE, ao=0.45)
    clad(b, (-78.2, -62.5), (-72, -62.5), -2.5, SOFFIT, w=2.4, ao=0.7, **kw)
    for s in np.arange(4, 101, 8.25):
        b.lathe([(0.55, -8.5), (0.55, -2.5)], (-77.2, 0, -(38.6 - s)), sides=12, color=(150, 146, 138), mat=CONCRETE)
        fine.box((-75.4, -2.62, -(38.6 - s - 4)), (0.5, 0.12, 0.5), color=(255, 214, 160), mat=LAMP, light=1.6)


def metal_face(b, p, q, y0, copper=COPPER, band_=SLATE):
    """The usual wall: copper sheets with the dark band above."""
    clad(b, p, q, y0, BAND, color=copper)
    clad(b, p, q, BAND, TOP, h=4.8, color=band_)


def hall(b):
    """All sides but the western one, and the roofs."""
    ring_ = BODY
    metal_face(b, ring_[1], ring_[2], 6.0)  # Main Street
    metal_face(b, ring_[2], ring_[3], -0.5)
    metal_face(b, ring_[3], ring_[4], -0.5)
    metal_face(b, ring_[4], ring_[5], -1.5)
    metal_face(b, ring_[5], ring_[6], -1.5)
    metal_face(b, ring_[7], ring_[8], -1.5)
    # North side with the mouth of the passage in it.
    (e0, n0), (e1, _) = ring_[8], ring_[9]
    t0, t1 = TUNNEL
    metal_face(b, (e0, n0), (t1, n0), -1.5)
    metal_face(b, (t1, n0), (t0, n0), SOFFIT)
    metal_face(b, (t0, n0), (e1, n0), -8.5)
    metal_face(b, ring_[9], ring_[10], -8.5)
    metal_face(b, ring_[10], ring_[11], -8.5)
    # South side above the glass wing: the eastern part kept its grey metal.
    clad(b, ring_[0], (-17.6, -62.5), STRIP, BAND, color=COPPER)
    clad(b, ring_[0], (-17.6, -62.5), BAND, TOP, h=4.8, color=SLATE)
    clad(b, (-17.6, -62.5), ring_[1], STRIP, 20.0, color=LIGHT_GREY)
    clad(b, (-17.6, -62.5), ring_[1], 20.0, BAND, color=COPPER)
    clad(b, (-17.6, -62.5), ring_[1], BAND, TOP, h=4.8, color=LIGHT_GREY)

    deck = Polygon(BODY).buffer(-0.35, join_style="mitre").difference(shapely.union_all([Polygon(RAISED), Polygon(WELL)]))
    floor(b, deck, TOP - 0.35, color=MEMBRANE, mat=MATTE)
    kerb = Polygon(BODY).buffer(0.1, join_style="mitre").difference(Polygon(BODY).buffer(-0.4, join_style="mitre"))
    floor(b, kerb, TOP + 0.04, color=(176, 178, 180), mat=PAINT)
    for x in kerb.interiors:
        r = np.asarray(x.coords)[::-1]
        for p, q in zip(r[:-1], r[1:]):
            face(b, q, p, TOP - 0.35, TOP + 0.04, color=MEMBRANE)
    walls(b, RAISED, TOP - 0.35, HALL, color=(94, 100, 112), mat=PAINT)
    flat_roof(b, RAISED, HALL - 0.25, parapet=0.3, color=(226, 222, 215), wall=(200, 200, 196), coping=(206, 206, 202))
    r = ccw(WELL)
    for p, q in zip(r, np.roll(r, -1, 0)):  # the plant court looks inwards
        face(b, q, p, 22.0, TOP - 0.35, color=(170, 166, 156), mat=CONCRETE, ao=0.8)
    floor(b, Polygon(WELL), 22.0, color=(150, 146, 136), mat=MATTE, ao=0.8)


def roof_things(b, fine):
    grey = dict(color=(172, 172, 168), mat=PAINT)
    for u in (-54, -20, 15, 50):
        for v in (20, -6.3, -34.3):
            b.box((u, HALL + 0.45, -v), (1.7, 1.1, 1.7), **grey)
            b.box((u, HALL + 1.06, -v), (1.3, 0.14, 1.3), color=(110, 112, 114), mat=PAINT)
    for u, v, w, d, h in ((12, 40.5, 4.2, 6.6, 2.0), (12.2, -54, 4.4, 7.4, 2.0), (17, -55, 3, 3, 1.1), (62.8, 35.8, 3, 3.6, 1.2), (-45, 38, 3.8, 3.4, 1.0), (-45, -52.6, 3.8, 3.4, 1.0), (62.8, -55, 3, 3.4, 1.1), (-70, 30, 2, 2.4, 1.0)):
        b.box((u, TOP - 0.35 + h / 2, -v), (w, h, d), color=(196, 196, 192), mat=PAINT)
    # three cooling towers in the court
    b.box((14.6, 25.0, -62.4), (15.0, 6.0, 7.2), color=(178, 184, 190), mat=PAINT)
    b.box((14.6, 23.0, -62.4), (15.1, 1.9, 7.3), color=(96, 100, 104), mat=PAINT)
    for u in (9.6, 14.6, 19.6):
        b.lathe([(2.1, 28.0), (1.9, 28.9), (1.7, 28.9), (1.7, 28.5), (0.0, 28.4)], (u, 0, -62.4), sides=16, color=(150, 156, 160), mat=PAINT)
    equipment(b, rect(21, 55, 29, 70), 22.0, seed=4, density=2.0, big=False)
    railing(fine, [(-62, -50.2, TOP - 0.35), (58, -50.2, TOP - 0.35)], h=1.0, post=3.0, kind="rails", color=(188, 188, 184))


def passage(b, fine):
    """Front Street below the hall: columns, a dark ribbed ceiling, lamps that burn all day."""
    t0, t1 = TUNNEL
    glow_ = dict(light=0.0022, prog=WITH_POWER)
    v0, v1 = -71.0, 47.9
    face(b, (t0, v0), (t0, v1), -6.0, SOFFIT, color=(148, 132, 114), mat=CONCRETE, ao=0.35, **glow_)
    face(b, (t1, v1), (t1, v0), -6.0, SOFFIT, color=(148, 132, 114), mat=CONCRETE, ao=0.35, **glow_)
    under(b, shapely.box(t0, -62.5, t1, v1), SOFFIT, color=(112, 104, 96), mat=CONCRETE, ao=0.3, light=0.0012, prog=WITH_POWER)
    for v in np.arange(-58, 47, 9.0):
        b.box(((t0 + t1) / 2, SOFFIT - 0.22, -v), (t1 - t0, 0.44, 0.7), color=(120, 110, 100), mat=CONCRETE, ao=0.35, skip=("+y",))
        for u in (-49.8, -32.2):
            b.lathe([(0.45, -1.0), (0.45, SOFFIT - 0.4)], (u, 0, -v), sides=12, color=(170, 158, 140), mat=CONCRETE, ao=0.5)
        for u in (-45, -37, -28):
            b.box((u, SOFFIT - 0.06, -(v + 4.5)), (1.3, 0.1, 0.35), color=(255, 226, 184), mat=LAMP, light=2.0, prog=WITH_POWER)


def glass_wing(b, fine):
    """Teal glass over Front Street, seven metres beyond the old corner, braces standing behind the panes."""
    pane = b.glazing(1.5, 4.6, 1.46, 4.5, mull=(0, 1.6), mirror=0.5, blinds=0.0, level=0.012, cool=0.6, use=CIVIC, **TEAL)
    kw = dict(part=pane, color=(176, 188, 186), mat=PAINT)
    a, c, _, _, f, g = WING
    face(b, a, c, SOFFIT, STRIP, rows=3, **kw)
    face(b, g, a, SOFFIT, STRIP, rows=3, **kw)
    face(b, f, g, SOFFIT, STRIP, rows=3, **kw)
    under(b, Polygon(WING), SOFFIT, color=(196, 194, 188), mat=PAINT, ao=0.5, light=0.0016, prog=WITH_POWER)
    roof = [(-84.5, -71.0), (-19.4, -71.0), (-19.4, -73.2), (-2.7, -73.2), (-2.7, -71.2), (61.0, -71.2), (61.0, -62.5), (-78.2, -62.5), (-78.2, -57.0), (-84.5, -57.0)]
    floor(b, Polygon(roof), STRIP, color=MEMBRANE, mat=MATTE)
    sweep(b, WING, [(0.0, 0.0), (0.12, 0.0), (0.12, 0.35), (-0.3, 0.35), (-0.3, 0.0)], STRIP, color=(206, 212, 210), mat=PAINT)
    sweep(b, WING, [(0.0, 0.0), (0.08, 0.0), (0.08, 0.25), (0.0, 0.25)], SOFFIT, color=(190, 198, 196), mat=PAINT)
    # the grey rest of the old concourse towards the Cannon Center
    clad(b, (-19.4, -73.2), (-2.7, -73.2), 14.0, STRIP, w=2.0, color=(196, 196, 192))
    clad(b, (-19.4, -71.0), (-19.4, -73.2), -1.5, STRIP, w=2.0, color=(196, 196, 192))
    clad(b, (TUNNEL[1], -71.0), (-19.4, -71.0), -1.5, SOFFIT, w=2.0, color=(150, 134, 116), ao=0.7)
    clad(b, (50.0, -71.2), (69.8, -71.2), -0.5, STRIP, w=1.2, color=(190, 190, 186))
    # white braces, six pairs, seen through the glass
    n = 6
    for k in range(n):
        x0 = -80.0 + k * 10.2
        for s in (-1, 1):
            foot, head = x0 + 5.1, x0 + 5.1 + s * 4.6
            line = shapely.LineString([(foot, SOFFIT + 0.4), (head, STRIP - 0.6)]).buffer(0.16, cap_style="flat")
            sheet(b, line, (0, 0, 71.0), (1, 0, 0), (0, 1, 0), 0.015, color=(122, 146, 146), mat=PAINT)
    # the lower storey west of the road and its foot
    low = b.glazing(1.5, 5.2, 1.44, 5.0, mull=(0, 1.7), mirror=0.45, blinds=0.0, level=0.010, use=CIVIC, **TEAL)
    t = TUNNEL[0]
    face(b, (-72, -68.6), (t, -68.6), 0.2, SOFFIT, part=low, rows=1, color=(150, 158, 156), mat=PAINT)
    face(b, (-72, -62.5), (-72, -68.6), 0.2, SOFFIT, part=low, rows=1, color=(150, 158, 156), mat=PAINT)
    face(b, (-72, -68.6), (t, -68.6), -8.5, 0.2, color=(110, 84, 70), mat=BRICK)
    face(b, (-72, -57), (-72, -68.6), -8.5, 0.2, color=(110, 84, 70), mat=BRICK)
    face(b, (t, -68.6), (t, -62.5), -1.5, SOFFIT, color=(150, 134, 116), mat=CONCRETE, ao=0.6)
    for u, v in ((-82.6, -69.2), (-82.6, -59.0), (-76.0, -69.2)):
        b.lathe([(0.5, -8.5), (0.5, SOFFIT)], (u, 0, -v), sides=14, color=(202, 200, 194), mat=CONCRETE)
    at = (-24.6 - 9.4, -71.0), (1, 0)
    logo(b, at, -1.5, 5.9, 0.9, 1.4)
    letters(b, "RENASANT", at, 6.3, 7.1, 0.0, 6.2, color=(40, 48, 66), mat=PAINT, depth=0.1)
    letters(b, "CONVENTION CENTER", at, 5.85, 6.1, 0.0, 6.2, color=(40, 48, 66), mat=PAINT, depth=0.1)


def main_street(b, fine):
    """Ground floor glass behind round columns, the row of small floodlights, and the glass entry box."""
    shop = b.glazing(1.55, 5.2, 1.5, 5.0, mull=(0, 2.7), bar=0.05, frame=(96, 98, 100), glass=(26, 32, 36), mirror=0.25, blinds=0.0, recess=0.06, level=0.02, cool=0.4, use=CIVIC, shop=True)
    face(b, (68.8, -59), (68.8, 47.9), -0.5, 6.0, part=shop, rows=1, color=(110, 112, 114), mat=PAINT)
    face(b, (72.6, 47.0), (68.8, 47.0), -0.5, 6.0, color=(150, 150, 146), mat=CONCRETE)
    face(b, (68.8, 46.7), (72.6, 46.7), -0.5, 6.0, color=(150, 150, 146), mat=CONCRETE, ao=0.6)
    under(b, shapely.box(68.8, -59, 72.6, 47.9), 6.0, color=(170, 168, 162), mat=PAINT, ao=0.5, light=0.002, prog=WITH_POWER)
    for v in np.arange(-52.5, 46, 9.1):
        b.lathe([(0.62, -0.5), (0.62, 6.0)], (71.7, 0, -v), sides=16, color=(172, 172, 170), mat=PAINT, ao=0.8)
    for v in np.arange(-56, 46, 3.05):
        fine.beam((72.6, 6.9, -v), (73.7, 7.0, -v), 0.06, 0.06, color=(60, 62, 64), mat=PAINT)
        fine.box((73.8, 6.96, -v), (0.32, 0.24, 0.6), color=(60, 62, 64), mat=PAINT)
        fine.box((73.8, 6.83, -v), (0.26, 0.03, 0.5), color=(255, 232, 196), mat=LAMP, light=0.9, prog=WITH_POWER)

    s, n, out = -70.4, -59.0, 77.4
    for p, q in (((out, s), (out, n)), ((72.6, s), (out, s)), ((out, n), (72.6, n))):  # one hall behind each side, so one window with many bars
        w = abs(q[0] - p[0]) + abs(q[1] - p[1])
        side = b.glazing(w, 13.2, w - 0.05, 13.1, mull=(1.63, 2.2), mirror=0.55, blinds=0.0, level=0.006, cool=0.7, use=SHOP, shop=True, seed=0.02, frame=(196, 210, 208), glass=(34, 60, 66), bar=0.05, recess=0.05)
        face(b, p, q, 5.9, STRIP, rows=1, cols=1, part=side, color=(190, 200, 198), mat=PAINT)
    clad(b, (69.8, s), (72.6, s), 0, STRIP, w=1.2, color=(190, 190, 186))
    floor(b, shapely.box(61.0, s - 0.8, out, n), STRIP, color=(214, 216, 214), mat=PAINT)
    under(b, shapely.box(68.8, s, out, n), 5.9, color=(206, 206, 202), mat=PAINT, ao=0.6, light=0.004, prog=WITH_POWER)
    white = dict(color=(222, 224, 220), mat=PAINT)
    for v, k in ((s - 0.55, -1), (n + 0.55, 1)):  # upright white frames with a ladder of rungs
        for u in (out - 0.2, out - 2.6):
            b.box((u, (5.8 + STRIP) / 2, -v), (0.34, STRIP - 5.8, 0.34), **white)
        for y in np.arange(6.2, STRIP, 2.55):
            fine.beam((out - 2.6, y, -v), (out - 0.2, y, -v), 0.14, 0.14, **white)
            fine.beam((out - 0.2, y, -v), (out - 0.2, y, -(v - k * 0.55)), 0.12, 0.12, **white)
    # the pane over the top on steel fins
    quad(b, [(out - 4.4, STRIP + 0.55, -s + 0.6), (out + 2.1, STRIP + 0.15, -s + 0.6), (out + 2.1, STRIP + 0.15, -n - 0.6), (out - 4.4, STRIP + 0.55, -n - 0.6)], color=(150, 190, 186), mat=GLASS)
    quad(b, [(out - 4.4, STRIP + 0.52, -n - 0.6), (out + 2.1, STRIP + 0.12, -n - 0.6), (out + 2.1, STRIP + 0.12, -s + 0.6), (out - 4.4, STRIP + 0.52, -s + 0.6)], color=(120, 160, 158), mat=PAINT, ao=0.7)
    for v in np.linspace(s, n, 8):
        fine.beam((out - 0.1, STRIP - 0.5, -v), (out + 2.0, STRIP + 0.05, -v), 0.05, 0.22, color=(110, 122, 124), mat=PAINT)
    # portal
    grey = dict(color=(176, 178, 178), mat=PAINT)
    lobby = b.glazing(1.4, 5.9, 1.36, 5.7, mull=(0, 2.6), bar=0.05, frame=(110, 114, 116), glass=(30, 38, 42), mirror=0.2, blinds=0.0, recess=0.05, level=0.03, cool=0.3, use=CIVIC, shop=True)
    face(b, (74.6, s), (74.6, n), -0.5, 5.9, part=lobby, rows=1, color=(150, 152, 152), mat=PAINT)
    face(b, (72.6, s), (74.6, s), -0.5, 5.9, color=(150, 152, 152), mat=PAINT)
    face(b, (74.6, n), (68.8, n), -0.5, 5.9, color=(150, 152, 152), mat=PAINT)
    mid = (s + n) / 2 + 0.4
    for v in (mid - 3.05, mid + 3.05):
        b.box((76.6, 2.4, -v), (4.4, 5.8, 1.1), **grey)
    b.box((76.6, 4.85, -mid), (4.4, 1.5, 7.2), **grey)
    face(b, (75.4, mid - 2.5), (75.4, mid + 2.5), 0.4, 4.1, part=b.glazing(1.25, 3.7, 1.2, 3.5, mull=(0, 2.5), frame=(60, 62, 64), glass=(20, 24, 26), mirror=0.1, blinds=0.0, recess=0.05, level=0.03, cool=0.2, use=CIVIC, shop=True), rows=1, color=(70, 72, 74), mat=PAINT)
    sign = (78.8, mid - 1.6), (0, 1)
    logo(b, sign, 0.0, 4.75, 0.45, 0.7)
    letters(b, "RENASANT", sign, 4.95, 5.35, 0.6, 3.4, color=(40, 60, 118), mat=PAINT, depth=0.06)
    letters(b, "255", ((78.8, mid - 3.35), (0, 1)), 2.9, 3.2, 0.0, 0.7, font="barlow-condensed", color=(60, 62, 66), mat=PAINT, depth=0.04)


def yard(b):
    """Lorry yard where the annex once ended in a curve, screened from Main Street, dock doors along the hall."""
    kw = dict(color=(214, 214, 210), mat=PAINT)
    line = [(70.8, 47.9), (70.8, 88.0), (58.0, 90.5)]
    for p, q in zip(line, line[1:]):
        p, q = np.array(p), np.array(q)
        t = (q - p) / np.linalg.norm(q - p)
        o = np.array([t[1], -t[0]]) * 0.15
        clad(b, p + o, q + o, -0.5, 4.2, w=2.4, h=4.4, color=(212, 212, 208))
        clad(b, q - o, p - o, -0.5, 4.2, w=2.4, h=4.4, color=(204, 204, 200))
        quad(b, [up(p + o, 4.2), up(q + o, 4.2), up(q - o, 4.2), up(p - o, 4.2)], **kw)
        face(b, q + o, q - o, -0.5, 4.2, **kw)
        face(b, p - o, p + o, -0.5, 4.2, **kw)
    for u in np.arange(36.5, 68, 5.2):
        b.box((u, 2.75, -48.0), (3.3, 3.3, 0.24), color=(202, 200, 192), mat=PAINT)
        b.box((u, 0.7, -48.3), (3.6, 1.0, 0.7), color=(50, 50, 50), mat=RUBBER)
        b.box((u, 5.2, -48.1), (0.4, 0.3, 0.3), color=(255, 222, 170), mat=LAMP, light=1.2)


def build():
    b, fine = MeshBuilder("convention"), MeshBuilder("convention-fine")
    b.ground = fine.ground = 0.6
    hall(b)
    roof_things(b, fine)
    west_front(b, fine)
    signs(b)
    passage(b, fine)
    glass_wing(b, fine)
    main_street(b, fine)
    yard(b)
    return b, fine
