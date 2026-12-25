"""The Legacy Building of the National Civil Rights Museum with Founders Park, and the museum's offices.

The front of 422 South Main Street was measured in a straight photograph, that of 418 in a slanted one. The park stepped
down to Mulberry Street in October 2025, after the lidar flight and after the aerial picture: its lawns, steps, ramp and the
dark wing under the terrace follow photographs of the opening day, fitted to the levels of the old hill.
"""
from mesh_format import TURF
from scipy.spatial import Delaunay

from southmain.kit import *  # noqa: F403
from southmain.row import body
from southmain.site import landmark

RED, BUFF, CREAMY = brick(132, 54, 42), brick(170, 138, 100), stone(198, 188, 168)
SLATE = paint(40, 45, 53)
STEEL = dict(color=(158, 162, 164), mat=METAL)
PAVING, SETTS = concrete(158, 148, 132), dict(color=(122, 122, 122), mat=STONE)
GRASS, VINE = dict(color=(86, 92, 52), mat=TURF), dict(color=(48, 60, 36), mat=PLANTING)
MULCH = np.array((58.0, 48, 37))
BUNCH = [np.array(c, float) for c in ((150, 132, 88), (142, 104, 66), (168, 154, 112), (124, 114, 70), (156, 122, 80))]  # bunches in winter: straw, copper, pale, olive, tawny
SASHES = (208, 206, 198)


@landmark("legacy", "lorraine")
def legacy(p):
    """422 South Main: brick front of about 1910 under six terracotta shells, the quiet front of 418 beside it."""
    flank = brick(124, 78, 60)
    body(p, flank, skip=("front", "right"), back=dict(bay=3.2, storey=4.2, w=1.0, h=1.9, recess=0.14, mull=(0, 0.95), bar=0.05, frame=(172, 168, 158), use=CIVIC, blinds=0.5))
    young_and_morrow(p)
    twin_bay(p)
    link(p)
    side(p, flank)
    wing(p)
    park(p)
    p.place([(-0.1, 0), (19.8, 0), (19.8, 24.4), (7.6, 25.6), (6.1, 30.8), (-0.1, 30.8)], 10.9, basis="measured")
    p.place([(-1.4, 31.0), (24.4, 31.0), (24.4, 55.2), (-1.4, 55.2)], 1.0, "legacy_terrace")


def young_and_morrow(p):
    f = p.face((7.2, 0), (19.79, 0))
    L = f.L
    white = dict(color=SASHES, mat=PAINT)
    shop = dict(frame=SASHES, stall=white, transom=0.55, reveal=white, depth=0.35, level=0.027, blinds=0.0)
    ground(f, [(0.72, 4.95, 2.95, [("d", 1.1), ("g", 3.1)], shop), (5.7, 6.89, 2.5, [("d", 1)], dict(frame=SASHES, transom=0.0, depth=0.3, reveal=white)), (7.78, 11.7, 2.95, [("g", 2.35), ("d", 1.0), ("g", 0.5)], shop)], 3.95, RED)
    # Panelled door, its fanlight and the ring of brick over it.
    f.wall(5.74, 6.85, 0.08, 2.46, -0.24, **white)
    f.blocks([(5.86, 6.73, 0.24 + 0.43 * k, 0.56 + 0.43 * k) for k in range(5)], -0.22, -0.24, faces="flrtb", fine=True, **tone(white, 0.93))
    c, y = 6.295, 2.78
    half = lambda r: shapely.Point(c, y).buffer(r, quad_segs=8).intersection(box(c - 2, y, c + 2, y + 2))
    f.sheet(half(0.52), 0.012, color=NIGHT, mat=GLASS)
    f.sheet(half(0.62).difference(half(0.52)), 0.05, 0.0, **white)
    f.sheet(half(1.06).difference(half(0.62)), 0.03, 0.0, **tone(RED, 0.86))
    for a, b in ((4.95, 5.7), (6.89, 7.72)):
        f.blocks([(a, b, 2.47, 2.77)], 0.05, faces="flrtb", **CREAMY)
    f.blocks([(5.66, 6.93, 2.47, 2.77)], 0.05, faces="ftb", **white)
    f.wall(0, L, 3.95, 4.8, **RED)
    # Terracotta: belts, frames, tablet, scrolled ends.
    f.blocks([(0, 5.02, 3.9, 4.1), (7.55, L, 3.9, 4.1), (0.62, 0.78, 4.1, 4.75), (4.86, 5.02, 4.1, 4.75), (7.55, 7.71, 4.1, 4.75), (L - 0.78, L - 0.62, 4.1, 4.75)], 0.09, faces="flrtb", **CREAMY)
    f.blocks([(5.08, 7.5, 3.86, 4.76)], 0.13, faces="flrtb", **CREAMY)
    f.blocks([(5.08, 5.42, 3.42, 4.76), (7.16, 7.5, 3.42, 4.76)], 0.22, faces="flrb", **CREAMY)
    frame_of_brick(f, 5.52, 7.06, 3.95, 4.62, 0.05, 0.15, fine=True, **CREAMY)
    for words, h, cap in (("YOUNG", 4.38, 0.16), ("AND", 4.24, 0.08), ("MORROW", 4.02, 0.16)):
        f.text(words, 6.29, h, cap, 0.135, "josefin-sans", fine=True, weight=700, curve=2, depth=0.02, color=(164, 154, 134), mat=STONE)
    cornice(f, 4.76, 0.28, 0.24, CREAMY, dentils=0.13)
    f.blocks([(6.16, 6.43, 3.42, 3.94)], 0.2, faces="flrtb", **CREAMY)
    scrolls(f, L)
    # Six sash windows in two groups, one slit between them.
    S = (1.28, 2.79, 4.31, 8.25, 9.76, 11.26)
    holes = [(s - 0.52, s + 0.52, 5.05, 7.17) for s in S] + [(6.13, 6.46, 6.46, 7.17)]
    storey(f, 5.04, 7.22, holes, RED, SASHES, cols=1, rows=2, depth=0.18, sill=None, use=CIVIC, blinds=0.5)
    f.blocks([(6.0, 6.59, 6.36, 6.46)], 0.1, faces="flrtb", **CREAMY)
    f.wall(0, L, 7.22, 9.3, **RED)
    f.blocks([(0, L, 7.22, 7.54)], 0.035, faces="ftb", **CREAMY)
    y = 7.54
    for s in S:
        arc = lambda r: shapely.Point(s, y).buffer(r, quad_segs=7).intersection(box(s - 2, y, s + 2, y + 2))
        f.sheet(arc(0.74).difference(arc(0.52)), 0.035, 0.0, **tone(RED, 0.82))
        f.sheet(arc(0.52), 0.02, **tone(CREAMY, 0.8))
        f.sheet(arc(0.52).difference(arc(0.46)), 0.075, 0.02, fine=True, **CREAMY)
        shell(f, s, y)
    # Buff brick: a broad band, short chains under it, wedges over the arches.
    f.sheet(box(0.3, 8.68, L - 0.3, 9.18), 0.012, **BUFF)
    f.sheet(shapely.MultiPolygon([box(s - 0.15, 8.1, s + 0.15, 8.68) for s in (0.45, 2.035, 3.55, 5.07, 7.49, 9.0, 10.51, 12.14)] + [poly([(s - 0.11, 8.31), (s + 0.11, 8.31), (s + 0.17, 8.68), (s - 0.17, 8.68)]) for s in S]), 0.012, **BUFF)
    # Sunk panels under the coping, a stepped pendant in each.
    panels = [(0.64, 1.87), (2.2, 3.39), (3.68, 4.87), (5.22, 7.33), (7.65, 8.86), (9.18, 10.37), (10.68, 11.92)]
    opened(f, [(a, b, 9.36, 10.07) for a, b in panels], 9.3, 10.42, 0.11, **RED)
    f.wall(0, L, 9.3, 10.1, -0.11, **tone(RED, 0.9))
    f.blocks([(m - w, m + w, 10.07 - d, 10.07) for a, b in panels for m in [(a + b) / 2] for w, d in ((0.24, 0.1), (0.12, 0.2))], 0.0, -0.11, faces="flrb", **RED)
    f.blocks([(0, L, 10.42, 10.6)], 0.07, -0.35, faces="flrtb", **paint(54, 54, 56))
    p.face(f.plan(L, 0), f.plan(0, 0)).wall(0, L, 9.2, 10.45, 0.3, **brick(120, 70, 56))
    for a, b in ((0.3, 5.0), (7.56, 12.28)):
        f.awning(a, b, 3.92, 1.15, 1.04, (24, 24, 25), 0.0)
        n = np.arange(a + 0.12, b, 0.25)
        quads(f.d, [[f.at(s, 2.885, 1.17), f.at(s + 0.025, 2.885, 1.17), f.at(s + 0.025, 3.925, 0.03), f.at(s, 3.925, 0.03)] for s in n], color=(168, 158, 128), mat=MATTE)
    for words, s in (("422", 1.32), ("424", 10.65)):
        f.text(words, s, 2.56, 0.2, -0.2, "league-gothic", fine=True, curve=2, depth=0.0, color=(196, 190, 176), mat=PAINT)
    f.text("Museum", 10.65, 1.9, 0.13, -0.24, "libre-franklin", weight=700, fine=True, curve=2, depth=0.0, color=(212, 208, 198), mat=PAINT)
    f.text("Store", 10.65, 1.72, 0.13, -0.24, "libre-franklin", weight=700, fine=True, curve=2, depth=0.0, color=(212, 208, 198), mat=PAINT)
    f.blocks([(a, b, -1.0, 0.36) for a, b in ((0, 0.7), (4.97, 5.68), (6.92, 7.74), (11.74, L))], 0.03, faces="flrt", **CREAMY)


