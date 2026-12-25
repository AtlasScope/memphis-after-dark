"""Indigo Riverview, 1968: a slab of flats between two blind concrete cores, on a parking podium that fills the block.

Storeys, balconies and the two navy storeys on top are measured in the drone photograph of 2026 and in a street view whose
projection was solved from lidar points. The east side is the west side turned round, as the aerial image shows.
"""
import numpy as np
import shapely

from mesh_format import BRICK, CONCRETE, CORRUGATED, FLATS, LAMP, MATTE, METAL, OFFICE, PAINT, PARKING

from .parts import Site, deck, parapet, ribbon

TAUPE, STRIPE, NAVY, GREY, CORE = (180, 178, 173), (146, 153, 161), (46, 70, 114), (152, 159, 164), (204, 192, 174)
SPANDREL, PIER, RIBS, INFILL = (172, 168, 160), (160, 157, 150), (140, 135, 124), (92, 87, 82)
EDGE = (166, 168, 166)                    # the balconies seen from the front
S, SLAB0 = 2.70, 69.7
SLAB = lambda k: SLAB0 - k * S     # top of the k-th balcony floor from above, 19 of them
W0, W1, E0, E1 = -11.6, -13.7, 6.65, 8.85   # wall and balcony front, river side and Main Street side, from facade returns
VS, VN = -22.3, 26.1                      # end walls beside the cores
LOWER, FOOT = 15.9, 10.9                  # north of this line the parking roof lies five metres lower
TS, TN = -23.3, 27.0                      # the two storeys on top stand out all round
TOP, SOFFIT, ROOF = 78.45, 71.6, 16.0
DECK = 77.9
HEAD = SLAB0 + S - 0.42                    # the walls run up behind the wider storeys, a whole number of storeys from here
# Balconies on the river side, v from north to south; the other side is the same turned by half a circle.
DECKS = ((11.5, 14.5), (6.35, 8.9), (1.6, 3.9))  # openings of the garage, the last behind bars
STACKS = [(20.4, 10.7), (6.75, -2.95), (-6.9, -16.6)]
FIT = VN + VS


def windows(b):
    kw = dict(frame=(214, 212, 202), glass=(46, 52, 58), blinds=0.55, use=FLATS, bar=0.045)
    dark = dict(frame=(70, 72, 76), glass=(40, 45, 50), blinds=0.45, use=FLATS, bar=0.05)
    return {
        "strip": b.glazing(bay=1.0, storey=S, w=0.86, h=1.95, lift=0.2, recess=0.1, mull=(0, 0.62), seed=0.31, level=0.006, **kw),
        "slide": ribbon(b, 1.22, S, 2.2, lift=-0.1, recess=0.05, seed=0.33, level=0.006, **dark),
        "top": ribbon(b, 0.93, 1.75, 1.72, recess=0.06, seed=0.35, **kw),
        "deck": b.glazing(bay=5.65, storey=2.7, w=5.6, h=2.66, recess=0.35, frame=(120, 114, 102), glass=(8, 8, 8), bar=0.02, deck=True, level=0.012, use=PARKING, seed=0.37),
        "grille": b.glazing(bay=5.65, storey=1.5, w=5.6, h=1.46, recess=0.5, frame=(92, 58, 42), glass=(8, 8, 8), bar=0.03, deck=True, level=0.008, use=PARKING, seed=0.39),
        "office": ribbon(b, 1.4, 2.8, 2.7, recess=0.25, frame=(150, 150, 146), glass=(20, 24, 30), blinds=0.08, bar=0.05, seed=0.43, use=OFFICE),
        "shop": b.glazing(bay=1.5, storey=3.0, w=1.44, h=2.9, recess=0.08, mull=(0, 2.2), frame=(60, 60, 62), glass=(34, 38, 42), bar=0.04, shop=True, seed=0.41),
    }


