"""Sun Studio, 706 and 710 Union Avenue: the corner brick building, its painted walls, the neon and the giant guitar.

Plan from OpenStreetMap moved to the lidar edges, heights from the lidar of 2017, everything on the walls from photographs
of 2011 to 2025.
"""
from .kit import *  # noqa: F403

PLAN = dict(A=(2019.7, -640.5), J=(2024.4, -645.5), C1=(2030.65, -652.2), C2=(2033.05, -651.3), R1=(2036.7, -630.3), R2=(2033.0, -628.2), B1=(2027.6, -625.6), B2=(2024.0, -631.9))
BASE = 28.15  # the pavement at the corner

BRICKS = dict(color=(112, 74, 58), mat=BRICK)
PAINTED = dict(color=(146, 108, 96), mat=BRICK)  # the lane side has been painted over
WEST = dict(color=(96, 62, 54), mat=BRICK)
TEETH = dict(color=(76, 50, 42), mat=BRICK)
STONEWORK = dict(color=(176, 168, 150), mat=STONE)
WHITE = dict(color=(226, 224, 216), mat=PAINT)
CREAM = dict(color=(226, 208, 162), mat=MATTE)
INK = dict(color=(34, 28, 26), mat=MATTE)
GREEN = (24, 66, 54)
TIN = (50, 100, 88)
NEON = dict(mat=LAMP, prog=WITH_POWER)


def teeth(f, s0, s1, h0, h1, step=0.3):
    """Corner pilaster of brown bricks whose every other course stands out: the mark of this building."""
    n = int((h1 - h0) / step)
    f.blocks([(s0, s1, h0 + k * step, h0 + (k + 0.55) * step) for k in range(n)], 0.045, faces="flrtb", fine=True, **TEETH)
    f.wall(s0, s1, h0, h1, 0.006, fine=True, color=(88, 58, 47), mat=BRICK)


def upstairs(f, s, w, lights=1, awning=True):
    """Upper window: white sashes, soldier course with a stone at each end, awning of striped green metal."""
    f.hollow(s - w / 2, s + w / 2, 4.72, 6.42, 0.14, **BRICKS)
    f.pane(s - w / 2, s + w / 2, 4.72, 6.42, -0.14, (lights, 2), bar=0.07, frame=(214, 210, 200), glass=(20, 22, 24), use=OFFICE, blinds=0.5, level=0.006)
    f.blocks([(s - w / 2 - 0.2, s - w / 2, 6.42, 6.64), (s + w / 2, s + w / 2 + 0.2, 6.42, 6.64)], 0.03, fine=True, **STONEWORK)
    f.studs(np.arange(s - w / 2 + 0.05, s + w / 2, 0.1), 0.085, 6.42, 6.64, 0.018, color=(104, 66, 50), mat=BRICK)
    if awning:
        f.awning(s - w / 2 - 0.1, s + w / 2 + 0.1, 6.45, 0.85, 0.95, TIN, 0.1, slat=0.16, scallop=0.07)


def label(f, s, h, r):
    """The round Sun record label, painted flat on the brick."""
    ring = lambda a, b: shapely.Point(0, 0).buffer(a, quad_segs=8).difference(shapely.Point(0, 0).buffer(b, quad_segs=8))
    move = lambda g: shapely.affinity.translate(g, s, h)
    f.sheet(move(shapely.Point(0, 0).buffer(r, quad_segs=8)), 0.008, **CREAM)
    f.sheet(move(ring(r * 0.985, r * 0.95)), 0.014, fine=True, **INK)
    # Black record grooves stand between the letters, left and right.
    for k in range(6):
        a = r * (0.46 + 0.075 * k)
        g = ring(a + r * 0.022, a - r * 0.012)
        wedge = shapely.union_all([shapely.Polygon([(0, 0), *arc((0, 0), r * 1.2, m - 24, m + 24, 6)]) for m in (0, 180)])
        f.sheet(move(g.intersection(wedge)), 0.014, fine=True, **INK)
    black = shapely.union_all([shapely.Polygon([(0, 0), *arc((0, 0), r * 0.93, m - 62, m + 62, 14)]) for m in (90, 270)]).difference(shapely.Point(0, 0).buffer(r * 0.42, quad_segs=8))
    sun, studio = arc_letters("SUN", r * 0.52, r * 0.36, "alfa-slab-one", spacing=r * 0.05), arc_letters("Studio", r * 0.50, r * 0.3, "lobster", middle=-90, inward=True, spacing=r * 0.02)
    f.sheet(move(black.difference(shapely.union_all([sun, studio]).buffer(0.004))), 0.014, **INK)
    for word, m, inward in (("THE LEGENDARY", 90, False), ("MEMPHIS, TENNESSEE", -90, True)):
        f.sheet(move(arc_letters(word, r * 0.862, r * 0.052, "archivo-black", middle=m, inward=inward, spacing=r * 0.012, curve=1)), 0.02, fine=True, **CREAM)
    # A guitar across the middle, freely drawn.
    body = shapely.union_all([shapely.Point(-0.12, -0.12).buffer(0.19), shapely.Point(0.05, 0.02).buffer(0.145)])
    neck = shapely.LineString([(0.05, 0.02), (0.5, 0.36)]).buffer(0.035, cap_style="flat").union(shapely.LineString([(0.48, 0.345), (0.62, 0.45)]).buffer(0.06, cap_style="flat"))
    f.sheet(move(shapely.affinity.scale(body.union(neck), r, r, origin=(0, 0))), 0.02, fine=True, **INK)