def scrolls(f, L):
    """Consoles at both ends of the belt with a wreath of fruit hanging from them."""
    for s, t in ((0.0, 1), (L - 0.62, -1)):
        f.blocks([(s, s + 0.62, 3.5, 4.78)], 0.13, faces="flrtb", **CREAMY)
        f.blocks([(s + 0.05, s + 0.57, 4.78, 5.06)], 0.3, faces="flrtb", **CREAMY)
        m = s + 0.31
        f.sheet(poly([(m - 0.26, 5.06), (m + 0.26, 5.06), (m + 0.2, 5.24), (m + 0.02, 5.42), (m - 0.18, 5.3)] if t > 0 else [(m - 0.26, 5.06), (m + 0.26, 5.06), (m + 0.18, 5.3), (m - 0.02, 5.42), (m - 0.2, 5.24)]), 0.26, 0.05, **CREAMY)
        f.b.lathe([(0.1, 0), (0.17, 0.05), (0.12, 0.2), (0.02, 0.27)], f.at(m, 3.24, 0.1), 6, **CREAMY)
        f.studs([m], 0.2, 3.72, 4.5, 0.2, faces="flrtb", fine=True, **CREAMY)
        for k in range(5):
            f.d.lathe([(0.0, -0.07), (0.085, 0), (0.0, 0.07)], f.at(m + 0.05 * (-1) ** k, 3.85 + 0.15 * k, 0.21), 5, **CREAMY)
    # Cartouche in the middle: a shield between two volutes.
    m, y = 6.29, 4.95
    f.sheet(poly([(m - 0.9, y), (m + 0.9, y), (m + 0.72, y + 0.2), (m + 0.5, y + 0.28), (m + 0.52, y + 0.72), (m + 0.36, y + 1.08), (m, y + 1.32), (m - 0.36, y + 1.08), (m - 0.52, y + 0.72), (m - 0.5, y + 0.28), (m - 0.72, y + 0.2)]), 0.1, 0.0, **CREAMY)
    oval = shapely.affinity.scale(shapely.Point(m, y + 0.62).buffer(1.0, quad_segs=5), 0.33, 0.42)
    f.sheet(oval, 0.19, 0.1, **CREAMY)
    f.sheet(shapely.affinity.scale(oval, 0.66, 0.66), 0.22, 0.19, fine=True, **tone(CREAMY, 1.06))
    for t in (-1, 1):
        f.d.tube([f.at(m + t * (0.62 + 0.2 * np.cos(a) * (1 - a / 9)), y + 0.24 + 0.2 * np.sin(a) * (1 - a / 9), 0.13) for a in np.linspace(-0.6, 5.2, 10)], 0.05, sides=5, caps=False, **CREAMY)
        f.d.tube([f.at(m + t * x, y + z, 0.15) for x, z in ((0.5, 0.42), (0.62, 0.6), (0.56, 0.86), (0.4, 1.02), (0.28, 1.18), (0.1, 1.28))], 0.055, sides=5, caps=False, **CREAMY)


