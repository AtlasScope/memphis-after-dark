"""The Pinch: what is left of the oldest shops of Memphis, on North Main Street between Jackson and Overton avenues.

Plans and roofs come from lidar (2017) and the aerial photograph of June 2025; number and form of the windows on Main
Street from photographs taken for the National Register in August 1978, colours of today from the aerial and a panorama of
2016. The rears and the shop windows are reconstructed. The one building newer than the lidar, 352, has a guessed height.
Zero is in the middle of Main Street's block, 76.5 m above sea level; the street falls from 78 to 75.5 m towards the north.
"""
from town import *

LINTEL = (206, 200, 188)
DARK_BRICK, RED, OCHRE, CREAM = (116, 70, 58), (150, 88, 74), (182, 150, 104), (206, 198, 182)
GREEN = (64, 96, 86)
VACANT = dict(level=0.0)  # these windows never light up
EMPTY = VACANT | dict(seed=0.6453)  # a number for which the shader pastes paper on the glass of a shop


def corner_shop(m, f):
    """343 to 347 North Main: pale brick, round-headed windows in threes, built for two shops. Architects work here now."""
    front = rect(-40.2, -24.3, -20.8, -8.3)
    olive = (164, 146, 116)
    shell(m, front, FOOT, (9.3, 10.9), (9.9, 11.95), CREAM, skip=(1, 0))
    a, c = side(front, 1)
    n = axes(a, c)[2]
    brick = dict(color=CREAM, mat=BRICK)
    round_ = m.glazing(1.24, 4.1, 0.94, 2.75, lift=-0.1, recess=0.2, mull=(0, 1.5), arch=1, frame=(84, 74, 66), use=OFFICE, level=0.012, blinds=0.45)
    marks = [(s + d, 1.24, round_) for s in (4.0, n - 4.0) for d in (-1.24, 0, 1.24)]
    shopfront(m, f, a, c, 1.3, 5.2, 6, frame=(84, 66, 56), base=(112, 92, 80), sign=(66, 56, 52), post=(96, 78, 66), level=0.016, use=OFFICE + ONE_ROOM)
    wall(m, a, c, FOOT, 1.3, **brick)
    wall(m, a, c, 5.2, 5.75, **brick)
    cells(m, a, c, 5.75, 9.85, marks, **brick)
    wall(m, a, c, 9.85, 11.95, **brick)
    rails(f, a, c, [5.75], 0.16, 0.1, color=LINTEL, mat=STONE)
    for s, *_ in marks:
        hood(f, a, c, [s], 0.94, 8.62, rise=0.47, thick=0.22, out=0.07, steps=7, color=(188, 176, 156), mat=BRICK)
    for s in (2.6, 5.4, n - 5.4, n - 2.6):
        disc(f, *on_wall(a, c, s, 10.35), 0.34, 0.08, sides=12, r0=0.17, color=(186, 172, 150), mat=BRICK)
        disc(f, *on_wall(a, c, s, 10.35), 0.17, 0.02, sides=8, color=(40, 38, 36), mat=PAINT)
    corbels(f, a, c, 11.15, step=0.62, w=0.24, h=0.34, d=0.14, band=0.16, **brick)
    # The long wall on Jackson Avenue and the lower rear.
    rear = rect(-66.6, -24.3, -40.2, -16.4)
    shell(m, rear, FOOT, 9.15, 9.9, olive, skip=(0, 1))
    shell(m, rect(-66.6, -16.4, -40.2, -8.3), FOOT, 6.4, 7.0, olive, skip=(0, 1))
    high = sash(m, 3.3, 3.8, 1.05, 2.1, lift=0.1, frame=(96, 88, 78), level=0.008)
    low = m.glazing(3.3, 3.9, 1.2, 1.5, lift=0.5, recess=0.2, mull=(0.6, 0.75), frame=(80, 76, 70), use=OFFICE, level=0.008)
    for a, c, color, top, k in ((*side(front, 0), CREAM, 9.9, 5), (*side(rear, 0), olive, 9.9, 8)):
        kw = dict(color=color, mat=BRICK)
        wall(m, a, c, FOOT, 1.9, **kw)
        wall(m, a, c, 1.9, 5.6, part=low, cols=k, rows=1, **kw)
        wall(m, a, c, 5.6, 9.2, part=high, cols=k, rows=1, **kw)
        wall(m, a, c, 9.2, top, **kw)
    a, c = side(front, 0)
    m.flat([up(a, 9.9), up(c, 9.9), up(c, 11.95)], [(0, 1, 2)], color=CREAM, mat=BRICK)
    door = m.glazing(3.2, 4.0, 2.6, 3.3, lift=-0.3, recess=0.18, mull=(0, 0.55), bar=0.02, frame=(120, 116, 108), glass=(120, 116, 108), **VACANT)
    a, c = side(rear, 3)
    cells(m, a, c, 1.6, 5.6, [(4.6, 3.2, door)], color=olive, mat=BRICK)
    equipment_on(m, [(-30, -14, 2.2, 1.4, 1.0), (-33.5, -14.4, 1.3, 1.3, 0.8), (-35, -19.6, 2.8, 1.5, 1.2), (-56, -13, 2.4, 1.6, 1.1)], lambda u, v: 6.4 if u < -40 else 9.3 + (u + 40.2) / 19.4 * 1.6)