def front(b, fine, s, g, west):
    """One long side with three stacks of balconies, narrow windows beside them and a grey line at every floor."""
    wall, out, stacks = (W0, W1, STACKS) if west else (E0, E1, [(FIT - q, FIT - p) for p, q in STACKS][::-1])
    w = s.face((wall, VN), (wall, VS)) if west else s.face((wall, VS), (wall, VN))
    at = (lambda v: VN - v) if west else (lambda v: v - VS)
    spans = [tuple(sorted((at(p), at(q)))) for p, q in stacks]
    spans.sort()
    deep = abs(out - wall)
    stone, line = dict(color=TAUPE, mat=CONCRETE), dict(color=STRIPE, mat=PAINT)
    rows = 20
    z0, z1 = HEAD - rows * S, HEAD
    edges = [0.0, *[q for c in spans for q in c], w.length]
    for i in range(0, len(edges), 2):  # wall between the balconies, a window strip on the side of each stack
        a, c = edges[i], edges[i + 1]
        if i > 0:
            w.wall(b, a, a + 1.0, z0, z1, part=g["strip"], cols=1, rows=rows, **stone)
        if i < len(edges) - 2:
            w.wall(b, c - 1.0, c, z0, z1, part=g["strip"], cols=1, rows=rows, **stone)
        x0, x1 = a + (1.0 if i > 0 else 0), c - (1.0 if i < len(edges) - 2 else 0)
        w.wall(b, x0, x1, z0, z1, **stone)
        w.wall(b, a, c, ROOF - 0.1, z0, **stone)
        w.boxes(b, [(a, c, SLAB(k) - 0.36, SLAB(k), 0, 0.04) for k in range(19)], skip="LR", **line)
        if x1 - x0 > 3:
            w.boxes(fine, [((x0 + x1) / 2 - 0.015, (x0 + x1) / 2 + 0.015, SLAB(k), SLAB(k) + S - 0.36, 0, 0.012) for k in range(-1, 18)], skip="TB", color=(150, 140, 122))
    low = sorted((at(VN), at(LOWER)))
    w.wall(b, *low, FOOT, ROOF, **stone)   # the north end stands on the lower roof
    back = -0.16
    for a, c in spans:
        m = (a + c) / 2
        w.wall(b, a, c, SLAB(18), SLAB(18) + 19 * S, d=back, part=g["slide"], cols=4, rows=19, color=(150, 140, 124), mat=PAINT, ao=0.62)
        w.wall(b, a, c, ROOF - 0.1, SLAB(18), **stone)
        w.boxes(b, [(x, x + 0.04, SLAB(18), SOFFIT, back, -0.01) for x in (a - 0.04, c)], skip="FTB", color=TAUPE, mat=PAINT, ao=0.7)  # cheeks
        z = [SLAB(k) for k in range(19)]
        w.boxes(b, [(a, c, q - 0.36, q, back, deep) for q in z], skip="B", color=EDGE, mat=PAINT)
        w.boxes(b, [(a, c, q - 0.37, q - 0.36, back, deep) for q in z], skip="FTLR", color=(112, 104, 94), mat=PAINT, ao=0.55)
        for x in (a, c - 0.14):  # solid end parapets
            w.boxes(b, [(x, x + 0.14, q - 0.37, q + 1.06, 0.0, deep + 0.03) for q in z], skip="", color=(190, 176, 156), mat=PAINT)
        w.boxes(b, [(m - 0.09, m + 0.09, q, q + S - 0.36, back, deep - 0.12) for q in z], skip="TB", color=(150, 138, 122), mat=PAINT, ao=0.8)
        dark = dict(color=(46, 54, 76), mat=PAINT)
        w.boxes(b, [(a + 0.14, c - 0.14, q + 1.0, q + 1.06, deep - 0.08, deep - 0.02) for q in z], skip="LR", **dark)
        w.boxes(fine, [(a + 0.14, c - 0.14, q + 0.1, q + 0.15, deep - 0.07, deep - 0.03) for q in z], skip="LR", **dark)
        lamps(b, w, m, z, back, deep, seed=len(spans) * 10 + spans.index((a, c)) + 5 * west, share=0.4 if not west else 0.25 if a == spans[0][0] else 0.85)
        x = np.arange(a + 0.3, c - 0.2, 0.18)
        w.boxes(fine, [(p - 0.012, p + 0.012, q + 0.12, q + 1.02, deep - 0.065, deep - 0.035) for q in z for p in x], skip="TB", **dark)