def shell(f, s, y):
    """Tympanum of cream terracotta: a small shield with foliage curling away on both sides."""
    f.sheet(poly([(s - 0.13, y + 0.36), (s + 0.13, y + 0.36), (s + 0.15, y + 0.2), (s, y + 0.06), (s - 0.15, y + 0.2)]), 0.075, 0.02, **CREAMY)
    for t in (-1, 1):
        f.d.tube([f.at(s + t * x, y + z, 0.045) for x, z in ((0.17, 0.08), (0.27, 0.2), (0.36, 0.22), (0.4, 0.12), (0.32, 0.07), (0.29, 0.14))], 0.032, sides=4, caps=False, **CREAMY)
        f.d.tube([f.at(s + t * x, y + z, 0.045) for x, z in ((0.03, 0.4), (0.13, 0.45), (0.22, 0.38), (0.18, 0.3))], 0.03, sides=4, caps=False, **CREAMY)


def twin_bay(p):
    """418 South Main: two bays between stone piers, three narrow sash windows on the left, a triple one on the right."""
    wall, trim = brick(128, 60, 46), stone(178, 168, 150)
    pale = stone(202, 193, 174)
    f = p.face((-7.5, 0), (6.15, 0))
    L, m = f.L, 7.2
    putty, white = (150, 143, 130), (206, 203, 194)
    ground(f, [(0.5, m - 0.2, 3.78, [("d", 0.75), ("g", 1.5), ("d", 0.85), ("g", 1.4), ("g", 1.4)], dict(frame=putty, stall=dict(color=putty, mat=PAINT), transom=1.05, depth=0.3, use=OFFICE, blinds=0.6)),
               (m + 0.25, L - 0.5, 3.78, [("g", 2.0), ("g", 2.1), ("d", 1.05), ("g", 0.55)], dict(frame=white, stall=dict(color=white, mat=PAINT), transom=0.85, lights=12, depth=0.3, use=OFFICE, blinds=0.2))], 3.85, pale)
    f.wall(0, L, 3.85, 5.45, **pale)
    for a, b in ((0.42, m - 0.2), (m + 0.2, L - 0.42)):
        f.sheet(box(a, 4.42, b, 4.92), 0.012, **wall)
    f.blocks([(3.45, 4.15, 4.44, 4.9)], 0.03, faces="flrtb", fine=True, **pale)
    belt(f, 5.18, 0.27, 0.22, trim)
    sash = [(s - 0.43, s + 0.43, 5.5, 7.28) for s in (1.85, 3.72, 5.58)]
    triple = (9.05, 11.75, 5.5, 7.36)
    storey(f, 5.45, 8.0, sash, wall, SASHES, cols=1, rows=2, depth=0.26, sill=trim, s1=m, use=OFFICE, blinds=0.4)
    storey(f, 5.45, 8.0, [triple], wall, SASHES, cols=3, rows=2, depth=0.26, sill=trim, s0=m, use=OFFICE, blinds=0.4)
    glass(f, triple[0], triple[1], 6.55, 7.36, -0.235, 9, 3, SASHES, NIGHT, bar=0.03, use=OFFICE, blinds=0.4)
    for a, b, c, d in (*sash, triple):
        frame_of_brick(f, a - 0.24, b + 0.24, c, d + 0.26, 0.24, 0.05, fine=False, **tone(wall, 0.86))
        k = (a + b) / 2
        f.sheet(poly([(k - 0.09, d - 0.02), (k + 0.09, d - 0.02), (k + 0.14, d + 0.36), (k - 0.14, d + 0.36)]), 0.12, 0.0, **pale)
    f.wall(0, L, 8.0, 10.02, **wall)
    f.blocks([(0, L, 7.98, 8.3)], 0.05, faces="ftb", **pale)
    f.sheet(shapely.MultiPolygon([box(s - 0.17, 8.46, s + 0.17, 8.66) for s in (1.85, 3.72, 5.58, 9.2, 11.6)]), 0.015, **BLACK)
    cornice(f, 8.86, 0.52, 0.5, trim, dentils=0.24)
    f.blocks([(0, L, 9.9, 10.04)], 0.06, -0.3, faces="flrtb", **trim)
    p.face((6.15, 0.3), (-7.5, 0.3)).wall(0, L, 8.8, 9.95, **wall)
    for s, w in ((0.21, 0.42), (m, 0.4), (L - 0.21, 0.42)):
        f.blocks([(s - w / 2, s + w / 2, -1.5, 8.86)], 0.12, faces="flr", **trim)
        f.blocks([(s - w / 2, s + w / 2, 9.35, 10.3)], 0.2, -0.3, faces="flrtb", **trim)
        f.blocks([(s - 0.15, s + 0.15, 8.1, 8.9)], 0.3, faces="flrb", **trim)


def link(p):
    """Glass joint between the two houses, set back, a white door at the pavement."""
    f = p.face((6.15, 1.9), (7.2, 1.9))
    glass(f, 0.0, f.L, 2.8, 9.2, 0.0, 1, 5, (54, 60, 62), (30, 40, 46), use=CIVIC, blinds=0.0)
    p.face((6.15, 0.0), (6.15, 1.9)).wall(0, 1.9, -1.0, 9.9, **brick(130, 88, 66))
    p.face((7.2, 1.9), (7.2, 0.0)).wall(0, 1.9, -1.0, 10.5, **RED)
    d = p.face((6.15, 0.25), (7.2, 0.25))
    d.wall(0, d.L, -1.0, 2.95, **dict(color=SASHES, mat=PAINT))
    d.pane(0.2, 0.85, 1.0, 2.2, 0.02, (1, 1), frame=SASHES, use=CIVIC, blinds=0.0)
    p.b.flat([up(q, 2.95) for q in rect(6.15, 0.25, 7.2, 1.9)], [(0, 1, 2, 3)], color=(150, 148, 142))