def printers(m, f):
    """349 to 351: brown brick, a shallow gable on the parapet, the printer's name on a white board."""
    ring = rect(-41.2, -8.3, -20.8, 2.75)
    brick = dict(color=(158, 102, 88), mat=BRICK)
    shell(m, ring, FOOT, (8.6, 9.3), (9.4, 10.6), brick["color"], skip=(1,), coping=(170, 150, 140))
    a, c = side(ring, 1)
    n = axes(a, c)[2]
    w = sash(m, 0.98, 3.3, 0.8, 2.15, frame=(196, 188, 176), level=0.01)
    marks = [(n / 2 + s, 0.98, w) for s in (-4.35, -3.37, -2.39, -1.41, 1.41, 2.39, 3.37, 4.35)] + [(n / 2, 0.8, sash(m, 0.8, 3.3, 0.55, 1.7, lift=0.2, frame=(196, 188, 176), level=0.01))]
    shopfront(m, f, a, c, 0.4, 4.3, 5, frame=(196, 190, 178), base=(178, 170, 160), sign=(224, 220, 210), post=(206, 200, 190), level=0.014, use=OFFICE + ONE_ROOM)
    wall(m, a, c, FOOT, 0.4, **brick)
    wall(m, a, c, 4.3, 5.1, color=(224, 220, 210), mat=PAINT)
    cells(m, a, c, 5.1, 8.4, marks, **brick)
    sheet(m, Polygon([(0, 0), (n, 0), (n, 2.2), (n * 0.72, 2.2), (n / 2, 2.8), (n * 0.28, 2.2), (0, 2.2)]), *on_wall(a, c, 0, 8.4), (0, 1, 0), 0.0, -0.3, **brick)
    f.text("C.A. DAVIS PRINTING CO.", *on_wall(a, c, n / 2, 4.52, 0.15), (0, 1, 0), 0.42, font="oswald", weight=600, depth=0.02, curve=2, color=(60, 58, 60), mat=PAINT)
    rails(f, a, c, [5.45, 9.75], 0.15, 0.09, color=(182, 160, 148), mat=STONE)
    for s in (2.0, n / 2, n - 2.0):
        ribs(f, a, c, [s], 9.0, 9.24, 0.5, 0.04, color=(60, 50, 46), mat=BRICK, foot=True)


def shippers(m, f):
    """355: a low shed behind a walled yard, from where a barbecue house sends its ribs out."""
    brick = dict(color=(158, 142, 126), mat=BRICK)
    # The south half reaches further back than the north half.
    for ring, skip in ((rect(-46.7, 2.75, -25.1, 9.2), (1, 0)), (rect(-42.9, 9.2, -25.1, 13.75), (1, 2))):
        shell(m, ring, FOOT, (5.15, 5.4), (5.3, 6.1), brick["color"], skip=skip, cover=(196, 194, 188), thick=0.25)
    wall(m, (-46.7, 2.75), (-41.2, 2.75), FOOT, 5.5, **brick)
    a, c = (-25.1, 2.75), (-25.1, 13.75)
    front = m.glazing(3.6, 3.6, 2.7, 2.8, lift=-0.2, recess=0.16, mull=(1.35, 2.1), frame=(56, 50, 46), use=SHOP, shop=False, level=0.012)
    wall(m, a, c, FOOT, 0.3, **brick)
    wall(m, a, c, 0.3, 3.9, part=front, cols=3, rows=1, **brick)
    wall(m, a, c, 3.9, 6.1, **brick)
    for v0, v1 in ((2.75, 2.95), (13.55, 13.75)):
        blk(m, -25.1, -22.4, v0, v1, FOOT, 2.3, color=(150, 134, 118), mat=BRICK)
    railing(f, [(-22.5, 2.9, 0.3), (-22.5, 7.2, 0.3)], h=1.7, post=2.1, kind="bars", step=0.2)
    railing(f, [(-22.5, 9.0, 0.3), (-22.5, 13.6, 0.3)], h=1.7, post=2.1, kind="bars", step=0.2)
    for v in (4.0, 5.6, 11.4, 12.7):
        bush(f, (-23.7, v), 0.15, 0.55, 1.4, seed=int(v * 10), color=(60, 78, 46))
    equipment_on(m, [(-31.5, 10.8, 2.4, 1.6, 0.9), (-30.6, 6.9, 1.4, 1.4, 0.8), (-36.6, 12.6, 3.4, 0.9, 0.5)], 5.35)