def lamps(b, w, m, z, back, deep, seed, share):
    """A small lamp beside the partition of a pair of balconies, and what it lights. In the dusk photograph of March 2022 the
    middle and the southern stack on the river side are lit on nearly every floor, the top storeys not; the rest is assumed."""
    rng = np.random.default_rng(seed)
    warm = dict(color=(255, 234, 204))
    along = lambda p: np.abs((p[:, 0] - w.a[0]) * w.t[0] - (p[:, 2] + w.a[1]) * w.t[1] - m)
    out = lambda p: (p[:, 0] - w.a[0]) * w.o[0] - (p[:, 2] + w.a[1]) * w.o[1] - back
    for side, faces in ((-1, "FRTB"), (1, "FLTB")):
        q = np.array([v for v in z if rng.random() < share and v < SLAB(1)])
        if not len(q):
            continue
        x, up = m + side * 0.31, q + S - 0.38
        one = np.ones_like(q)
        w.boxes(b, np.stack([one * (x - 0.08), one * (x + 0.08), q + 1.85, q + 2.1, one * back, one * (back + 0.12)], 1), mat=LAMP, light=1.2, **warm)
        for v in q:
            w.site.lamp(w.pts(x, v + 1.98, back + 0.14), "halogen", 48)
        near = sorted((m + side * 0.09, m + side * 0.1))
        w.boxes(b, np.stack([one * near[0], one * near[1], q + 0.05, up - 0.02, one * back, one * (deep - 0.14)], 1), skip=faces, mat=PAINT, light=lambda p: 0.011 / (1 + 2.5 * out(p) ** 2), **warm)
        far = sorted((m + side * 0.12, m + side * 2.8))
        w.boxes(b, np.stack([one * far[0], one * far[1], up, up + 0.005, one * back, one * (deep - 0.1)], 1), skip="FTLR", mat=PAINT, light=lambda p: 0.005 / (1 + 1.4 * along(p) ** 2), **warm)


def ends(b, fine, s, g):
    """Return walls beside the cores, each with one column of windows, and the cores themselves."""
    stone, line = dict(color=TAUPE, mat=CONCRETE), dict(color=STRIPE, mat=PAINT)
    z0 = HEAD - 20 * S
    for v, (c0, c1) in ((VS, (-25.0, -19.2)), (VN, (22.4, 28.9))):
        foot = ROOF - 0.1 if v == VS else FOOT
        for x0, x1 in ((W0, -8.4), (2.7, E0)):
            w = s.face((x0, v), (x1, v)) if v == VS else s.face((x1, v), (x0, v))
            core = (x0 == 2.7) if v == VS else (x1 == -8.4)   # the core is on the left
            L = w.length
            w.wall(b, *((0.0, 1.0) if core else (L - 1.0, L)), z0, HEAD, part=g["strip"], cols=1, rows=20, **stone)
            w.wall(b, *((1.0, L) if core else (0.0, L - 1.0)), z0, HEAD, **stone)
            w.wall(b, 0, w.length, foot, z0, **stone)
            w.boxes(b, [(0, w.length, SLAB(k) - 0.36, SLAB(k), 0, 0.04) for k in range(19)], skip="LR", **line)
        s.box(b, -8.4, c0, 2.7, c1, foot, 78.4, color=CORE, mat=PAINT)
        for w in s.faces(-8.4, c0, 2.7, c1).values():
            w.boxes(b, [(0, w.length, SLAB(k) - 0.2, SLAB(k) - 0.15, 0, 0.012) for k in range(-5, 19)], skip="LRTB", color=(150, 136, 112))
        head(b, s, c0, c1, v == VS)