def side(p, wall):
    """The long flank towards the park: tall windows under segment arches, gold letters."""
    f = p.face((19.79, 0), (19.79, 24.2))
    holes = [(s - 0.47, s + 0.47, 4.75, 7.75) for s in (3.7, 5.75, 9.4, 11.7, 14.0, 17.6, 19.9)]
    opened(f, holes, -2.8, 9.25, 0.2, s0=0.0, **wall)
    hung(f, holes, -0.16, (60, 66, 70), 1, 3, use=CIVIC, blinds=0.25)
    for a, b, c, d in holes:
        s = (a + b) / 2
        f.sheet(poly([(a - 0.2, d - 0.12), (a, d - 0.12), (s, d + 0.05), (b, d - 0.12), (b + 0.2, d - 0.12), (b + 0.14, d + 0.26), (s, d + 0.42), (a - 0.14, d + 0.26)]), 0.025, 0.0, **tone(wall, 0.86))
    sills(f, holes, CREAMY)
    f.b.flat([f.at(0, 9.25), f.at(24.2, 9.25), f.at(24.2, 9.65), f.at(13.6, 9.75), f.at(13.6, 10.1), f.at(1.1, 10.25), f.at(1.1, 10.55), f.at(0, 10.55)], [(0, 1, 2, 3), (0, 3, 4, 5), (0, 5, 6, 7)], **wall)
    for a, b, y, z in ((0, 1.1, 10.55, 10.55), (1.1, 13.6, 10.25, 10.1), (13.6, 24.2, 9.75, 9.65)):
        f.b.beam(f.at(a, y + 0.05, -0.14), f.at(b, z + 0.05, -0.14), 0.36, 0.12, **dict(color=(112, 78, 62), mat=MATTE))
    f.text("NATIONAL CIVIL RIGHTS MUSEUM", 0.7, 9.0, 0.4, 0.05, "libre-franklin", weight=700, fine=True, align="left", spacing=0.08, curve=2, depth=0.05, color=(122, 92, 46), mat=METAL)
    # Boards about the museum on a brick plinth, in the line of the front.
    g = p.face((19.85, 0.35), (23.6, 0.35))
    g.blocks([(0, g.L, -1.0, 0.95)], 0.0, -0.5, faces="flrt", **brick(136, 84, 66))
    g.blocks([(0, g.L, 0.95, 1.07)], 0.05, -0.55, faces="flrtb", **CREAMY)
    g.blocks([(0.12, 3.6, 1.12, 2.05)], -0.18, -0.27, faces="flrtb", **paint(60, 58, 58))
    g.sheet(box(0.16, 1.16, 1.22, 2.01), -0.17, **paint(176, 168, 160))
    g.sheet(box(1.26, 1.16, 2.9, 2.01), -0.17, **paint(208, 206, 200))
    g.sheet(box(2.94, 1.16, 3.56, 2.01), -0.17, **paint(84, 96, 92))
    g.sheet(shapely.union_all([box(1.34, 1.8, 1.52, 1.95), box(0.2, 1.9, 1.18, 1.98)]), -0.165, fine=True, **paint(158, 34, 38))
    g.text("NATIONAL CIVIL RIGHTS MUSEUM", 2.2, 1.83, 0.075, -0.165, "libre-franklin", weight=700, fine=True, curve=2, depth=0.0, wide=1.25, color=(50, 48, 48), mat=PAINT)
    quads(g.d, [[g.at(1.34, y, -0.165), g.at(1.34 + w, y, -0.165), g.at(1.34 + w, y + 0.03, -0.165), g.at(1.34, y + 0.03, -0.165)] for y, w in zip(np.arange(1.24, 1.76, 0.075), (0.9, 1.4, 1.35, 1.42, 1.3, 1.38, 1.1))], color=(120, 118, 116), mat=PAINT)


# The park --------------------------------------------------------------------------------------------------------------
TERRACE = 0.95
LAWNS = ((3.0, 13.0, 0.42, 46.0), (17.0, 27.6, -0.85, 43.0), (31.0, 42.0, -1.7, 41.6))  # from, to, level, southern edge
PLAZA = -2.55  # upper edge of the setts, which then follow the slope to the pavement


def ramp_level(v):
    """Height of the long path along the wing, a hand above the old hill."""
    return np.interp(v, (0.0, 6.0, 14.0, 20.0, 27.0, 36.0, 44.0, 50.0, 56.5), (0.42, 0.22, -0.3, -0.78, -1.2, -1.75, -2.2, -2.66, -3.3))