def bottlers(m, f):
    """357: three wide sashes over three shop bays, bands of stone, a raised panel in the parapet; painted white since."""
    ring = rect(-45.2, 13.75, -21.0, 22.2)
    white = dict(color=(212, 206, 194), mat=BRICK)
    shell(m, ring, FOOT, (8.75, 9.8), (9.5, 11.1), (166, 150, 138), skip=(1,), cover=(74, 80, 92))
    a, c = side(ring, 1)
    n = axes(a, c)[2]
    big = sash(m, 1.9, 3.6, 1.4, 2.5, lift=0.1, frame=(96, 78, 64), level=0.012)
    at = [n / 2 - 2.45, n / 2, n / 2 + 2.45]
    shopfront(m, f, (a[0], a[1] + 0.5), (c[0], c[1] - 0.5), 0.0, 4.5, 3, frame=(96, 78, 64), base=(150, 112, 96), sign=(222, 218, 208), post=(218, 212, 200), level=0.016, use=OFFICE + ONE_ROOM)
    ribs(m, a, c, [0.3, n - 0.3], FOOT, 10.9, 0.6, 0.1, **white)
    wall(m, a, c, FOOT, 0.0, **white)
    wall(m, a, c, 4.5, 5.3, **white)
    cells(m, a, c, 5.3, 8.9, [(s, 1.9, big) for s in at], **white)
    wall(m, a, c, 8.9, 11.1, **white)
    lintels(f, a, c, at, 1.4, 5.95, 8.45)
    rails(m, a, c, [5.05, 9.05, 10.6], 0.2, 0.12, color=(226, 222, 212), mat=STONE)
    ribs(m, a, c, [n / 2], 10.8, 11.75, 4.4, 0.06, back=0.3, free=(11.0, 11.75), **white)
    ribs(f, a, c, at, 9.75, 10.0, 0.62, 0.03, color=(70, 60, 54), mat=PAINT, foot=True)
    equipment_on(m, [(-31.6, 17.6, 3.0, 1.7, 1.2)], 9.2)


def westys(m, f):
    """346: a bar and grill at the corner of Jackson Avenue from 1983 until August 2026; the walls date from 1999."""
    ring = rect(4.0, -24.2, 21.8, -16.75)
    brick = dict(color=(134, 76, 62), mat=BRICK)
    shell(m, ring, FOOT, (5.25, 4.7), (6.1, 5.3), brick["color"], skip=(3, 0))
    blk(m, 21.8, 28.6, -21.6, -16.75, FOOT, 4.4, color=(150, 120, 104), mat=BRICK)
    shut = m.glazing(2.4, 3.0, 1.75, 2.0, lift=0.1, recess=0.14, mull=(0.87, 1.35), frame=(48, 70, 58), use=SHOP, blinds=0.8, **VACANT)
    for i, k, y in ((3, 3, 1.0), (0, 7, 1.0)):
        a, c = side(ring, i)
        wall(m, a, c, FOOT, y, **brick)
        wall(m, a, c, y, 4.0, part=shut, cols=k, rows=1, **brick)
        wall(m, a, c, 4.0, 5.3, **brick)
        rails(f, a, c, [5.05], 0.14, 0.08, color=(190, 176, 160), mat=STONE)
    a, c = side(ring, 3)
    wall(m, a, c, 5.3, 6.1, **brick)
    s, e = side(ring, 0)
    m.flat([up(s, 5.3), up(e, 5.3), up(s, 6.1)], [(0, 1, 2)], **brick)
    awning(m, tuple(np.array(a) + (0, -0.2)), tuple(np.array(c) + (0, 0.2)), 4.3, out=1.3, drop=0.7, color=(36, 72, 54))
    f.text("WESTY'S", *on_wall(a, c, 3.7, 4.72, 0.06), (0, 1, 0), 0.62, font="bevan", depth=0.08, curve=2, color=(196, 60, 44), mat=PAINT)
    equipment_on(m, [(14, -20, 2.2, 1.5, 1.1), (17.6, -20.5, 1.4, 1.4, 0.9)], 4.95)


def three_floors(m, f, ring, roof_, top, y, color, sides, coping, cornice, use, level=0.01):
    """A narrow front of three windows over three on a shop: the common house of the street. y: floors of the storeys."""
    kw = dict(color=color, mat=BRICK)
    shell(m, ring, FOOT, roof_, top, sides, skip=(3,), coping=coping)
    a, c = side(ring, 3)
    n = axes(a, c)[2]
    at = [n / 2 - n * 0.285, n / 2, n / 2 + n * 0.285]
    for lo, hi in zip(y[1:], y[2:]):
        h = min(2.35, (hi - lo) - 1.35)
        cells(m, a, c, lo, hi, [(s, 1.7, sash(m, 1.7, hi - lo, 1.02, h, frame=(214, 208, 196), use=use, level=level)) for s in at], **kw)
        lintels(f, a, c, at, 1.02, (lo + hi - h) / 2, (lo + hi + h) / 2, color=LINTEL)
    e = top[0] if isinstance(top, tuple) else top
    wall(m, a, c, FOOT, y[0], **kw)
    wall(m, a, c, y[-1], e, **kw)
    corbels(f, a, c, e - cornice, step=0.42, w=0.2, h=0.36, d=0.2, band=0.26, **kw)
    rails(m, a, c, [e - cornice + 0.36], 0.24, 0.24, **kw)
    return a, c, n


def studio(m, f):
    """348: three floors, now painted the colour of mustard."""
    a, c, _ = three_floors(m, f, rect(4.0, -16.75, 22.0, -8.75), (11.6, 11.0), (12.0, 11.35), [0.7, 4.7, 8.0, 11.0], OCHRE, (150, 143, 134), (190, 180, 160), 0.85, OFFICE)
    shopfront(m, f, a, c, 0.7, 4.7, 3, frame=(70, 58, 48), base=(94, 70, 54), sign=(78, 62, 50), post=(84, 68, 54), level=0.018, use=OFFICE + ONE_ROOM)
    equipment_on(m, [(15, -11.5, 2.0, 1.3, 1.0)], 11.2)