def front_706(f):
    """The studio: one storey, a white shopfront with blinds, and SUN in neon over the door."""
    top = shapely.Polygon([(0, -1.5), (f.L, -1.5), (f.L, 5.55), (f.L - 0.75, 5.55), (f.L - 0.75, 5.3), (0.8, 5.3), (0.8, 5.65), (0, 5.65)])
    f.cut(top, [shapely.box(0.85, -1.5, 6.0, 3.2)], 0.25, **BRICKS)
    f.blocks([(0, f.L, 4.5, 4.68)], 0.07, faces="fltb", **STONEWORK)
    f.blocks([(-0.06, 0.86, 5.65, 5.78), (0.8, f.L - 0.75, 5.3, 5.4), (f.L - 0.8, f.L, 5.55, 5.65)], 0.07, -0.3, **STONEWORK)
    teeth(f, 0.0, 0.42, 0.45, 4.5)
    f.blocks([(0, 0.85, -1.5, 0.42), (6.0, f.L, -1.5, 0.42)], 0.03, faces="flrt", **WHITE)
    # White panelled shopfront with a window on either side of the door.
    f.wall(0.85, 6.0, 2.12, 3.2, -0.12, **WHITE)
    f.blocks([(0.85, 6.0, 2.05, 2.2)], -0.02, -0.25, **WHITE)
    f.blocks([(0.85, 2.72, -1.5, 0.42), (3.72, 6.0, -1.5, 0.42), (2.72, 3.72, -1.5, 0.03)], -0.05, -0.3, faces="ftlr", **WHITE)
    for s0, s1 in ((0.98, 2.6), (3.95, 5.87)):
        f.pane(s0, s1, 0.5, 2.05, -0.16, (2, 1), bar=0.05, frame=(40, 42, 44), glass=(58, 62, 66), shop=True, use=SHOP, blinds=1.0, level=0.018, cool=1.0)
        m, w = (s0 + s1) / 2, s1 - s0 - 0.35
        for word, h, tint in (("MEMPHIS", 1.62, (255, 44, 40)), ("RECORDING", 1.24, (70, 130, 255)), ("SERVICE", 0.86, (255, 44, 40))):
            f.text(word, m, h, 0.2, -0.13, "josefin-sans", fine=True, wide=w, weight=600, line=0.022, depth=0.02, color=tint, light=2.2, **NEON)
    f.blocks([(0.85, 0.98, 0.42, 2.12), (2.6, 2.75, 0.42, 2.12), (3.7, 3.95, 0.42, 2.12), (5.87, 6.0, 0.42, 2.12)], -0.08, -0.25, faces="flr", **WHITE)
    f.pane(2.75, 3.7, 0.03, 2.05, -0.2, (1, 1), bar=0.12, frame=(220, 218, 210), glass=(128, 124, 106), shop=True, use=SHOP, blinds=1.0, level=0.0125, cool=1.0)
    # The three letters stand in an arch over the door.
    for ch, s, h, tilt in (("S", 2.62, 3.5, 24), ("U", 3.24, 3.72, 0), ("N", 3.86, 3.5, -24)):
        g, w = letters(ch, 0.52, "bowlby-one")
        g = shapely.affinity.translate(shapely.affinity.rotate(shapely.affinity.translate(g, -w / 2, 0), tilt, origin=(0, 0)), s, h)
        f.sheet(g, 0.14, 0.06, color=(214, 188, 142), mat=MATTE)
        f.sheet(g.buffer(-0.06).boundary.buffer(0.02, quad_segs=1) if not g.buffer(-0.06).is_empty else g, 0.17, color=(255, 58, 30), light=4.0, **NEON)
    f.blocks([(5.62, 5.8, 2.75, 3.0)], 0.1, fine=True, **WHITE)


