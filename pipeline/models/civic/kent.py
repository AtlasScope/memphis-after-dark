"""The Kent at 61 Keel Avenue: a tall brick hall with high windows inside a ring of low halls, a venue for weddings now.

Masses from lidar (2017) without the south-east corner, which had given way to a terrace by June 2025. Siding, fascia and
window frames after a newspaper photograph of December 2021, window spacing on the east side from the aerial. Zero is
68.0 m above sea level, the ground 2.2 m (Front Street) to 3.8 m (east) above it.
"""
from town import *

SIDING, SLATE, WHITE = dict(color=(116, 130, 129), mat=WOOD), dict(color=(56, 68, 82), mat=PAINT), (224, 224, 218)
RED = dict(color=(146, 86, 72), mat=BRICK)
WARM = dict(use=SHOP, shop=True, cool=0.0, level=0.014)


def build(m, f):
    small = m.glazing(5.9, 3.0, 1.2, 1.7, lift=0.1, recess=0.08, mull=(0.6, 0.57), frame=WHITE, blinds=0.3, **WARM)
    pair_ = m.glazing(5.2, 3.0, 2.3, 1.9, lift=0.1, recess=0.1, mull=(0.38, 0.63), frame=WHITE, blinds=0.2, **WARM)
    gate = m.glazing(6.4, 4.6, 3.4, 3.7, lift=-0.4, recess=0.12, mull=(1.7, 0.53), bar=0.03, frame=(44, 70, 66), glass=(48, 76, 72), use=WAREHOUSE, level=0.0)
    low = [(-23.0, -32.0), (-4.5, -32.0), (-4.5, -21.0), (23.0, -21.0), (23.0, 32.3), (-23.0, 32.3)]
    # Front Street, then round against the clock's hands.
    wall(m, low[5], low[0], FOOT, 3.4, **SIDING)
    wall(m, low[5], low[0], 3.4, 6.4, part=pair_, cols=12, rows=1, **SIDING)
    wall(m, low[5], low[0], 6.4, 8.9, **SIDING)
    cells(m, low[0], low[1], FOOT + 1.0, 6.5, [(5.0, 6.4, gate), (13.6, 6.4, gate)], **RED)
    wall(m, low[0], low[1], 6.5, 8.9, **RED)
    wall(m, low[1], low[2], FOOT, 8.9, **RED)
    glazed = m.glazing(3.4, 4.0, 3.0, 3.5, lift=-0.2, recess=0.14, mull=(0.75, 0.875), frame=(40, 44, 46), blinds=0.0, **WARM)
    wall(m, low[2], low[3], FOOT, 3.3, **RED)
    wall(m, low[2], low[3], 3.3, 7.3, part=glazed, cols=8, rows=1, **RED)
    wall(m, low[2], low[3], 7.3, 8.9, **RED)
    wall(m, low[3], low[4], FOOT, 4.6, **SIDING)
    wall(m, low[3], low[4], 4.6, 7.6, part=small, cols=9, rows=1, **SIDING)
    wall(m, low[3], low[4], 7.6, 8.9, **SIDING)
    cells(m, low[4], low[5], FOOT + 1.0, 7.0, [(10.0, 6.4, gate), (36.4, 6.4, gate)], **SIDING)
    wall(m, low[4], low[5], 7.0, 8.9, **SIDING)
    for i, (a, c) in enumerate(zip(low, low[1:] + low[:1])):
        rails(m, a, c, [8.72], 0.42, 0.28, back=0.2, **SLATE)
    lid(m, low, 9.0, color=MEMBRANE, mat=MATTE, ao=0.92)

    # The hall: brick and high windows under a flat ridge with sloping shoulders.
    high = m.glazing(3.2, 3.2, 1.9, 2.2, lift=0.1, recess=0.12, mull=(0.475, 0.55), frame=WHITE, blinds=0.0, use=SHOP, shop=True, cool=0.0, level=0.012)
    v0, v1 = -19.6, 12.4
    for a, c in (((7.8, v0), (7.8, v1)), ((-7.8, v1), (-7.8, v0))):
        wall(m, a, c, 9.0, 9.7, **RED)
        wall(m, a, c, 9.7, 12.9, part=high, cols=10, rows=1, **RED)
        wall(m, a, c, 12.9, 13.3, **RED)
    section = [(-7.8, 9.0), (7.8, 9.0), (7.8, 13.4), (5.6, 15.2), (-5.6, 15.2), (-7.8, 13.4)]
    n = 15.6
    sheet(m, Polygon([(u + 7.8, h + (0.45 if h > 13 else 0)) for u, h in section]), *on_wall((-7.8, v0), (7.8, v0), 0, 0), (0, 1, 0), 0.0, -0.35, **RED)
    sheet(m, Polygon([(7.8 - u, h + (0.45 if h > 13 else 0)) for u, h in section[::-1]]), *on_wall((7.8, v1), (-7.8, v1), 0, 0), (0, 1, 0), 0.0, -0.35, **RED)
    top = [(8.1, 13.15), (5.6, 15.2), (-5.6, 15.2), (-8.1, 13.15)]
    for (u0, h0), (u1, h1) in zip(top, top[1:]):
        flat_ = h0 == h1
        m.flat([up((u0, v0), h0), up((u0, v1), h0), up((u1, v1), h1), up((u1, v0), h1)], [(0, 1, 2, 3)], color=MEMBRANE if flat_ else (128, 136, 148), mat=MATTE if flat_ else METAL)
    # Raised roof towards Mill Avenue, and the storey of siding at the corner.
    for a, c in (((3.0, v1), (3.0, 32.0)), ((3.0, 32.0), (-3.2, 32.0)), ((-3.2, 32.0), (-3.2, v1))):
        wall(m, a, c, 8.9, 11.5, **SIDING)
    lid(m, rect(-3.2, v1, 3.0, 32.0), 11.5, color=MEMBRANE, mat=MATTE)
    ring = rect(-19.4, 20.4, -11.0, 32.0)
    square = m.glazing(2.9, 2.6, 1.7, 1.7, lift=0.1, recess=0.08, mull=(0.425, 0.57), frame=WHITE, blinds=0.3, use=OFFICE)
    for i in range(4):
        a, c = side(ring, i)
        wall(m, a, c, 9.0, 9.6, **SIDING)
        wall(m, a, c, 9.6, 12.2, part=square, cols=3, rows=1, **SIDING)
    blk(m, -20.0, -10.4, 19.8, 32.6, 12.2, 12.6, skip="", color=(188, 186, 178), mat=PAINT)
    equipment_on(m, [(-20.4, -5.4, 4.0, 2.2, 1.6), (-20.2, -23.2, 4.0, 1.6, 1.2), (-17.6, -28.8, 3.4, 1.4, 1.2), (-11.2, -28.8, 6.2, 2.1, 1.7), (15.0, -17.0, 4.4, 2.2, 1.6), (5.4, 21.2, 2.8, 3.8, 1.6), (-15.4, 13.6, 2.2, 3.4, 1.4)], 9.0)
    # The terrace, its walls and lights.
    y = 3.45
    for a, b_, c, d in ((-4.5, 22.6, -32.3, -21.0),):
        blk(m, a, b_, c, d, 0.5, y, color=(178, 160, 140), mat=CONCRETE)
    for u0, u1, v0_, v1_ in ((-4.2, 9.6, -32.3, -32.0), (9.4, 9.7, -32.0, -24.4), (22.3, 22.6, -32.3, -21.0), (9.6, 22.6, -32.3, -32.0)):
        blk(m, u0, u1, v0_, v1_, y, y + 1.0, **RED)
    for u in (-1.0, 4.4, 14.0, 19.0):
        festoon(f, [(u, -21.2, 6.8), (u + 1.6, -32.0, 6.4)], sag=0.5, step=1.5)
    ribs(f, (-4.4, -32.15), (22.6, -32.15), [2.0, 7.4, 12.0, 17.0, 22.0], y, 6.5, 0.12, 0.06, back=0.06, **SLATE)
    f.text("THE KENT", *on_wall(low[0], low[1], 9.2, 7.35, 0.05), (0, 1, 0), 0.75, font="josefin-sans", weight=600, depth=0.05, curve=2, color=(232, 230, 222), mat=PAINT)
    return dict(places={"kent": (rect(-23.0, -32.0, 23.0, 32.3), 15.6)})