def infill(m, f):
    """352: put up after the lidar flight; plan and white roof from the aerial, everything else assumed."""
    grey = dict(color=(120, 82, 70), mat=BRICK)
    shell(m, rect(7.6, -2.7, 42.4, 5.8), FOOT, (8.4, 7.4), (8.9, 7.9), grey["color"], coping=(60, 58, 56))
    shell(m, rect(7.6, -8.7, 24.6, -2.7), FOOT, (8.4, 7.9), (8.9, 8.35), grey["color"], skip=(2,), coping=(60, 58, 56))
    ring = rect(4.2, -8.7, 7.6, 5.8)
    shell(m, ring, FOOT, 7.3, 7.9, grey["color"], skip=(1, 3), coping=(60, 58, 56))
    a, c = side(ring, 3)
    wide = m.glazing(3.6, 3.4, 2.9, 2.3, lift=0.0, recess=0.2, mull=(1.45, 0), frame=(42, 42, 44), use=OFFICE, level=0.012)
    shopfront(m, f, a, c, 0.3, 4.0, 4, frame=(42, 42, 44), base=(60, 58, 56), sign=(50, 48, 48), post=(48, 46, 46), level=0.014, use=OFFICE + ONE_ROOM)
    wall(m, a, c, FOOT, 0.3, **grey)
    wall(m, a, c, 4.0, 7.4, part=wide, cols=4, rows=1, **grey)
    wall(m, a, c, 7.4, 7.9, **grey)
    equipment_on(m, [(16, 1.4, 2.6, 1.6, 1.2), (28.6, 2.0, 2.6, 1.6, 1.2), (20, -5.4, 1.6, 1.6, 0.9), (35, 2.6, 1.6, 1.4, 0.9)], 8.0)


def arches(m, f):
    """356: three tall pointed lights side by side in a white front, under a cornice on brackets."""
    ring = rect(4.0, 5.8, 43.3, 13.25)
    white = dict(color=(216, 211, 200), mat=PAINT)
    brick = dict(color=(120, 74, 62), mat=BRICK)
    shell(m, ring, FOOT, (10.05, 5.2), (10.55, 5.9), (188, 178, 164), skip=(3,))
    a, c = side(ring, 3)
    n = axes(a, c)[2]
    shopfront(m, f, a, c, 0.2, 4.6, 3, frame=(216, 211, 200), base=(196, 190, 178), sign=(216, 211, 200), post=(222, 217, 206), use=SHOP, **EMPTY)
    wall(m, a, c, FOOT, 0.2, **white)
    at = [n / 2 - 1.38, n / 2, n / 2 + 1.38]
    clear_wall(m, f, a, c, (4.6, 8.75), [lancet(s, 0.92, 5.15, 8.3, steps=4, sharp=0.72) for s in at], depth=0.24, pane=(0.46, 1.5), **white)
    for s in at:
        sheet(f, lancet(s, 1.16, 5.0, 8.52, steps=4, sharp=0.72).difference(lancet(s, 0.92, 4.9, 8.3, steps=4, sharp=0.72)), *on_wall(a, c, 0, 0), (0, 1, 0), 0.07, 0.0, **white)
    ribs(f, a, c, [n / 2 + d for d in (-2.07, -0.69, 0.69, 2.07)], 4.95, 8.0, 0.2, 0.12, **white)
    corbels(f, a, c, 8.75, step=0.74, w=0.18, h=0.5, d=0.3, band=0.16, **brick)
    rails(m, a, c, [9.24], 0.2, 0.42, **brick)
    wall(m, a, c, 8.75, 10.55, **brick)
    equipment_on(m, [(14, 9.4, 2.2, 1.5, 1.1), (24, 9.8, 1.6, 1.4, 0.9)], lambda u, v: 10.05 - (u - 4) / 39.3 * 4.85)