def front_710(f):
    """The cafe and shop: two storeys under a stepped parapet, a long dark window below a green awning."""
    L = f.L
    top = shapely.Polygon([(0, -1.5), (L, -1.5), (L, 8.75), (L - 0.95, 8.75), (L - 0.95, 8.35), (L - 1.75, 8.42), (L / 2, 8.95), (1.75, 8.42), (0.95, 8.35), (0.95, 8.75), (0, 8.75)])
    s = (0.93, 3.55, 7.35)
    holes = [shapely.box(s[0] - 0.42, 4.72, s[0] + 0.42, 6.42), shapely.box(s[1] - 0.98, 4.72, s[1] + 0.98, 6.42), shapely.box(s[2] - 0.98, 4.72, s[2] + 0.98, 6.42)]
    shopfront = shapely.box(0.3, -1.5, 1.3, 2.75).union(shapely.box(2.0, -1.5, 8.1, 2.75))
    f.cut(top, [*holes, shopfront], 0.0, **BRICKS)
    for x, w, n in zip(s, (0.84, 1.96, 1.96), (1, 2, 2)):
        upstairs(f, x, w, n, awning=n > 1)
    f.blocks([(0, L, 4.5, 4.72)], 0.07, faces="fltb", **STONEWORK)
    f.run([(0, 0), (0.08, 0.0), (0.12, 0.1), (0.12, 0.24), (0.0, 0.3)], 7.05, **STONEWORK)
    f.blocks([(-0.03, 0.98, 8.75, 8.86), (L - 0.98, L, 8.75, 8.86)], 0.06, -0.3, **STONEWORK)
    for a, c in (((0.95, 8.35), (1.75, 8.42)), ((1.75, 8.42), (L / 2, 8.95)), ((L / 2, 8.95), (L - 1.75, 8.42)), ((L - 1.75, 8.42), (L - 0.95, 8.35))):
        f.b.beam(f.at(a[0], a[1] + 0.05, -0.12), f.at(c[0], c[1] + 0.05, -0.12), 0.38, 0.1, **STONEWORK)
    f.sheet(shapely.Polygon([(L / 2 - 0.26, 8.0), (L / 2, 7.68), (L / 2 + 0.26, 8.0), (L / 2, 8.32)]), 0.03, 0.0, color=(206, 190, 160), mat=STONE)
    for x in (1.7, L / 2, L - 1.7):
        f.wall(x - 0.2, x + 0.2, 7.42, 7.58, 0.012, fine=True, color=(58, 44, 38), mat=LATTICE)
    # Street level: a recessed door beside the studio, then the long window over a white riser.
    f.hollow(0.3, 1.3, -0.05, 2.75, 0.55, sides="lrt", **BRICKS)
    f.pane(0.3, 1.3, 0.02, 2.75, -0.55, (1, 1), bar=0.1, frame=(30, 30, 30), glass=(16, 17, 18), shop=True, use=SHOP, level=0.006)
    f.hollow(2.0, 8.1, 0.55, 2.75, 0.18, sides="lrt", **BRICKS)
    f.pane(2.0, 8.1, 0.55, 2.75, -0.18, (5, 1), bar=0.05, frame=(26, 27, 28), glass=(17, 19, 21), shop=True, use=SHOP, blinds=0.1, level=0.009, cool=0.0)
    f.blocks([(2.0, 8.1, -1.5, 0.55)], -0.04, -0.3, faces="ft", **WHITE)
    f.blocks([(1.3, 2.0, -1.5, 0.42), (0.0, 0.3, -1.5, 0.42), (8.1, L, -1.5, 0.42)], 0.03, faces="flrt", **WHITE)
    f.awning(0.05, L - 0.65, 3.35, 1.5, 0.95, GREEN, 0.2, scallop=0.08)
    for word, h in (("SUN", 1.42), ("STUDIO", 1.02)):
        f.text(word, 5.6, h, 0.3, -0.15, "josefin-sans", fine=True, weight=600, line=0.03, depth=0.02, color=(255, 52, 42), light=3.0, **NEON)
    disc = shapely.Point(4.3, 1.0).buffer(0.24)
    f.sheet(disc, -0.15, fine=True, color=(24, 54, 74))
    f.text("J", 4.3, 0.92, 0.2, -0.14, "archivo-black", fine=True, depth=0.0, color=(220, 226, 230))
    for x in (0.0, L - 0.45):
        teeth(f, x, x + 0.45, 4.75, 7.05)