def head(b, s, v0, v1, south):
    """What a core shows above the roof: two side walls, a wall between them that leans back from the roof, a lid that falls outwards.

    Every slope is there in the returns of 2011 and of 2017.
    """
    skin, trim = dict(color=CORE, mat=PAINT), dict(color=(120, 100, 82), mat=PAINT)
    u0, u1, thick, z0, rim, high, low = -8.4, 2.7, 0.35, 78.4, 84.87, 84.7, 83.65
    for a in (u0, u1 - thick):
        s.box(b, a, v0, a + thick, v1, z0, rim, skip=("+y", "-y"), **skin)
        s.box(b, a - 0.03, v0 - 0.03, a + thick + 0.03, v1 + 0.03, rim - 0.12, rim + 0.05, **trim)
    a, c = u0 + thick, u1 - thick
    quad = lambda p, q, r, t, **kw: b.flat([s.at(*p), s.at(*q), s.at(*r), s.at(*t)], [(0, 1, 2, 3)], **kw)
    lid, edge = dict(color=(186, 176, 162), mat=PAINT), 0.25
    if south:
        foot, top = v1 - 0.45, v1 - 1.4
        quad((c, foot, z0), (a, foot, z0), (a, top, high), (c, top, high), **skin)
        quad((a, v0 + edge, low), (c, v0 + edge, low), (c, top, high), (a, top, high), **lid)
        s.box(b, a, v0, c, v0 + edge, z0, low + 0.05, skip=("-x", "+x", "-y"), **skin)
    else:
        foot, top = v0 + 0.45, v0 + 1.4
        quad((a, foot, z0), (c, foot, z0), (c, top, high), (a, top, high), **skin)
        quad((a, top, high), (c, top, high), (c, v1 - edge, low), (a, v1 - edge, low), **lid)
        s.box(b, a, v1 - edge, c, v1, z0, low + 0.05, skip=("-x", "+x", "-y"), **skin)