def coffee_house(m, f):
    """358, of 1895: three floors of dark brick with chimneys, the yard beside it and the rear house."""
    ring = rect(4.0, 13.25, 30.6, 21.9)
    a, c, n = three_floors(m, f, ring, (14.1, 12.2), (14.75, 12.7), [0.0, 4.9, 9.2, 13.0], DARK_BRICK, (124, 76, 62), (150, 120, 104), 1.0, SHOP)
    shopfront(m, f, a, c, 0.0, 4.9, 3, frame=(38, 36, 36), base=(40, 38, 38), sign=(44, 42, 42), post=(46, 44, 44), use=SHOP, **EMPTY)
    for v in (13.9, 21.2):
        blk(m, 4.3, 5.1, v - 0.5, v + 0.5, 13.6, 15.7, color=DARK_BRICK, mat=BRICK)
    blk(m, 12.3, 15.2, 14.6, 19.8, 13.6, 17.0, color=(208, 204, 196), mat=PAINT)
    for u, v, w, d, h in ((7.6, 17, 2.4, 1.6, 1.0), (9.8, 19.4, 1.4, 1.4, 0.9), (20, 17, 2.2, 1.5, 1.0)):
        blk(m, u - w / 2, u + w / 2, v - d / 2, v + d / 2, 13.2, 14.1 - (u - 4) * 0.07 + h, color=(176, 178, 176), mat=METAL)
    back = rect(39.3, 13.0, 48.8, 21.6)
    brick = dict(color=(148, 84, 70), mat=BRICK)
    shell(m, back, FOOT - 2, 7.85, 8.6, brick["color"], skip=(1,), coping=(196, 190, 180))
    a, c = side(back, 1)
    n = axes(a, c)[2]
    pane = sash(m, 1.9, 3.3, 1.2, 1.9, frame=(224, 220, 212), use=FLATS)
    at = [n / 2 - 2.6, n / 2, n / 2 + 2.6]
    wall(m, a, c, FOOT - 2, -1.9, **brick)
    cells(m, a, c, -1.9, 1.7, [(s, 1.9, sash(m, 1.9, 3.6, 1.2, 2.3, frame=(224, 220, 212), use=FLATS)) for s in at], **brick)
    wall(m, a, c, 1.7, 3.0, **brick)
    cells(m, a, c, 3.0, 6.3, [(s, 1.9, pane) for s in at], **brick)
    wall(m, a, c, 6.3, 8.6, **brick)
    lintels(f, a, c, at, 1.2, 3.7, 5.6)
    # The owner of the coffee house hung lights in the alley and over the pavement when the street lamps failed in 2024.
    for u in (6.0, 12.0, 18.0, 24.0):
        festoon(f, [(u, 21.9, 5.0), (u + 3.0, 26.25, 4.7)], sag=0.35)
    festoon(f, [(3.4, -8.7, 4.9), (1.2, -2.0, 5.2), (3.4, 5.8, 4.9), (1.2, 9.6, 5.2), (3.4, 13.25, 4.9), (1.2, 17.6, 5.2), (3.4, 21.9, 4.9), (1.2, 26.4, 5.0)], sag=0.3)


def pub(m, f):
    """362 to 368: one floor behind cast-iron columns, long an Irish pub."""
    ring = rect(4.0, 26.25, 36.4, 37.7)
    dark = dict(color=(112, 74, 62), mat=BRICK)
    shell(m, ring, FOOT, (5.5, 3.75), (5.95, 4.4), dark["color"], skip=(3,), cover=(92, 100, 112))
    shell(m, rect(9.6, 37.7, 25.5, 43.8), FOOT, 4.0, 4.3, (150, 128, 112), skip=(0,), cover=(84, 92, 104))
    a, c = side(ring, 3)
    n = axes(a, c)[2]
    shopfront(m, f, a, c, -0.4, 3.5, 5, frame=GREEN, base=(54, 80, 72), sign=GREEN, post=GREEN, use=OFFICE + ONE_ROOM, level=0.014, cool=0.0)
    wall(m, a, c, FOOT, -0.4, **dark)
    wall(m, a, c, 3.5, 5.95, **dark)
    for s in grid(0.3, n - 0.3, 5):
        p = np.asarray(a, float) + axes(a, c)[0] * s + axes(a, c)[1] * 0.16
        f.lathe([(0.16, -0.4), (0.16, -0.2), (0.12, -0.12), (0.10, 2.8), (0.13, 2.86), (0.10, 2.92), (0.19, 3.28), (0.21, 3.4)], center=up(p, 0.0), sides=10, color=GREEN, mat=PAINT)
    rails(m, a, c, [3.95, 5.5], 0.16, 0.1, color=(176, 160, 146), mat=STONE)
    equipment_on(m, [(18, 31, 2.4, 1.5, 1.1), (28, 33.4, 2.4, 1.5, 1.1), (33, 29.4, 1.5, 1.5, 0.9)], 4.4)


def synagogue(m, f):
    """112 Jackson Avenue: a small synagogue later used as a bar, brick piers round an arched window."""
    ring = rect(38.5, -22.8, 49.7, -2.5)
    brick = dict(color=(128, 74, 60), mat=BRICK)
    shell(m, ring, FOOT, 7.8, 8.45, brick["color"], skip=(0, 1), cover=(82, 86, 96))
    a, c = side(ring, 0)
    n = axes(a, c)[2]
    gable_ = Polygon([(0, 0), (n, 0), (n, 9.15), (n - 1.5, 9.15), (n - 1.5, 8.75), (n / 2 + 2.6, 8.75), (n / 2 + 2.1, 9.7), (n / 2 + 1.0, 10.4), (n / 2 - 1.0, 10.4), (n / 2 - 2.1, 9.7), (n / 2 - 2.6, 8.75), (1.5, 8.75), (1.5, 9.15), (0, 9.15)])
    arch_ = lancet(n / 2, 2.7, 2.6, 6.6, steps=7, sharp=0.5)
    holes = [arch_] + [box(s - 0.5, y, s + 0.5, y + 1.9) for s in (1.75, n - 1.75) for y in (1.0, 4.7)] + [box(n / 2 - 1.0, -0.2, n / 2 + 1.0, 2.3)]
    clear_wall(m, f, a, c, gable_, holes, pane=(0.66, 0.95), frame=(150, 136, 120), **brick)
    wall(m, a, c, FOOT, 0.0, **brick)
    sheet(m, gable_.difference(box(-1, -1, n + 1, 8.0)), *on_wall(c, a, 0, 0, 0.35), (0, 1, 0), 0.0, **brick)
    ribs(m, a, c, [0.42, 3.0, n - 3.0, n - 0.42], FOOT, 9.5, 0.62, 0.2, back=0.1, **brick)
    ribs(f, a, c, [0.42, 3.0, n - 3.0, n - 0.42], 9.5, 9.95, 0.74, 0.28, back=0.2, color=(206, 200, 188), mat=STONE, foot=True)
    sheet(f, lancet(n / 2, 3.2, 2.45, 6.9, steps=7, sharp=0.5).difference(lancet(n / 2, 2.7, 2.3, 6.6, steps=7, sharp=0.5)), *on_wall(a, c, 0, 0), (0, 1, 0), 0.09, 0.0, color=(206, 200, 188), mat=STONE)
    a, c = side(ring, 1)
    tall = m.glazing(3.2, 5.4, 1.2, 3.6, lift=0.1, recess=0.2, mull=(0.6, 0.9), arch=1, frame=(90, 78, 68), use=CHURCH, **VACANT)
    wall(m, a, c, FOOT, 1.0, **brick)
    wall(m, a, c, 1.0, 6.4, part=tall, cols=6, rows=1, **brick)
    wall(m, a, c, 6.4, 8.45, **brick)
    n = axes(a, c)[2]
    ribs(m, a, c, grid(0.4, n - 0.4, 6), FOOT, 7.7, 0.5, 0.16, **brick)