def corner(S, f, lane, front):
    """The cut corner: a white hood over the wooden door with the 710, a window with its awning, brick teeth to the top."""
    L = f.L
    f.cut(shapely.box(0, 3.1, L, 8.75), [shapely.box(L / 2 - 0.55, 4.72, L / 2 + 0.55, 6.42)], 0.0, **BRICKS)
    upstairs(f, L / 2, 1.1)
    f.blocks([(0, L, 4.5, 4.72)], 0.07, faces="flrtb", **STONEWORK)
    f.run([(0, 0), (0.08, 0.0), (0.12, 0.1), (0.12, 0.24), (0.0, 0.3)], 7.05, **STONEWORK)
    f.blocks([(-0.03, L + 0.03, 8.75, 8.86)], 0.06, -0.3, **STONEWORK)
    f.wall(L / 2 - 0.22, L / 2 + 0.22, 7.42, 7.6, 0.012, fine=True, color=(58, 44, 38), mat=LATTICE)
    for x in (0.0, L - 0.3):
        teeth(f, x, x + 0.3, 3.3, 8.75)
    # Entrance bay: white posts, glass at both sides, the fanlight.
    base = [front.plan(front.L - 0.95, 0.12), f.plan(0.0, 0.16), f.plan(L, 0.16), lane.plan(1.35, 0.12)]
    hood = [front.plan(front.L - 1.15, 0.0), front.plan(front.L - 1.15, 0.62), f.plan(-0.1, 0.72), f.plan(L + 0.1, 0.72), lane.plan(1.6, 0.62), lane.plan(1.6, 0.0)]
    ring = [*hood, lane.plan(1.2, -0.4), front.plan(front.L - 0.8, -0.4)]
    y = f.base
    prism(S.main, ring, y + 2.72, y + 3.12, bottom=True, **WHITE)
    prism(S.main, grow(ring, 0.06), y + 3.12, y + 3.2, color=(70, 74, 76), mat=METAL)
    for i, (p, q) in enumerate(zip(base, base[1:])):
        g = Face(S.main, S.fine, p, q, y)
        a, z = (0.0, g.L)
        g.blocks([(a, a + 0.14, -1.5, 2.72), (z - 0.14, z, -1.5, 2.72)], 0.05, -0.2, faces="flr", **WHITE)
        g.wall(a, z, 2.5, 2.72, 0.0, **WHITE)
        if i != 1:
            g.wall(a, z, -1.5, 0.4, 0.0, **WHITE)
            g.pane(a + 0.14, z - 0.14, 0.4, 2.5, -0.06, (1, 1) if i == 0 else (3, 8), bar=0.03, frame=(196, 200, 196), glass=(120, 132, 130) if i == 0 else (150, 164, 160), shop=True, use=SHOP, blinds=0.9, level=0.009, cool=0.3)
        else:
            m = z / 2
            g.pane(0.14, m - 0.55, 0.02, 2.5, -0.1, (1, 1), bar=0.08, frame=(224, 222, 214), glass=(96, 104, 104), shop=True, use=SHOP, blinds=0.9, level=0.009, cool=0.3)
            g.pane(m + 0.55, z - 0.14, 0.02, 2.5, -0.1, (1, 1), bar=0.08, frame=(224, 222, 214), glass=(96, 104, 104), shop=True, use=SHOP, blinds=0.9, level=0.009, cool=0.3)
            door = dict(color=(92, 48, 28), mat=WOOD)
            g.cut(shapely.box(m - 0.5, 0.05, m + 0.5, 2.1), [shapely.box(m - 0.3, 0.95, m + 0.3, 1.85)], 0.04, out=-0.08, **door)
            g.pane(m - 0.3, m + 0.3, 0.95, 1.85, -0.12, (1, 1), bar=0.02, frame=(60, 34, 22), glass=(14, 15, 16), shop=True, use=SHOP, level=0.01)
            g.blocks([(m - 0.55, m - 0.5, 0.05, 2.5), (m + 0.5, m + 0.55, 0.05, 2.5), (m - 0.5, m + 0.5, 2.1, 2.16)], 0.0, -0.1, faces="flrtb", **door)
            g.wall(m - 0.5, m + 0.5, 2.16, 2.5, -0.09, color=(28, 24, 24), mat=GLASS)
            fan = [shapely.LineString([(m, 2.18), (m + 0.44 * np.cos(a), 2.18 + 0.29 * np.sin(a))]).buffer(0.011, cap_style="flat") for a in np.linspace(0.2, np.pi - 0.2, 8)]
            g.sheet(shapely.union_all([*fan, shapely.LineString(arc((m, 2.18), 0.44, 0, 180, 12, ry=0.29)).buffer(0.014)]), -0.08, fine=True, color=(190, 146, 60), mat=METAL)
            g.text("710", m, 2.22, 0.15, -0.07, "playfair-display", fine=True, weight=700, depth=0.01, color=(214, 60, 40), mat=LAMP, light=0.12, prog=WITH_POWER)
            for word, h, c in (("The Legendary", 1.62, 0.045), ("SUN STUDIO", 1.52, 0.06), ("Open Every Day", 1.40, 0.045)):
                g.text(word, m, h, c, -0.11, "barlow", fine=True, weight=700, depth=0.0, color=(224, 196, 80))
            g.blocks([(m + 0.36, m + 0.42, 0.85, 1.3)], -0.03, -0.08, fine=True, color=(200, 160, 70), mat=METAL)
            g.blocks([(m - 0.55, m + 0.55, -1.5, 0.05)], 0.02, -0.3, faces="ftlr", color=(126, 122, 114), mat=CONCRETE)
    # A blank sign box on the front beside the door, under the guitar.
    front.blocks([(front.L - 0.62, front.L - 0.05, 3.3, 4.35)], 0.22, 0.0, color=(186, 176, 158), mat=PAINT)