def wing(p):
    """One storey under the terrace, open to the street: dark fascia, columns, glass behind; grasses along its edge."""
    u0, u1, v0, v1 = -1.4, 24.4, 31.0, 55.6
    low, head, back = -4.2, TERRACE - 1.55, 0.75
    room = dict(bay=3.0, storey=3.1, w=2.92, h=3.0, recess=0.04, bar=0.07, frame=(62, 66, 72), use=CIVIC, level=0.015, blinds=0.0, cool=0.2)
    east, south, north = p.face((u1, v1), (u0, v1)), p.face((u1, v0 - 9.0), (u1, v1)), p.face((u0, v1), (u0, v0))
    # The Mulberry side: glass between slab columns. The old hill still rises behind it, so the set-back is shallow.
    L, floor = east.L, -3.42
    east.win(0.4, L - 0.4, floor, head, 1, 8, room, out=-back, **SLATE)
    east.wall(0, L, low, floor, 0.0, **PAVING)
    p.b.flat([up(q, head) for q in rect(u0, v1 - back, u1, v1)], [(3, 2, 1, 0)], ao=0.55, **SLATE)
    p.b.flat([up(q, floor) for q in rect(u0, v1 - back, u1, v1)], [(0, 1, 2, 3)], **PAVING)
    east.blocks([(s - 0.22, s + 0.22, low, head) for s in (0.3, 7.6, 13.2, 19.0, L - 0.3)], 0.02, -back, faces="flr", **SLATE)
    east.blocks([(s - 0.09, s + 0.09, head - 0.02, head - 0.01) for s in np.arange(1.6, L, 2.6)], -0.3, -0.48, faces="b", fine=True, color=(255, 226, 184), mat=LAMP, light=2.6, prog=WITH_LAMPS)
    for f, a, b in ((east, 0.0, L), (south, 0.0, south.L), (north, 0.0, north.L)):
        f.blocks([(a, b, head, TERRACE)], 0.14, faces="flrtb", **SLATE)
        f.blocks([(s - 0.03, s + 0.03, head + 0.16, TERRACE) for s in np.arange(a + 3.4, b - 0.5, 3.4)], 0.155, 0.13, faces="flr", fine=True, **STEEL)
    m = L - 6.6
    for words, h, cap in (("THE LEGACY", TERRACE - 0.75, 0.6), ("NATIONAL CIVIL RIGHTS MUSEUM", TERRACE - 1.08, 0.2)):
        east.text(words, m, h, cap, 0.2, "league-gothic" if cap > 0.3 else "libre-franklin", **({} if cap > 0.3 else {"weight": 700}), fine=cap < 0.3, curve=3, depth=0.07, spacing=0.03, color=(196, 200, 204), mat=METAL, light=0.005, prog=WITH_LAMPS)
    # Towards the park a band of glass above the ramp.
    S = np.linspace(9.0, south.L, 9)
    for a, b in zip(S, S[1:]):
        y = float(ramp_level(v0 - 9.0 + (a + b) / 2))
        if head - y > 1.0:
            south.win(a, b, y + 0.35, head, 1, 1, room | dict(bay=float(b - a), storey=head - y - 0.35, w=float(b - a) - 0.12, h=head - y - 0.45), **SLATE)
            south.wall(a, b, y - 1.5, y + 0.35, **SLATE)
        else:
            south.wall(a, b, y - 1.5, head, **SLATE)
    south.wall(0.0, 9.0, -2.6, head, **SLATE)
    north.wall(0, north.L, low, head, **concrete(150, 146, 138))
    # Terrace: pale paving with a line of steel that points at the balcony of the motel, a round place, a curved bench.
    p.b.flat([up(q, TERRACE) for q in ((u0, v0), (u1, v0), (u1, v1), (u0, v1))], [(0, 1, 2, 3)], **PAVING)
    p.b.flat([up(q, TERRACE) for q in ((19.9, v0 - 9.0), (u1, v0 - 9.0), (u1, v0), (19.9, v0))], [(0, 1, 2, 3)], **PAVING)
    p.face((19.9, v0 - 9.0), (u1, v0 - 9.0)).wall(0, u1 - 19.9, -1.6, TERRACE, **concrete(150, 146, 138))
    ring = shapely.Point(11.0, 44.0)
    beds = shapely.union_all([box(u0 + 1.2, v0 + 1.0, u1 - 4.4, v1 - 5.4), box(u1 - 1.5, v0 - 8.8, u1 - 0.25, v1 - 0.3), box(u0 + 0.3, v1 - 1.5, u1 - 0.3, v1 - 0.25)])
    walk = shapely.union_all([ring.buffer(3.9, quad_segs=6), shapely.LineString([(16.4, 50.6), (17.3, 47.0), (17.2, 42.6), (15.4, 38.2), (12.2, 34.6), (9.6, 31.0)]).buffer(1.0), shapely.LineString([(-1.4, 33.0), (6.4, 45.6)]).buffer(0.9)])
    beds = beds.difference(walk)
    for g in getattr(beds, "geoms", [beds]):
        g = shapely.Polygon(shapely.simplify(g, 0.05).exterior)
        if g.area < 1.0:
            continue
        meadow(p, g, TERRACE + 0.06, 0.78)
    seat = shapely.LineString([(17.9, 48.4), (18.5, 45.4), (18.2, 41.6), (16.6, 37.9), (13.8, 35.0)]).buffer(0.24, cap_style="flat")
    p.b.flat([up(q, TERRACE + 0.45) for q in np.asarray(seat.exterior.coords)[:-1]], triangles(seat), **PAVING)
    walls(p.b, np.asarray(seat.exterior.coords)[:-1], TERRACE, TERRACE + 0.45, **PAVING)
    a = np.array([4.0, 33.0])
    aim = np.array(p.local(219.0, -1153.0)) - a
    aim = aim / np.linalg.norm(aim)
    e = np.array([aim[1], -aim[0]]) * 0.03
    b = a + aim * ((v1 - 1.7 - a[1]) / aim[1])
    if abs(b[0]) < 24:
        p.d.flat([up(q, TERRACE + 0.012) for q in (a + e, b + e, b - e, a - e)], [(0, 1, 2, 3)] if turn(b - a, -e) > 0 else [(3, 2, 1, 0)], **STEEL)
    edge = [(u1 - 0.12, v0 - 9.0, TERRACE), (u1 - 0.12, v1 - 0.12, TERRACE), (u0 + 0.12, v1 - 0.12, TERRACE), (u0 + 0.12, v0, TERRACE)]
    railing(p.d, edge, 1.07, 1.8, "bars", STEEL["color"], METAL, 0.12, 0.009)
    for u, v in ((2.2, 47.6), (19.8, 52.6), (19.4, 34.0), (6.2, 36.4)):
        lamp(p, u, v, TERRACE)


def turn(a, b):
    """Positive where b points to the left of a."""
    return a[0] * b[1] - a[1] * b[0]


def triangles(shape):
    """Index triples of a simple ring, for flat()."""
    ring = np.asarray(shape.exterior.coords)[:-1]
    at = {(round(x, 6), round(y, 6)): i for i, (x, y) in enumerate(ring)}
    out = []
    for t in shapely.get_parts(shapely.constrained_delaunay_triangles(shape)) if hasattr(shapely, "constrained_delaunay_triangles") else shapely.ops.triangulate(shape):
        if not shape.contains(t.representative_point()):
            continue
        k = [at[(round(x, 6), round(y, 6))] for x, y in np.asarray(t.exterior.coords)[:3]]
        q = ring[k]
        out.append(tuple(k) if turn(q[1] - q[0], q[2] - q[0]) > 0 else tuple(k[::-1]))
    return out