def ballroom(m, f):
    """330: white stucco with eight tall windows in a row; a hall for weddings."""
    white, side_ = dict(color=(222, 218, 208), mat=PAINT), dict(color=(182, 196, 178), mat=PAINT)
    ring = rect(4.0, -85.7, 30.8, -74.8)
    shell(m, ring, FOOT, (11.35, 10.85), (11.85, 11.4), side_["color"], skip=(3, 2), mat=PAINT)
    shell(m, rect(4.0, -74.8, 23.8, -67.9), FOOT, (11.35, 11.0), (11.85, 11.55), side_["color"], skip=(3, 0), mat=PAINT)
    wall(m, (30.8, -74.8), (23.8, -74.8), 5.0, 11.4, **side_)
    blk(m, 23.8, 30.8, -74.8, -67.9, FOOT, 7.4, color=(196, 190, 178), mat=PAINT)
    shell(m, rect(30.8, -85.6, 49.7, -67.7), FOOT - 1, (5.8, 4.8), (6.55, 5.6), (200, 190, 176), skip=(3,), mat=PAINT)
    a, c = (4.0, -67.9), (4.0, -85.7)
    n = axes(a, c)[2]
    tall = sash(m, n / 8, 4.0, 1.05, 2.75, lift=0.05, frame=(110, 104, 96), use=SHOP, level=0.012)
    shopfront(m, f, a, c, 2.0, 5.7, 5, frame=(48, 46, 46), base=(70, 66, 64), sign=(222, 218, 208), post=(60, 58, 58), use=OFFICE + ONE_ROOM, level=0.012, cool=0.0)
    wall(m, a, c, FOOT, 2.0, **white)
    wall(m, a, c, 5.7, 6.5, **white)
    wall(m, a, c, 6.5, 10.5, part=tall, cols=8, rows=1, **white)
    wall(m, a, c, 10.5, 11.85, **white)
    lintels(f, a, c, [(k + 0.5) * n / 8 for k in range(8)], 1.05, 7.17, 9.92, color=(230, 226, 216), mat=PAINT)
    course(m, [a, c], [(0.0, 0.0), (0.12, 0.05), (0.2, 0.24), (0.34, 0.34), (0.34, 0.46), (0.0, 0.5)], 11.05, **white)
    equipment_on(m, [(35.5, -71.8, 2.8, 1.6, 1.2), (35.5, -80.6, 2.8, 1.6, 1.2), (26.5, -80.4, 1.4, 1.4, 0.9)], 5.4)


def jackson(m, f):
    """111 Jackson Avenue, a restaurant in a narrow single floor, and the red brick house beside it."""
    ring = rect(28.0, -67.7, 34.6, -42.2)
    tan = dict(color=(168, 118, 98), mat=BRICK)
    shell(m, ring, FOOT, 4.95, 5.9, tan["color"], skip=(2,))
    a, c = side(ring, 2)
    shopfront(m, f, a, c, 0.5, 3.9, 3, frame=(52, 48, 46), base=(80, 60, 50), sign=(120, 40, 34), post=(60, 52, 48), use=SHOP + ONE_ROOM, level=0.026, cool=0.0)
    wall(m, a, c, FOOT, 0.5, **tan)
    wall(m, a, c, 3.9, 5.9, **tan)
    corbels(f, a, c, 5.2, step=0.5, w=0.2, h=0.3, d=0.14, band=0.14, **tan)
    red = dict(color=(162, 92, 80), mat=BRICK)
    house = rect(35.3, -64.2, 49.5, -43.8)
    shell(m, house, FOOT - 1, (6.1, 5.3), (6.7, 6.2), red["color"], skip=(1,), coping=(180, 130, 118))
    m.flat([up((41.5, -56.0), 5.7), up((35.6, -56.0), 6.0), up((35.6, -58.8), 7.6), up((41.5, -58.8), 7.4)], [(0, 1, 2, 3)], color=(120, 118, 120), mat=MATTE)
    m.flat([up((35.6, -61.6), 6.0), up((41.5, -61.6), 5.7), up((41.5, -58.8), 7.4), up((35.6, -58.8), 7.6)], [(0, 1, 2, 3)], color=(120, 118, 120), mat=MATTE)
    m.flat([up((41.5, -61.6), 5.7), up((41.5, -56.0), 5.7), up((41.5, -58.8), 7.4)], [(0, 1, 2)], **red)
    a, c = side(house, 1)
    n = axes(a, c)[2]
    w = sash(m, 3.2, 3.2, 1.5, 1.9, frame=(228, 224, 216), use=OFFICE, level=0.01)
    wall(m, a, c, FOOT - 1, 0.6, **red)
    wall(m, a, c, 0.6, 3.8, part=w, cols=6, rows=1, **red)
    wall(m, a, c, 3.8, 6.2, **red)
    lintels(f, a, c, [(k + 0.5) * n / 6 for k in range(6)], 1.5, 1.25, 3.15)
    equipment_on(m, [(43.6, -60.0, 1.8, 1.4, 1.0)], 5.5)