def lane_side(f):
    """Sam Phillips Avenue: painted brick with the label and SUN STUDIO, small windows, pipes, a stepped parapet."""
    L = f.L
    steps = [(0, 8.75), (2.95, 8.75), (2.95, 8.22), (10.6, 8.3), (10.6, 7.82), (13.3, 7.82), (13.3, 8.12), (14.4, 8.12), (14.4, 7.72), (L, 7.66)]
    face = shapely.Polygon([(0, -1.5), (L, -1.5), *steps[::-1]])
    low = [(3.0, 0.95, 4.0, 2.55), (6.3, 1.2, 6.9, 2.5), (8.2, 0.02, 9.2, 2.3), (10.6, 1.1, 11.4, 2.5), (13.2, 0.02, 14.2, 2.3), (16.4, 1.0, 17.4, 2.4)]
    high = [(8.6, 4.75, 9.25, 6.35), (11.4, 4.75, 12.5, 6.35), (16.0, 4.75, 17.1, 6.35), (18.9, 4.75, 19.7, 6.35)]
    f.cut(face, [shapely.box(*q[:2], *q[2:]) for q in (*low, *high)], 0.16, **PAINTED)
    for a, b0, c, d in low:
        door = b0 < 0.1
        f.pane(a, c, b0, d, -0.16, (1, 1), bar=0.07, frame=(70, 62, 58), glass=(20, 21, 23) if not door else (60, 48, 42), use=SHOP, shop=door, blinds=0.6, level=0.004)
    for a, b0, c, d in high:
        f.pane(a, c, b0, d, -0.16, (1, 2), bar=0.06, frame=(96, 74, 66), glass=(20, 21, 23), use=OFFICE, blinds=0.5, level=0.005)
    for a, c in ((11.3, 12.6), (15.9, 17.2)):
        f.awning(a, c, 6.45, 0.8, 0.85, TIN, 0.1, slat=0.16, scallop=0.07)
    for (s0, h0), (s1, h1) in zip(steps, steps[1:]):
        if s1 > s0:
            f.b.beam(f.at(s0, h0 + 0.05, -0.1), f.at(s1, h1 + 0.05, -0.1), 0.34, 0.1, color=(150, 118, 106), mat=STONE)
    f.blocks([(0, 0.34, 4.5, 4.72), (0, 0.34, 7.05, 7.35)], 0.07, faces="frtb", **STONEWORK)
    label(f, 4.75, 6.45, 1.36)
    red = dict(color=(150, 46, 38), mat=MATTE)
    f.text("SUN STUDIO", 4.75 + 0.05, 4.33, 0.6, 0.006, "bowlby-one", wide=4.9, depth=0.0, spacing=0.05, **red)
    f.text("SUN STUDIO", 4.75, 4.38, 0.6, 0.012, "bowlby-one", wide=4.9, depth=0.0, spacing=0.05, **CREAM)
    for word, h in (("FREE PARKING", 6.95), ("IN REAR", 6.45)):
        f.text(word, 9.55, h, 0.36, 0.01, "barlow-condensed", align="left", weight=700, depth=0.0, **CREAM)
    label(f, 14.4, 5.9, 0.95)
    # What hangs on this wall: an air conditioner box, conduits, a camera.
    f.blocks([(2.75, 4.25, 2.7, 3.35)], 0.55, 0.0, color=(40, 40, 42), mat=PAINT)
    f.blocks([(2.4, 2.5, 3.6, 4.1), (15.0, 15.4, 0.6, 1.3)], 0.12, 0.0, fine=True, color=(120, 112, 106), mat=PAINT)
    pipe = dict(color=(150, 106, 92), mat=PAINT)
    for pts in ([(1.0, 3.9), (12.0, 3.95), (12.0, 7.7)], [(5.4, 0.0), (5.4, 3.92)], [(7.6, 0.9), (7.6, 1.6), (5.4, 1.6)], [(15.2, 1.2), (15.2, 7.6)]):
        for p, q in zip(pts, pts[1:]):
            f.d.beam(f.at(*p, 0.06), f.at(*q, 0.06), 0.06, 0.06, up=tuple(f.away), **pipe)
    teeth(f, 0.0, 0.3, 3.3, 8.75)


def west_side(f, drop):
    """Above the studio's roof: brown painted brick with the arrow to the parking lot and the label."""
    L = f.L
    face = shapely.Polygon([(0, 3.8), (L, 3.8), (L, 8.75), (L - 0.95, 8.75), (L - 0.95, 8.4), (2.6, 8.2), (2.6, 7.7), (0, 7.62)])
    f.sheet(face, 0.0, **WEST)
    for a, c in (((0, 7.62), (2.6, 7.7)), ((2.6, 8.2), (L - 0.95, 8.4))):
        f.b.beam(f.at(a[0], a[1] + 0.05, -0.1), f.at(c[0], c[1] + 0.05, -0.1), 0.34, 0.1, **STONEWORK)
    label(f, L - 3.4, 6.55, 1.2)
    for word, h in (("FREE PARKING", 6.85), ("IN REAR", 6.2)):
        f.text(word, L - 12.1, h, 0.48, 0.01, "barlow-condensed", align="left", weight=700, depth=0.0, **CREAM)
    f.sheet(shapely.LineString([(L - 12.5, 7.35), (L - 13.0, 6.75), (L - 12.5, 6.15)]).buffer(0.045, cap_style="flat", join_style="mitre").union(shapely.LineString([(L - 12.5, 6.15), (L - 12.5, 7.35)]).buffer(0.04)), 0.01, fine=True, **CREAM)