def tuft(seed, sheaf=21, arch=22):
    """One bunch of grass, a metre tall: a dense upright sheaf, and thin blades that arch out of it. Returns vertices, normals, colours, triangles.

    The sheaf shows its outer side; of the arching blades half show one side and half the other, so that from anywhere
    the bunch is full without drawing both.
    """
    rng = np.random.default_rng(seed)
    hue, n = BUNCH[seed % len(BUNCH)], sheaf + arch
    mix = lambda a, b: np.concatenate([rng.uniform(*a, sheaf), rng.uniform(*b, arch)])[:, None]
    a = np.concatenate([(np.arange(sheaf) + rng.uniform(-0.3, 0.3, sheaf)) * 2 * np.pi / sheaf, rng.uniform(0, 2 * np.pi, arch)])
    long, reach = mix((0.55, 1.02), (0.8, 1.15)), mix((0.08, 0.42), (0.26, 0.72))
    wide = mix((0.022, 0.034), (0.009, 0.013))
    d = np.stack([np.cos(a), 0 * a, np.sin(a)], 1)
    flip = np.where((np.arange(n) >= sheaf) & (np.arange(n) % 2 == 1), 1, -1)[:, None]
    t, up_ = np.stack([-d[:, 2], 0 * a, d[:, 0]], 1) * flip * wide, np.array([0.0, 1, 0])
    foot = d * mix((0.07, 0.17), (0.03, 0.15))
    mid = foot + d * reach * 0.36 + up_ * long * 0.58
    tip = foot + d * reach + up_ * long * (1.0 - 0.42 * reach)
    v = np.stack([foot - t, foot + t, mid + t * 0.85, mid - t * 0.85, tip], 1)
    m = d * 0.6 + up_ * 0.75
    shade = rng.uniform(0.7, 1.18, n)[:, None]
    c = np.stack([hue * 0.42 * shade] * 2 + [hue * 0.9 * shade] * 2 + [hue * 1.2 * shade], 1)
    k = np.arange(n)[:, None] * 5
    tri = np.concatenate([k + (0, 1, 2), k + (0, 2, 3), k + (3, 2, 4)])
    return v.reshape(-1, 3), np.repeat(m / np.linalg.norm(m, axis=1)[:, None], 5, 0), c.reshape(-1, 3).clip(0, 255), tri


def meadow(p, g, y, tall):
    """A bed of ornamental grasses in winter: bunches in a few tones, each on its own small mound.

    y: height of the soil, a number or a function of the (n, 2) positions.
    """
    level = y if callable(y) else lambda q: np.full(len(q), y)
    rng = np.random.default_rng(int(abs(g.centroid.x * 7 + g.centroid.y * 13)))
    x0, y0, x1, y1 = g.bounds
    X, Y = np.meshgrid(np.arange(x0 + 0.3, x1, 0.74), np.arange(y0 + 0.3, y1, 0.74))
    grid = np.stack([X.ravel(), Y.ravel()], 1)
    inside = lambda q, d: q[shapely.contains_xy(g.buffer(-d), q[:, 0], q[:, 1])]
    c, low = inside(grid + rng.uniform(-0.17, 0.17, grid.shape), 0.2), inside(grid + 0.37, 0.15)
    rim = np.asarray(shapely.segmentize(g.exterior, 0.7).coords)[:-1]
    q = np.concatenate([rim, low, c])
    h = np.concatenate([np.full(len(rim), 0.02), np.full(len(low), 0.05), rng.uniform(0.12, 0.22, len(c)) * tall])
    tri = Delaunay(q).simplices
    tri = tri[shapely.contains_xy(g.buffer(0.01), *q[tri].mean(1).T)]
    a, b = q[tri[:, 1]] - q[tri[:, 0]], q[tri[:, 2]] - q[tri[:, 0]]
    back = a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0] < 0
    tri[back] = tri[back][:, ::-1]
    pos = np.stack([q[:, 0], level(q) + h, -q[:, 1]], 1)
    side = np.cross(pos[tri[:, 1]] - pos[tri[:, 0]], pos[tri[:, 2]] - pos[tri[:, 0]])
    n = np.zeros_like(pos)
    for k in range(3):
        np.add.at(n, tri[:, k], side)
    n /= np.maximum(np.linalg.norm(n, axis=1), 1e-9)[:, None]
    t = (h > 0.1)[:, None]
    p.b.add(pos, n, tri, color=np.where(t, BUNCH[0] * 0.62, MULCH), mat=PLANTING, ao=np.where(t[:, 0], 0.9, 0.45))
    kinds = [tuft(k) for k in range(5)]
    at = np.stack([c[:, 0], level(c), -c[:, 1]], 1)
    for i, (v, m, col, f) in enumerate(kinds):
        for o in at[i::len(kinds)]:
            p.d.add(v * tall * (1.0, 1.12, 0.94, 0.88, 1.04)[i] + o, m, f, color=col, mat=PLANTING)


def lamp(p, u, v, y, tall=3.7):
    """Acorn lamp on a fluted black post."""
    black = paint(26, 27, 28)
    p.lamp("ledWarm", 160, (u, y + tall - 0.2, -v))
    p.d.lathe([(0.2, 0), (0.2, 0.12), (0.12, 0.5), (0.06, 0.62), (0.05, tall - 0.55), (0.1, tall - 0.5)], (u, y, -v), 8, **black)
    p.d.lathe([(0.1, tall - 0.5), (0.2, tall - 0.28), (0.17, tall - 0.02), (0.1, tall + 0.08)], (u, y, -v), 8, color=(255, 214, 160), mat=LAMP, light=3.4, prog=WITH_LAMPS)
    p.d.lathe([(0.14, tall + 0.06), (0.08, tall + 0.16), (0.02, tall + 0.3), (0, tall + 0.34)], (u, y, -v), 8, **black)