def crown(b, fine, s, g):
    """Two storeys that stand out over everything, grey panels and navy bands."""
    ring = [(W1, TS), (E1, TS), (E1, TN), (W1, TN)]
    b.prism(s.polygon(*ring), s.y(SOFFIT), s.y(SOFFIT + 0.02), top=False, bottom=True, color=(40, 56, 92), mat=PAINT, ao=0.55)
    f = s.faces(W1, TS, E1, TN)
    bands = ((SOFFIT, 72.5, NAVY), (74.45, 75.1, NAVY), (77.2, TOP, GREY))
    # Along the river front from the north: glazed bays (1) between open loggias (0), upper and lower storey.
    cut = [24.05, 20.15, 15.25, 10.55, 6.85, 1.95, -3.0, -6.85, -11.65, -16.75, -20.35]
    kinds = {75.1: (1, 0, 0, 1, 0, 0, 1, 1, 1, 1), 72.5: (1, 0, 0, 1, 1, 0, 1, 0, 0, 1)}
    for side in "WENS":
        w = f[side]
        for z0, z1, c in bands:
            w.boxes(b, [(-0.05, w.length + 0.05, z0, z1, -0.2, 0.05)], skip="LR", color=c, mat=PAINT)
        for z0, z1 in ((72.5, 74.45), (75.1, 77.2)):
            if side in "NS":
                w.wall(b, 0, w.length, z0, z1, color=GREY, mat=PAINT)
                w.boxes(b, [(q - 0.012, q + 0.012, z0, z1, 0, 0.01) for q in np.arange(1.4, w.length, 2.8)], skip="TB", color=(116, 120, 122))
                continue
            at = (lambda v: TN - v) if side == "W" else (lambda v: (FIT - v) - TS)
            x = [at(v) for v in cut]
            x = x if side == "W" else [w.length - (TN - v) for v in cut][::-1]
            kind = kinds[z0] if side == "W" else kinds[z0][::-1]
            w.wall(b, 0, x[0], z0, z1, color=GREY, mat=PAINT)
            w.wall(b, x[-1], w.length, z0, z1, color=GREY, mat=PAINT)
            for a, c, k in zip(x, x[1:], kind):
                w.boxes(b, [(a - 0.1, a + 0.1, z0, z1, -1.6, 0.02)], skip="TB", color=GREY, mat=PAINT)
                if k:
                    w.wall(b, a + 0.1, c - 0.1, z0, z1, d=-0.12, part=g["top"], cols=2, rows=1, color=(196, 196, 190), mat=PAINT)
                    w.boxes(fine, [(a + 0.1, c - 0.1, z0 + q, z0 + q + 0.05, -0.02, 0.03) for q in (0.25, 0.85)], skip="LR", color=(56, 62, 76), mat=PAINT)
                    continue
                w.wall(b, a + 0.1, c - 0.1, z0, z1, d=-1.6, part=g["slide"], cols=2, rows=1, color=(120, 108, 96), mat=PAINT, ao=0.5)
                b.flat([w.pts(a, z0 + 0.01, 0), w.pts(c, z0 + 0.01, 0), w.pts(c, z0 + 0.01, -1.6), w.pts(a, z0 + 0.01, -1.6)], [(0, 1, 2, 3)], color=(110, 108, 104), ao=0.5)
                b.flat([w.pts(a, z1 - 0.01, -1.6), w.pts(c, z1 - 0.01, -1.6), w.pts(c, z1 - 0.01, 0), w.pts(a, z1 - 0.01, 0)], [(0, 1, 2, 3)], color=(96, 82, 70), ao=0.4)
                w.boxes(b, [(a + 0.1, c - 0.1, z0 + 0.95, z0 + 1.0, -0.06, 0.0)], skip="LR", color=(56, 62, 76), mat=PAINT)
                w.boxes(fine, [(q - 0.012, q + 0.012, z0, z0 + 0.96, -0.045, -0.015) for q in np.arange(a + 0.25, c - 0.1, 0.18)], skip="TB", color=(56, 62, 76), mat=PAINT)
    deck(b, s, ring, DECK, color=(226, 224, 216))
    parapet(b, s, ring, DECK, TOP - DECK, thick=0.25, color=GREY, mat=PAINT)
    s.box(b, -7.0, -19.0, 2.0, 21.5, DECK, 78.25, color=(232, 230, 224), mat=MATTE)
    for u, v in ((-7.5, 9.1), (3.0, 9.1), (3.0, -3.0), (-7.5, -5.9)):  # only four small vents show in the aerial image
        fine.lathe([(0.3, 0), (0.3, 0.4), (0.42, 0.45), (0.0, 0.65)], center=s.at(u, v, DECK), sides=8, color=(128, 130, 130), mat=PAINT)
    for v in (22.9, 24.0, 25.1):  # three small condensers beside the northern core
        s.box(b, 3.4, v, 4.2, v + 0.75, DECK, DECK + 0.75, color=(150, 152, 150), mat=PAINT)
        s.box(fine, 3.5, v + 0.08, 4.1, v + 0.67, DECK + 0.75, DECK + 0.77, color=(56, 58, 60), mat=PAINT)
    # An aerial on either core, placed by the returns of 2017 and the photograph of February 2026.
    look = dict(color=(120, 126, 134), mat=PAINT)
    b.tube([s.at(-8.2, 23.05, 84.5), s.at(-8.2, 23.05, 88.6)], [0.08, 0.04], sides=5, **look)
    for z, half in ((86.7, 1.0), (87.3, 0.9), (87.9, 0.8), (88.3, 0.55)):
        fine.beam(s.at(-8.2, 23.05 - half, z), s.at(-8.2, 23.05 + half, z), 0.04, 0.04, **look)
    b.tube([s.at(2.5, -19.3, z) for z in (84.4, 91.4)], [0.09, 0.08], sides=6, **look)
    b.tube([s.at(2.5, -19.3, z) for z in (91.4, 92.6, 93.3)], [0.14, 0.12, 0.03], sides=6, **look)