def sheds(m, f):
    """What stands alone north of Overton Avenue: a metal hall, and a produce house under a bowstring roof."""
    white = dict(color=(218, 214, 206), mat=PAINT)
    ring = rect(-64.8, 92.3, -44.0, 115.9)
    for a, c in (side(ring, 1), side(ring, 3)):
        wall(m, a, c, FOOT - 2, 5.9, **white)
    slit = m.glazing(3.4, 2.4, 1.1, 0.8, lift=0.2, recess=0.1, mull=(0.55, 0), frame=(90, 88, 84), use=WAREHOUSE, level=0.006)
    a, c = side(ring, 1)
    wall(m, a, c, 0.6, 3.0, 0.03, part=slit, cols=6, rows=1, **white)
    for a, c in (side(ring, 0), side(ring, 2)):
        n = axes(a, c)[2]
        sheet(m, Polygon([(0, -4.5), (n, -4.5), (n, 5.9), (n / 2, 8.1), (0, 5.9)]), *on_wall(a, c, 0, 0), (0, 1, 0), 0.0, color=(206, 200, 190), mat=BRICK)
    q = [(-44.0, 92.3), (-44.0, 115.9), (-64.8, 115.9), (-64.8, 92.3)]
    gable(m, q, 5.95, 2.2, over=0.25, thick=0.12, color=(96, 112, 136), mat=CORRUGATED)

    brick = dict(color=(146, 104, 88), mat=BRICK)
    v0, v1, u0, u1 = 119.4, 137.8, 13.0, 44.6
    rust = dict(color=(120, 94, 80), mat=METAL)
    prof = [(v0, 2.0), (v0 + 1.3, 3.0), (v0 + 3.4, 3.65), (v0 + 6.4, 3.95), (v0 + 9.2, 4.05), (v1 - 6.4, 3.95), (v1 - 3.4, 3.6), (v1 - 1.4, 2.9), (v1, 2.0)]
    for (a0, h0), (a1, h1) in zip(prof, prof[1:]):
        m.flat([up((u0, a1), h1), up((u0, a0), h0), up((u1 - 4.0, a0), h0), up((u1 - 4.0, a1), h1)], [(0, 1, 2, 3)], **rust)
        m.flat([up((u1 - 4.0, a1), h1), up((u1 - 4.0, a0), h0), up((u1, a0), h0), up((u1, a1), h1)], [(0, 1, 2, 3)], color=(222, 220, 212), mat=MATTE)
    end = Polygon([(p - v0, h) for p, h in prof] + [(v1 - v0, -4.6), (0, -4.6)])
    sheet(m, end, *on_wall((u1, v0), (u1, v1), 0, 0), (0, 1, 0), 0.0, **brick)
    sheet(m, Polygon([(v1 - v0 - s, h) for s, h in np.asarray(end.exterior.coords)[:-1]]), *on_wall((u0, v1), (u0, v0), 0, 0), (0, 1, 0), 0.0, **brick)
    tall = m.glazing(4.5, 3.6, 2.2, 1.7, lift=0.3, recess=0.2, mull=(0.73, 0.85), frame=(92, 84, 78), use=WAREHOUSE, **VACANT)
    for a, c in (((u0, v0), (u1, v0)), ((u1, v1), (u0, v1))):
        wall(m, a, c, FOOT - 3, -2.0, **brick)
        wall(m, a, c, -2.0, 2.0, part=tall, cols=7, rows=1, **brick)
    front = rect(7.7, v0, u0, v1)
    shell(m, front, FOOT - 3, 1.1, 1.6, brick["color"], skip=(1, 3), cover=(120, 98, 84))
    a, c = side(front, 3)
    shopfront(m, f, a, c, -3.0, 0.4, 5, frame=(92, 84, 78), base=(120, 96, 84), sign=(150, 130, 116), post=(104, 92, 84), use=SHOP, **EMPTY)
    wall(m, a, c, FOOT - 3, -3.0, **brick)
    wall(m, a, c, 0.4, 1.6, **brick)
    for u in (18.0, 30.5):
        m.flat([up((u, v0 + 9.6), 4.12), up((u + 10.0, v0 + 9.6), 4.12), up((u + 10.0, v0 + 12.0), 4.05), up((u, v0 + 12.0), 4.05)], [(0, 1, 2, 3)], color=(150, 160, 170), mat=METAL)