# The guitar -----------------------------------------------------------------------------------------------------------
def guitar(S, lane, front):
    """The Gibson ES-295 hung neck up beside the corner, square to Union Avenue: both faces are painted, mirror images."""
    size = 5.25  # metres from the strap button to the headstock
    at = np.array(front.at(front.L - 0.6, 3.3, 1.35))
    right = -front.away  # towards the building, where the cutaway is
    side = np.cross(right, UP)  # south-east, up Union Avenue
    k = size
    left = [(0.0, 0.0), (-0.10, 0.012), (-0.168, 0.06), (-0.196, 0.14), (-0.184, 0.212), (-0.145, 0.265), (-0.12, 0.305), (-0.124, 0.35), (-0.140, 0.40), (-0.128, 0.448), (-0.085, 0.48), (-0.028, 0.49)]
    bout = [(0.118, 0.462), (0.139, 0.405), (0.126, 0.352), (0.121, 0.305), (0.146, 0.265), (0.185, 0.212), (0.197, 0.14), (0.169, 0.06), (0.10, 0.012), (0.0, 0.0)]
    cut = [(0.028, 0.392), (0.06, 0.388), (0.092, 0.408), (0.112, 0.44), (0.118, 0.462)]
    ring = smooth(left, 0.022) + smooth(cut, 0.02)[:-1] + smooth(bout, 0.022)
    body = shapely.Polygon(ring).buffer(0)
    scale = lambda g: shapely.affinity.scale(g, k, k, origin=(0, 0))
    gold, rim = dict(color=(208, 188, 132), mat=PAINT), dict(color=(196, 178, 130), mat=PAINT)
    deep = 0.44
    b, d = S.main, S.fine
    mid = lambda out: at + side * out
    plate(b, scale(body), mid(-deep / 2), right, depth=deep, side=rim, back=True, **gold)
    neck = shapely.box(-0.024, 0.39, 0.024, 0.86)
    head = shapely.Polygon([(-0.024, 0.85), (0.024, 0.85), (0.042, 0.875), (0.044, 0.975), (0.05, 0.995), (0.02, 1.0), (0.0, 0.99), (-0.02, 1.0), (-0.05, 0.995), (-0.044, 0.975), (-0.042, 0.875)])
    plate(b, scale(neck.union(head)), mid(-0.12), right, depth=0.24, side=dict(color=(188, 172, 128), mat=PAINT), back=True, **rim)
    dark, ivory, steel = dict(color=(30, 24, 22), mat=PAINT), dict(color=(222, 204, 158), mat=PAINT), dict(color=(96, 116, 130), mat=METAL)
    for turn in (1, -1):
        # The far face is seen from the other side, where left and right change places.
        out = side * turn
        r = right * turn
        flip = (lambda g: scale(g)) if turn > 0 else (lambda g: shapely.affinity.scale(scale(g), -1, 1, origin=(0, 0)))
        put = lambda m, g, lift, thick, look, edge_=None: plate(m, flip(g), at + out * lift, r, depth=thick, side=edge_ or look, **look)
        face = deep / 2
        put(b, shapely.box(-0.021, 0.33, 0.021, 0.86), face, 0.05, dark)
        put(b, head.buffer(-0.004), 0.12, 0.03, dark)
        f_hole = shapely.LineString(smooth([(-0.112, 0.145), (-0.098, 0.150), (-0.098, 0.18), (-0.104, 0.215), (-0.104, 0.245), (-0.090, 0.25)], 0.01)).buffer(0.0062)
        f_hole = shapely.union_all([f_hole, shapely.Point(-0.112, 0.150).buffer(0.010), shapely.Point(-0.090, 0.244).buffer(0.009)])
        put(b, f_hole, face, 0.008, dark)
        put(b, shapely.affinity.scale(f_hole, -1, 1, origin=(0, 0)), face, 0.006, dark)
        guard = shapely.Polygon(smooth([(0.03, 0.225), (0.075, 0.20), (0.105, 0.225), (0.095, 0.29), (0.10, 0.345), (0.07, 0.37), (0.03, 0.375)], 0.02, closed=True)).buffer(0)
        put(b, guard, face + 0.03, 0.02, dict(color=(224, 206, 150), mat=PAINT))
        for h in (0.232, 0.325):
            put(b, shapely.box(-0.045, h - 0.017, 0.045, h + 0.017), face, 0.07, ivory)
        put(b, shapely.box(-0.046, 0.186, 0.05, 0.197), face, 0.06, steel)
        put(b, shapely.Polygon([(-0.034, 0.012), (0.034, 0.012), (0.046, 0.105), (-0.046, 0.105)]), face, 0.05, steel)
        put(d, shapely.Polygon([(-0.022, 0.022), (0.022, 0.022), (0.033, 0.095), (-0.033, 0.095)]), face + 0.05, 0.012, dark)
        put(b, shapely.LineString(smooth([(0.02, 0.118), (0.07, 0.135), (0.10, 0.165), (0.12, 0.165)], 0.02)).buffer(0.008), face + 0.08, 0.03, steel)
        put(d, shapely.box(-0.05, 0.105, 0.05, 0.128), face, 0.09, steel)
        for x, y in ((0.12, 0.128), (0.152, 0.15), (0.135, 0.09), (0.165, 0.112)):
            put(d, shapely.Point(x, y).buffer(0.0125, quad_segs=3), face, 0.10, ivory)
        for x in np.linspace(-0.012, 0.012, 6):
            put(d, shapely.box(x - 0.0009, 0.11, x + 0.0009, 0.875), face + 0.075, 0.004, dict(color=(190, 190, 186), mat=METAL))
        for h in (0.46, 0.515, 0.555, 0.60, 0.645, 0.72, 0.775):
            put(d, shapely.Polygon([(-0.014, h), (0.014, h), (0.011, h + 0.018), (-0.011, h + 0.018)]), face + 0.05, 0.004, dict(color=(226, 224, 214), mat=PAINT))
        for h in np.linspace(0.42, 0.845, 17):
            put(d, shapely.box(-0.021, h, 0.021, h + 0.0022), face + 0.05, 0.008, dict(color=(170, 168, 160), mat=METAL))
        flower = shapely.union_all([shapely.Point(0.072 + 0.016 * np.cos(a) * m, 0.30 + 0.026 * np.sin(a) * m).buffer(0.0055) for m, n in ((0.6, 4), (1.3, 6)) for a in np.linspace(0, 2 * np.pi, n, endpoint=False)])
        put(d, flower, face + 0.05, 0.003, dict(color=(176, 138, 70), mat=PAINT))
        name, w = letters("Gibson", 0.02, "lobster")
        put(d, shapely.affinity.translate(name, -w / 2, 0.955), 0.15, 0.003, ivory)
        for sx in (-1, 1):
            for h in (0.89, 0.92, 0.95):
                put(d, shapely.box(min(sx * 0.044, sx * 0.075), h - 0.0025, max(sx * 0.044, sx * 0.075), h + 0.0025).union(shapely.Point(sx * 0.075, h).buffer(0.0085, quad_segs=3)), -0.03, 0.06, ivory)
    # Brackets of blue steel back to the wall, and stays to the parapet.
    blue = dict(color=(40, 92, 128), mat=PAINT)
    wall = lambda h, o=0.0: np.array(front.at(front.L - 0.55, h, o))
    for h in (3.95, 4.9):
        b.beam(wall(h), wall(h, 0.42), 0.1, 0.1, **blue)
    b.beam(wall(7.0), wall(7.0, 1.32), 0.07, 0.07, **blue)
    top = at + UP * (0.93 * k)
    for q in (front.at(front.L - 4.5, 8.6, -0.1), lane.at(1.8, 8.8, -0.1), front.at(front.L - 0.2, 8.8, -0.1)):
        d.beam(top, np.array(q), 0.022, 0.022, color=(70, 72, 74), mat=METAL)