def podium(b, fine, s, g):
    """Parking decks behind paired concrete piers with ribbed panels; some bays are closed with brick."""
    high = [(-65.2, -30.2), (33.0, -30.2), (33.0, 32.7), (7.0, 32.7), (7.0, 15.9), (-65.2, 15.9)]
    lower = [(-12.3, 15.9), (7.0, 15.9), (7.0, 40.0), (-12.3, 40.0)]
    deck(b, s, high, 15.75, color=(172, 168, 158))
    deck(b, s, lower, 11.0, color=(150, 148, 142))
    # Dark growth and standing water on the roof towards Main Street, there in every aerial image.
    pond = [(14.2, -20.5), (16.5, -22.6), (22.8, -22.0), (23.2, -8.0), (25.0, -5.5), (24.6, 3.0), (22.4, 8.0), (23.6, 17.0), (18.0, 22.6), (14.8, 20.4), (15.2, 8.0), (13.8, -2.0), (14.9, -12.0)]
    b.prism(s.polygon(*pond), s.y(15.78), s.y(15.8), color=(92, 94, 82), mat=MATTE)
    south, west = s.face(high[0], high[1]), s.face(high[-1], high[0])
    east, north = s.face(high[1], high[2]), s.face((-12.3, 15.9), high[-1])
    garage(b, fine, s, g, south, 13, "oobobobobbobb")
    front_street(b, fine, s, g, west)
    garage(b, fine, s, g, north, 7, "bobobob")
    blank(b, fine, s, g, east)
    w = s.face((W0, VN), (W0, VS))  # dark shutters in the storey between the garage roof and the first balconies
    w.boxes(b, [(VN - v0, VN - v1, 17.1, 19.9, 0, 0.05) for v0, v1 in ((15.0, 12.05), (6.2, 3.2), (1.3, -1.4), (-7.8, -10.5), (-12.2, -14.8))], color=(136, 132, 124), mat=PAINT)
    plain = dict(color=INFILL, mat=BRICK)
    for p, q, z in (((33.0, 32.7), (7.0, 32.7), 16.0), ((7.0, 32.7), (7.0, 40.0), 11.2), ((7.0, 40.0), (-12.3, 40.0), 11.2), ((-12.3, 40.0), (-12.3, 15.9), 11.2)):
        w = s.face(p, q)
        w.wall(b, 0, w.length, -1.5, z, **plain)
        w.boxes(b, [(0, w.length, z - 1.1, z + 0.02, -0.3, 0.06)], skip="B", back=True, color=RIBS, mat=CONCRETE)
    s.face((7.0, 15.9), (-12.3, 15.9)).wall(b, 0, 19.3, 11.0, 16.0, **plain)
    s.face((7.0, 32.7), (7.0, 15.9)).wall(b, 0, 16.8, 11.0, 15.76, **plain)
    for u0, u1 in ((-1.4, 1.4), (3.0, 4.9)):  # plant on the lower roof
        s.box(b, u0, 35.0, u1, 37.4, 11.0, 14.65, color=(166, 166, 162), mat=CORRUGATED)
        s.box(b, u0 - 0.06, 34.94, u1 + 0.06, 37.46, 14.55, 14.7, color=(176, 176, 172), mat=PAINT)


def garage(b, fine, s, g, w, n, kinds):
    """Bays of 7.5 m, two open decks over a grilled ground floor."""
    L = w.length
    bay = L / n
    mids = (np.arange(n) + 0.5) * bay
    wide = 0.95
    eaves(b, fine, w)
    for c, kind in zip(mids, kinds):
        a, e = c - bay / 2 + wide, c + bay / 2 - wide
        if kind == "b":
            w.wall(b, a, e, -1.5, 14.5, d=0.05, color=INFILL, mat=BRICK)
            continue
        w.wall(b, a, e, *DECKS[0], d=0.0, part=g["deck"], cols=1, rows=1, color=(120, 114, 102), mat=PAINT)
        w.wall(b, a, e, *DECKS[1], d=0.0, part=g["deck"], cols=1, rows=1, color=(120, 114, 102), mat=PAINT)
        w.wall(b, a, e, *DECKS[2], d=0.0, part=g["grille"], cols=1, rows=1, color=(60, 48, 40), mat=PAINT)
        w.boxes(b, [(a, e, 8.9, 11.5, 0, 0.1), (a, e, 3.9, 6.35, 0, 0.1), (a, e, -1.5, 1.6, 0, 0.1)], skip="LR", color=SPANDREL, mat=PAINT)
        w.boxes(fine, [(q - 0.025, q + 0.025, *DECKS[2], 0.02, 0.07) for q in np.arange(a + 0.1, e, 0.2)], skip="TB", color=(96, 60, 42), mat=METAL)
    for k in range(n + 1):
        m = k * bay
        pier(b, fine, w, max(m - wide, -0.3), min(m + wide, L + 0.3))
        if n == 13 and 1 < k < n:  # concrete stubs left over from a canopy
            w.boxes(b, [(m - 1.1, m + 2.9, 2.9, 4.0, 0.1, 1.25), (m + 2.9, m + 3.2, 2.95, 3.95, 0.1, 1.0)], skip="", color=(170, 164, 148), mat=CONCRETE)