def substation(m, f):
    """The power company's Front Street Substation: tan brick, bands of pale stone, slots of windows many metres tall."""
    G = 1.9
    tan, stone = dict(color=(172, 140, 104), mat=BRICK), dict(color=(208, 200, 184), mat=STONE)
    main, corner = rect(-116.8, -63.8, -81.4, -51.3), rect(-116.8, -51.3, -107.0, -47.2)
    slot = m.glazing(2.1, 5.2, 1.05, 4.3, lift=0.05, recess=0.3, mull=(0.52, 0.72), bar=0.045, frame=(96, 98, 92), use=WAREHOUSE, blinds=0.0, level=0.005)
    shell(m, main, FOOT, 8.1, 9.15, tan["color"], skip=(0, 1, 2, 3), cover=(186, 184, 178), coping=stone["color"], thick=0.5)
    shell(m, corner, FOOT, 8.15, 9.45, tan["color"], skip=(0,), cover=(186, 184, 178), coping=stone["color"], thick=0.5)
    wall(m, (-116.8, -51.3), (-107.0, -51.3), 9.0, 9.45, **tan)
    lines = [((-116.8, -63.8), (-81.4, -63.8), [3.6, 9.4, 15.2, 21.0, 26.8, 32.0], 2), ((-81.4, -63.8), (-81.4, -51.3), [3.4, 9.1], 2), ((-81.4, -51.3), (-107.0, -51.3), [4.0, 10.0, 16.0, 22.0], 2), ((-116.8, -51.3), (-116.8, -63.8), [3.2, 9.3], 2)]
    for a, c, groups, k in lines:
        wall(m, a, c, FOOT, G + 0.9, **tan)
        cells(m, a, c, G + 0.9, G + 6.1, [(s + d * 1.05, 2.1, slot) for s in groups for d in ((-1, 1) if k == 2 else (0,))], **tan)
        wall(m, a, c, G + 6.1, 9.15, **tan)
        rails(m, a, c, [G + 6.25, 8.75], 0.26, 0.1, **stone)
        rails(f, a, c, [G + 0.55], 0.24, 0.12, **stone)
        ribs(f, a, c, [s + d for s in groups for d in (-2.35, 2.35)], G + 0.8, G + 6.25, 0.4, 0.1, **tan)
    for i in (1, 2, 3):
        rails(f, *side(corner, i), [G + 1.6, G + 3.2, G + 4.8], 0.16, 0.06, **stone)
        rails(m, *side(corner, i), [8.75], 0.3, 0.1, **stone)
    a, c = side(corner, 3)
    ribs(m, a, c, [axes(a, c)[2] / 2], G - 0.1, G + 2.7, 1.7, 0.03, color=(70, 78, 74), mat=PAINT)
    equipment_on(m, [(-100, -56, 1.8, 1.8, 1.2), (-92, -56, 1.8, 1.8, 1.2), (-88, -58.6, 1.4, 1.4, 0.9)], 8.1)


def build(m, f):
    for part in (corner_shop, printers, shippers, bottlers, westys, studio, infill, arches, coffee_house, pub, synagogue, ballroom, jackson, sheds, substation):
        part(m, f)
    return dict(
        places={
            "pinch-343": (rect(-66.6, -24.3, -20.8, -8.3), 11.9), "pinch-349": (rect(-41.2, -8.3, -20.8, 2.75), 11.0),
            "pinch-355": ([(-46.7, 2.75), (-22.4, 2.75), (-22.4, 13.75), (-42.9, 13.75), (-42.9, 9.2), (-46.7, 9.2)], 6.1), "pinch-357": (rect(-45.2, 13.75, -21.0, 22.2), 11.7),
            "westys": (rect(4.0, -24.2, 28.6, -16.75), 6.2), "pinch-348": (rect(4.0, -16.75, 22.0, -8.75), 12.0),
            "pinch": (rect(4.0, 13.25, 30.6, 21.9), 17.0), "pinch-356": (rect(4.0, 5.8, 43.3, 13.25), 10.6),
            "pinch-362": (rect(4.0, 26.25, 36.4, 37.7), 6.0), "pinch-112": (rect(38.5, -22.8, 49.7, -2.5), 10.4),
            "pinch-330": (rect(4.0, -85.7, 49.7, -67.9), 11.9), "substation": ([(-116.8, -63.8), (-81.4, -63.8), (-81.4, -51.3), (-107.0, -51.3), (-107.0, -47.2), (-116.8, -47.2)], 9.5),
        },
        extra=[rect(4.2, -8.7, 42.4, 5.8), rect(39.3, 13.0, 48.8, 21.6), rect(9.6, 37.7, 25.5, 43.8), rect(28.0, -67.7, 34.6, -42.2), rect(35.3, -64.2, 49.5, -43.8), rect(-64.8, 92.3, -44.0, 115.9), rect(7.7, 119.4, 44.6, 137.8),
               # Lots that were bare by June 2025.
               rect(-68.0, 116.0, -20.0, 138.0), rect(-43.5, 92.0, -20.0, 115.0), rect(-48.0, 50.0, -20.5, 56.6)],
    )