def pavement(S, f706, f710):
    """What stands before the door: two benches, urns, the state's marker, and the garden fence with the sunburst sign."""
    d = S.fine
    y = f710.base + 0.06
    iron, slats = dict(color=(34, 34, 36), mat=PAINT), dict(color=(150, 122, 92), mat=WOOD)
    for s in (3.6, 6.4):
        g = f710.sub(s - 0.75, s + 0.75, 0.12)
        g.base = y
        for x in (0.03, 1.47):
            g.blocks([(x - 0.03, x + 0.03, 0, 0.42), (x - 0.03, x + 0.03, 0.42, 0.85)], np.array([0.55, 0.12]), np.array([0.48, 0.05]), faces="flr", fine=True, **iron)
            g.blocks([(x - 0.03, x + 0.03, 0.36, 0.42), (x - 0.03, x + 0.03, 0.0, 0.42)], np.array([0.55, 0.12]), np.array([0.05, 0.05]), fine=True, **iron)
        g.blocks([(0, 1.5, 0.42, 0.46)] * 3, np.array([0.2, 0.36, 0.52]), np.array([0.07, 0.23, 0.39]), fine=True, **slats)
        g.blocks([(0.06, 1.44, 0.55, 0.62), (0.06, 1.44, 0.8, 0.88)], 0.1, 0.06, fine=True, **slats)
        for k in range(8):
            a = 0.1 + k * 0.165
            for p, q in (((a, 0.62), (a + 0.165, 0.8)), ((a + 0.165, 0.62), (a, 0.8))):
                d.beam(g.at(*p, 0.08), g.at(*q, 0.08), 0.02, 0.02, up=tuple(g.away), **iron)
    for s in (4.85, 5.15):
        turned(d, f710.plan(s, 0.32), [(0.12, y), (0.08, y + 0.08), (0.17, y + 0.2), (0.2, y + 0.42), (0.18, y + 0.42), (0.0, y + 0.38)], 10, color=(188, 184, 172), mat=CONCRETE)
    p = f710.plan(1.9, 2.3)
    d.tube([up(p, y - 0.4), up(p, y + 1.5)], 0.045, sides=6, **iron)
    sign = shapely.union_all([shapely.box(-0.54, 0, 0.54, 0.92), shapely.Point(0, 0.92).buffer(0.2)])
    m = np.array(up(p, y + 1.45)) - np.array(f710.away) * 0.03
    plate(d, sign, m, f710.right, depth=0.06, side=dict(color=(150, 138, 96), mat=METAL), back=True, color=(52, 74, 62), mat=PAINT)
    turned(d, f710.plan(8.45, 0.75), [(0.27, y), (0.31, y + 0.85), (0.27, y + 0.9), (0.0, y + 0.86)], 12, color=(38, 38, 40), mat=PAINT)
    # The garden's fence runs on from the studio's corner along the pavement and carries the yellow sunburst.
    a, e = np.array(f706.plan(-0.15, 0.0)), np.array(f706.plan(-13.4, 0.4))
    n = 60
    pts = [a + (e - a) * k / n for k in range(n + 1)]
    ys = [S.ground(p) for p in pts]
    for p, q, y0, y1 in zip(pts, pts[1:], ys, ys[1:]):
        for h in (0.2, 1.75, 1.95):
            d.beam(up(p, y0 + h), up(q, y1 + h), 0.04, 0.04, **iron)
        for t in (0.0, 0.5):
            m, h = p + (q - p) * t, y0 + (y1 - y0) * t
            d.beam(up(m, h - 0.1), up(m, h + 2.05), 0.022, 0.022, up=(1, 0, 0), **iron)
    for p, h in list(zip(pts, ys))[::10]:
        d.beam(up(p, h - 0.3), up(p, h + 2.15), 0.08, 0.08, up=(1, 0, 0), **iron)
    g = Face(S.main, S.fine, e, a, ys[30])
    c = g.L * 0.62
    sun = shapely.union_all([shapely.box(c - 0.95, 0.55, c + 0.95, 1.0), shapely.Polygon([(c - 0.68, 1.0), *arc((c, 1.0), 0.68, 180, 0, 16)])])
    g.sheet(sun, 0.09, 0.05, fine=True, color=(232, 176, 34), mat=PAINT)
    rays = [shapely.Polygon([(c + 0.3 * np.cos(m - 0.05), 1.0 + 0.3 * np.sin(m - 0.05)), (c + 0.62 * np.cos(m - 0.07), 1.0 + 0.62 * np.sin(m - 0.07)), (c + 0.62 * np.cos(m + 0.07), 1.0 + 0.62 * np.sin(m + 0.07)), (c + 0.3 * np.cos(m + 0.05), 1.0 + 0.3 * np.sin(m + 0.05))]) for m in np.linspace(0.18, np.pi - 0.18, 10)]
    red = dict(color=(150, 40, 36), mat=PAINT)
    g.sheet(shapely.union_all(rays), 0.095, fine=True, **red)
    g.sheet(shapely.box(c - 0.66, 0.84, c + 0.66, 1.0).buffer(0.03), 0.095, fine=True, **red)
    g.text("SUN STUDIO", c, 0.865, 0.11, 0.1, "alegreya-sc", fine=True, wide=1.2, weight=800, depth=0.0, color=(238, 214, 150))