def eaves(b, fine, w):
    """Ribbed concrete band under the roof of the garage."""
    L = w.length
    w.boxes(b, [(-0.3, L + 0.3, 14.5, 16.1, -0.4, 0.3)], skip="", back=True, color=RIBS, mat=CONCRETE)
    w.boxes(b, [(-0.33, L + 0.33, 16.1, 16.2, -0.4, 0.34)], skip="", back=True, color=(226, 224, 216), mat=PAINT)
    w.boxes(fine, [(q - 0.05, q + 0.05, 14.55, 16.08, 0.3, 0.35) for q in np.arange(0.2, L, 0.42)], skip="TB", color=PIER, mat=CONCRETE)


def pier(b, fine, w, lo, hi):
    """Two fins and a ribbed panel between them."""
    w.boxes(b, [(lo, hi, -1.5, 14.5, 0, 0.16)], skip="TB", color=RIBS, mat=CONCRETE)
    w.boxes(b, [(lo, lo + 0.34, -1.5, 14.5, 0.16, 0.32), (hi - 0.34, hi, -1.5, 14.5, 0.16, 0.32)], skip="TB", color=PIER, mat=CONCRETE)
    w.boxes(fine, [(lo + 0.36, hi - 0.36, z, z + 0.06, 0.16, 0.21) for z in np.arange(0.2, 14.4, 0.42)], skip="LR", color=(122, 112, 94), mat=CONCRETE)


def front_street(b, fine, s, g, w):
    """The river side as it was in February 2026: five wide bays, offices behind the first two, shops under them."""
    eaves(b, fine, w)
    x = (-0.3, 0.65, 9.1, 10.5, 18.1, 19.55, 27.1, 28.65, 36.25, 37.6, 45.35, w.length + 0.3)
    for lo, hi in zip(x[::2], x[1::2]):
        pier(b, fine, w, lo, hi)
    face = dict(color=SPANDREL, mat=PAINT)
    for i, (a, e) in enumerate(zip(x[1::2], x[2::2])):
        office = i < 2
        w.boxes(b, [(a, e, 8.9, 11.5, 0, 0.1), (a, e, 3.9 if i > 2 else 4.7, 6.35, 0, 0.1)], skip="LR", **face)
        for z0, z1 in DECKS[:2]:
            w.wall(b, a, e, z0, z1, part=g["office" if office else "deck"], cols=3 if office else 1, rows=1, color=(150, 146, 136), mat=PAINT)
        if office:  # a closed panel beside the panes
            w.boxes(b, [((a, a + 1.9) if i == 0 else (e - 1.7, e)) + (*q, 0, 0.06) for q in DECKS[:2]], skip="LR", color=(158, 154, 146), mat=PAINT)
        if i > 2:
            w.wall(b, a, e, *DECKS[2], part=g["grille"], cols=1, rows=1, color=(60, 48, 40), mat=PAINT)
            w.boxes(fine, [(q - 0.025, q + 0.025, *DECKS[2], 0.02, 0.07) for q in np.arange(a + 0.1, e, 0.2)], skip="TB", color=(96, 60, 42), mat=METAL)
            w.boxes(b, [(a, e, -1.5, 1.6, 0, 0.1)], skip="LRB", **face)
    a, e = 0.65, 27.1
    w.wall(b, a, e, -1.5, 5.4, d=-0.6, color=(136, 134, 128), mat=PAINT)
    w.boxes(b, [(a - 0.3, a, -1.5, 4.7, -0.6, 0.0), (e, e + 0.3, -1.5, 4.7, -0.6, 0.0)], skip="FTB", color=(136, 134, 128), mat=PAINT)
    w.wall(b, a + 2.2, a + 11.5, -0.2, 3.6, d=-0.55, part=g["shop"], cols=6, rows=1, color=(120, 124, 122), mat=PAINT)
    w.boxes(b, [(12.9, 16.4, -0.5, 3.7, -0.6, -0.5)], color=(32, 34, 38), mat=PAINT)
    w.boxes(b, [(-0.1, 18.4, 4.1, 4.7, 0.0, 1.9), (18.4, 28.4, 3.6, 4.0, 0.0, 1.9)], skip="", color=(214, 210, 200), mat=PAINT)
    # The sign for drivers coming up Jefferson Avenue.
    a, e = 37.7, 45.3
    w.boxes(b, [(a, e, 4.05, 6.75, 0.1, 0.22)], skip="", color=(206, 34, 40), mat=PAINT)
    w.text(b, "Park Here.", (a + e) / 2 + 0.6, 5.02, 0.78, d=0.225, font="montserrat", weight=800, spacing=0.0, depth=0.012, color=(246, 246, 244), mat=PAINT)
    w.plate(b, shapely.Polygon([(-0.55, 0), (-0.1, 0.42), (-0.1, 0.16), (0.42, 0.16), (0.42, -0.16), (-0.1, -0.16), (-0.1, -0.42)]), 0.22, 0.237, at=((a + 0.85, 5.42),), color=(246, 246, 244), mat=PAINT)