def park(p):
    """Three lawns that step down from Main to Mulberry Street between seats of concrete, the ramp beside them."""
    a0 = 28.3
    # The ramp with its kerb and hand rails.
    v = np.array([0.9, 6.0, 14.0, 20.0, 27.0, 36.0, 44.0, 50.0, 56.3])
    y = ramp_level(v)
    quads(p.b, [[up((24.4, v[k]), y[k]), up((a0, v[k]), y[k]), up((a0, v[k + 1]), y[k + 1]), up((24.4, v[k + 1]), y[k + 1])] for k in range(8)], **PAVING)
    quads(p.b, [[up((a0, v[k + 1]), y[k + 1]), up((a0, v[k]), y[k]), up((a0, v[k]), y[k] - 1.6), up((a0, v[k + 1]), y[k + 1] - 1.6)] for k in range(8)][::-1], **PAVING)
    bed = [(20.3, 1.4), (24.2, 1.4), (24.2, 21.9), (20.3, 21.9)]
    meadow(p, poly(bed), lambda q: 0.6 + 0.25 * np.clip((q[:, 1] - 12) / 10, 0, 1) - 0.4 * np.clip((q[:, 0] - 22) / 2.2, 0, 1) * np.clip((q[:, 1] - 12) / 10, 0, 1), 0.85)
    g = p.face((24.25, 1.4), (24.25, 21.9))
    g.b.flat([g.at(0, -0.8), g.at(20.5, -2.6), g.at(20.5, 0.42), g.at(0, 0.68)], [(0, 1, 2, 3)], **SLATE)
    p.face((20.3, 1.4), (24.25, 1.4)).wall(0, 3.95, -1.0, 0.66, **SLATE)
    k0 = np.arange(1.0, 55.0, 6.0)
    for u in (24.62, a0 - 0.15):
        railing(p.d, [(u, w, float(ramp_level(w))) for w in k0], 0.92, 2.0, "rails", STEEL["color"], METAL, 0.4, 0.02)
    # Lawns, their paved margins and the steps between them.
    begin = 0.9
    for i, (v0, v1, z, a1) in enumerate(LAWNS):
        below = LAWNS[i + 1][2] if i + 1 < len(LAWNS) else PLAZA
        n, foot, edge = int(round((z - below) / 0.42)), v1 + 1.3, a1 + 1.4
        p.b.flat([up(q, z) for q in rect(a0, begin, edge, foot)], [(0, 1, 2, 3)], **PAVING)
        p.b.flat([up(q, z + 0.03) for q in rect(a0 + 1.4, v0, a1, v1)], [(0, 1, 2, 3)], **GRASS)
        for k in range(n):
            top = z - (z - below) * (k / n)
            s = p.face((edge, foot + 0.95 * k), (a0, foot + 0.95 * k))
            s.wall(0, s.L, below - 0.6, top, **PAVING)
            if k:
                p.b.flat([up(q, top) for q in rect(a0, foot + 0.95 * (k - 1), edge, foot + 0.95 * k)], [(0, 1, 2, 3)], **PAVING)
        last = foot + 0.95 * (n - 1)
        for u in (a0 + 0.35, 38.0):
            railing(p.d, [(u, foot - 0.5, z), (u, last + 0.5, below + 0.1)], 0.92, 1.4, "rails", STEEL["color"], METAL, 0.4, 0.02)
        e = p.face((edge, begin), (edge, last))
        e.wall(0, e.L, below - 1.0, z, **PAVING)
        begin = last
    # Grey setts laid on the slope down to the pavement.
    U, V = np.linspace(a0, 41.4, 5), np.linspace(begin, 56.2, 5)
    H = np.array([[p.low(u, w) + 0.1 for u in U] for w in V])
    H[0] = np.maximum(H[0], PLAZA)
    quads(p.b, [[up((U[i], V[k]), H[k, i]), up((U[i + 1], V[k]), H[k, i + 1]), up((U[i + 1], V[k + 1]), H[k + 1, i + 1]), up((U[i], V[k + 1]), H[k + 1, i])] for k in range(4) for i in range(4)], **SETTS)
    # Wall to the higher ground in the south, overgrown, and the dark gate frame at its street end.
    c = [(46.0, 55.6), (47.6, 47.0), (50.6, 33.0), (54.2, 17.0), (57.4, 3.0)]
    for q0, q1 in zip(c, c[1:]):
        f = p.face(q1, q0)
        g = p.face(q0, q1)
        f.wall(0, f.L, -4.0, 1.35, **PAVING)
        g.wall(0, g.L, -4.0, 1.35, 0.3, **PAVING)
        f.blocks([(0, f.L, 1.35, 1.42)], 0.05, -0.35, faces="ftb", **PAVING)
        for s in np.arange(1.0, f.L - 0.5, 2.3):
            f.sheet(poly([(s - 0.7, -3.4), (s + 0.7, -3.4), (s + 0.95, -1.6), (s + 0.5, 0.4), (s + 0.1, 1.0), (s - 0.5, 0.2), (s - 0.9, -1.4)]), 0.06, 0.0, fine=True, **tone(VINE, 0.85 + 0.12 * (int(s * 3) % 3)))
    f = p.face((47.4, 48.0), (46.0, 55.6))
    f.blocks([(f.L - 1.6, f.L, -3.9, 0.55)], 0.5, -0.5, faces="flrt", **SLATE)
    for u, w, z in ((26.4, 3.0, 0.3), (29.0, 15.4, 0.42), (29.0, 29.6, -0.85), (29.0, 44.0, -1.7), (46.8, 1.8, 0.42), (47.2, 29.4, -0.85)):
        lamp(p, u, w, z)
    p.clear([(24.4, 1.0), (57.0, 3.0), (46.0, 56.0), (24.4, 56.0)])