def build(S):
    p = {k: S.local([v])[0] for k, v in PLAN.items()}
    b, d = S.on(BASE)
    f706, f710 = S.face(p["A"], p["J"], BASE), S.face(p["J"], p["C1"], BASE)
    cham, lane = S.face(p["C1"], p["C2"], BASE), S.face(p["C2"], p["R1"], BASE)
    back, west = S.face(p["R1"], p["R2"], BASE), S.face(p["R2"], p["J"], BASE)
    front_706(f706)
    front_710(f710)
    corner(S, cham, lane, f710)
    lane_side(lane)
    west_side(west, 0)
    back.cut(shapely.box(0, -1.5, back.L, 7.66), [shapely.box(0.7, 0.05, 1.7, 2.2), shapely.box(2.4, 4.7, 3.4, 6.2)], 0.15, **BRICKS)
    back.pane(0.7, 1.7, 0.05, 2.2, -0.15, (1, 1), color=(80, 70, 64), glass=(40, 36, 34), use=SHOP, level=0.0)
    back.pane(2.4, 3.4, 4.7, 6.2, -0.15, (1, 2), frame=(90, 74, 66), use=OFFICE, level=0.004)
    # Roofs: white membrane inside brick parapets; the studio's roof lies lower.
    high = [p[k] for k in ("J", "C1", "C2", "R1", "R2")]
    deck(b, high, BASE + 7.72, BASE + 7.73, 0.25, dict(color=(196, 194, 188)), BRICKS)
    for f, line in ((f710, [(0, 8.75), (0.95, 8.35), (1.75, 8.42), (f710.L / 2, 8.95), (f710.L - 1.75, 8.42), (f710.L - 0.95, 8.35), (f710.L, 8.75)]), (cham, [(0, 8.75), (cham.L, 8.75)]), (lane, [(0, 8.75), (2.95, 8.75), (2.95, 8.22), (10.6, 8.3)]), (west, [(2.6, 8.2), (west.L, 8.4)])):
        g = Face(b, d, f.plan(f.L, -0.25), f.plan(0, -0.25), BASE)
        shape = shapely.Polygon([(f.L - s, h) for s, h in line] + [(f.L - line[-1][0], 7.7), (f.L - line[0][0], 7.7)]).buffer(0)
        g.sheet(shape, 0.0, color=(120, 78, 62), mat=BRICK, ao=0.8)
    low = [p[k] for k in ("A", "J", "R2", "B1", "B2")]
    walls(b, low, BASE - 1.5, BASE + 5.0, skip=(0, 1), **WEST)
    deck(b, low, BASE + 4.45, BASE + 5.0, 0.25, dict(color=(190, 188, 182)), WEST, STONEWORK)
    pier = S.face(p["B2"], p["A"], BASE)
    pier.wall(pier.L - 0.9, pier.L, 5.0, 5.65, **WEST)
    pier.wall(0, pier.L - 0.9, 5.0, 5.2, **WEST)
    for q, size, h in (((4.5, 8.0), (1.9, 1.1, 1.3), 7.72), ((4.0, 13.0), (1.5, 0.9, 1.1), 7.72), ((-1.0, 9.0), (1.2, 0.8, 1.0), 4.45)):
        c = np.array(f710.plan(q[0], -q[1] * 0.62))
        b.box(up(c, BASE + h + size[1] / 2 + 0.2), size, yaw=0.75, color=(168, 170, 168), mat=PAINT)
    guitar(S, lane, f710)
    pavement(S, f706, f710)
    S.place("sun-studio", "Sun Studio", "Sam Phillips opened the Memphis Recording Service here on 3 January 1950; Elvis Presley first paid for a recording in the summer of 1953. Tours run daily.",
            [p[k] for k in ("A", "J", "C1", "C2", "R1", "R2", "B1", "B2")], BASE, BASE + 8.9)