def blank(b, fine, s, g, w):
    """Main Street side: closed panels over a low arcade with a flat canopy."""
    L, n = w.length, 7
    bay = L / n
    w.wall(b, 0, L, 4.2, 14.6, d=0.05, color=SPANDREL, mat=PAINT)
    eaves(b, fine, w)
    w.boxes(b, [(max(k * bay - 0.45, -0.3), min(k * bay + 0.45, L + 0.3), -1.5, 14.5, 0, 0.32) for k in range(n + 1)], skip="TB", back=True, color=PIER, mat=CONCRETE)
    w.boxes(b, [(0, L, 3.4, 4.2, 0.0, 0.2)], skip="LR", color=RIBS, mat=CONCRETE)
    for k in range(n):
        a, c = k * bay + 0.45, (k + 1) * bay - 0.45
        w.wall(b, a, c, -0.3, 3.4, d=0.0, part=g["shop"], cols=5, rows=1, color=(80, 78, 74), mat=PAINT)
        w.wall(b, a, c, -1.5, -0.3, d=0.0, color=INFILL, mat=BRICK)
    w.boxes(b, [(L - 25.0, L - 0.4, 3.45, 3.75, 0.2, 3.4)], skip="", color=(190, 186, 174), mat=CONCRETE)
    w.boxes(b, [(L - 24.6 + q, L - 24.3 + q, -1.5, 3.45, 2.9, 3.2) for q in (0, 8.0, 16.0, 23.6)], skip="TB", back=True, color=(170, 166, 154), mat=CONCRETE)


def build(b, fine, origin):
    s = Site("indigo_rv", origin)
    s.start(b, fine)
    g = windows(b)
    front(b, fine, s, g, True)
    front(b, fine, s, g, False)
    ends(b, fine, s, g)
    crown(b, fine, s, g)
    podium(b, fine, s, g)
    slab = [(W1, TS), (E1, TS), (E1, TN), (W1, TN)]
    low = [(-65.2, -30.2), (33.0, -30.2), (33.0, 32.7), (7.0, 32.7), (7.0, 40.0), (-12.3, 40.0), (-12.3, 15.9), (-65.2, 15.9)]
    detail = "1968, 25 stories of apartments at 99 Tower Place, repainted since 2015."
    decks = "Three levels of parking under the apartments, joined to 50 North Front by the glazed bridge over Jefferson Avenue."
    places = [s.place("Indigo Riverview", detail, slab, 85.0), s.place("Indigo Riverview garage", decks, low, 16.2, key="indigo_garage")]
    return places, [s.world.ring(*low)]