# The offices -----------------------------------------------------------------------------------------------------------
@landmark("ncrm_admin", "lorraine")
def offices(p):
    """438 St. Martin Street: one painted brick storey with a glass corner under a thin canopy, a taller house behind it."""
    wall, brown = brick(96, 78, 70), paint(58, 48, 44)
    L, D, top = 19.54, 33.4, 5.55
    f = p.face((0, 0), (L, 0))
    a, b = 13.2, 17.05
    f.wall(0, a, -1.5, top, **wall)
    f.wall(b, L, -1.5, 5.3, **wall)
    f.wall(a, b, 4.6, top, -1.0, **wall)
    p.face(f.plan(a, 0), f.plan(a, -3.0)).wall(0, 3.0, -1.5, top, **wall)
    p.face(f.plan(b, -3.0), f.plan(b, 0)).wall(0, 3.0, -1.5, 5.3, **wall)
    lit = dict(frame=(172, 174, 172), tint=(120, 116, 104), use=OFFICE, level=0.021, blinds=0.0)
    glass(f, a, b - 1.25, 0.12, 3.1, -2.2, 2, 1, bar=0.08, **lit)
    glass(f, a, b, 3.1, 4.5, -2.2, 3, 1, bar=0.08, **lit)
    glass(f, b - 1.25, b, 0.12, 3.1, -2.2, 1, 1, bar=0.12, **lit)
    p.b.flat([up(q, 0.1) for q in (f.plan(a, 0.4), f.plan(b, 0.4), f.plan(b, -2.2), f.plan(a, -2.2))], [(0, 1, 2, 3)], **PAVING)
    canopy(f, a - 0.05, b + 1.0, 4.5, 0.95, 0.34, STEEL, under=(176, 166, 148))
    p.b.flat([up(q, 4.5) for q in (f.plan(a, 0), f.plan(b, 0), f.plan(b, -2.2), f.plan(a, -2.2))], [(3, 2, 1, 0)], color=(176, 166, 148), ao=0.7)
    f.blocks([(s - 0.08, s + 0.08, 4.48, 4.49) for s in (13.9, 15.1, 16.3)], -0.9, -1.06, faces="b", fine=True, color=(255, 214, 158), mat=LAMP, light=3.0, prog=WITH_LAMPS)
    for k, letter in enumerate("ADMINISTRATION"):  # each letter stands alone, about 0.6 m from the next
        f.text(letter, 4.4 + 0.592 * k, 3.5, 0.27, 0.09, "libre-franklin", weight=600, curve=2, fine=True, depth=0.05, color=(214, 214, 212), mat=METAL)
    for words, h in (("NATIONAL", 4.1), ("CIVIL RIGHTS", 3.78), ("MUSEUM", 3.46)):
        f.text(words, 1.75, h, 0.25, 0.06, "oswald", weight=600, align="left", curve=2, fine=True, depth=0.05, color=(220, 220, 218), mat=PAINT)
    f.text("AT THE LORRAINE MOTEL", 0.86, 3.18, 0.13, 0.05, "libre-franklin", weight=500, align="left", curve=2, fine=True, depth=0.03, color=(220, 220, 218), mat=PAINT)
    f.blocks([(0, a, top, top + 0.1), (b, L, 5.3, 5.4)], 0.04, -0.35, faces="flrtb", **tone(wall, 0.86))
    reeds(f, 0.25, a - 0.3)
    reeds(f, b + 0.25, L - 0.1)
    # The alley side: pairs of sash windows, heavy downpipes, tiles on the wall.
    s = p.face((0, D), (0, 0))
    holes = [(c - 0.5, c + 0.5, 1.15, 3.2) for c in (3.0, 5.2, 10.2, 12.4, 17.6, 19.8, 24.6, 28.0, 30.4)]
    opened(s, holes, -1.6, top, 0.16, **wall)
    hung(s, holes, -0.13, brown["color"], 1, 2, use=OFFICE, level=0.02, blinds=0.4)
    sills(s, holes, stone(196, 188, 176))
    for c in (7.8, 15.0, 22.2, 26.4):
        s.blocks([(c - 0.1, c + 0.1, -0.2, 4.2)], 0.2, 0.02, faces="flr", **brown)
        s.b.lathe([(0.1, 0), (0.12, 0.1), (0.3, 0.42), (0.32, 0.5)], s.at(c, 4.15, 0.18), 6, **brown)
    s.blocks([(0, D, top, top + 0.14)], 0.05, -0.3, faces="ftb", color=(150, 124, 100), mat=MATTE)
    o = p.face((L, 0), (L, D))
    o.wall(0, D, -1.6, top, **wall)
    lid(p.b, rect(0.2, 0.2, L - 0.2, D), top - 0.35, color=(196, 194, 188))
    for q in (rect(6.2, 6.5, 9.6, 10.6), rect(8.4, 13.4, 12.6, 20.6)):
        house(p.b, q, top - 0.4, top + 0.95, matte(150, 146, 140), (130, 130, 128), 0.1)
    # The house on Second Street.
    ring = [tuple(p.local(*q)) for q in ((309.1, -1155.5), (318.9, -1161.25), (316.2, -1183.1), (299.3, -1172.6))]
    for g in p.faces(ring):
        g.win(0, g.L, 0.2, 8.3, 2, max(2, int(round(g.L / 3.3))), dict(bay=3.3, storey=4.05, w=1.15, h=2.1, recess=0.16, mull=(0, 1.05), bar=0.05, frame=brown["color"], use=OFFICE, blinds=0.5), **wall)
        g.wall(0, g.L, -1.6, 0.2, **wall)
        g.wall(0, g.L, 8.3, 9.0, **wall)
        g.run([(0.0, 0.0), (0.12, 0.05), (0.3, 0.35), (0.42, 0.4), (0.42, 0.55), (0.0, 0.55)], 8.25, 0, g.L, 0.0, False, **tone(wall, 0.9))
    lid(p.b, ccw(ring), 8.75, color=(196, 194, 188))
    p.place([(0, 0), (L, 0), (L, D), (0, D)], 5.7, basis="measured")
    p.clear(ring)


def reeds(f, s0, s1):
    """A strip of horsetail, evergreen, dense and even like a brush."""
    y = min(f.low(s0), f.low(s1))
    f.blocks([(s0, s1, y - 0.3, y + 0.6)], 0.72, 0.14, faces="flrt", color=(44, 56, 34), mat=PLANTING)
    rng = np.random.default_rng(int(s0 * 100))
    n = int((s1 - s0) * 85)
    s, o, h, x = rng.uniform(s0, s1, n), np.where(np.arange(n) % 3 > 0, rng.uniform(0.7, 0.8, n), rng.uniform(0.14, 0.72, n)), rng.uniform(0.6, 1.02, n), rng.normal(0, 0.03, n)
    shade = rng.uniform(0.75, 1.25, n)
    quads(f.d, np.array([[f.at(a - 0.008, y, c), f.at(a + 0.008, y, c), f.at(a + 0.006 + e, y + k, c + 0.02), f.at(a - 0.006 + e, y + k, c + 0.02)] for a, c, k, e in zip(s, o, h, x)]), color=np.repeat(np.array((66, 84, 46)) * shade[:, None], 4, 0), mat=PLANTING)
