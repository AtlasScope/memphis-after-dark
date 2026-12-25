"""The railway bridge over Cooper Street with its row of steel house fronts, whose windows glow at night.

Position, direction, deck and street heights from the lidar of 2017; the order and the kinds of houses from photographs. The
fronts are simplified versions drawn for this model, not copies of the artwork.
"""
from .kit import *  # noqa: F403

Z = lambda navd: navd - NAVD
STREET, UNDER, DECK = Z(88.4), Z(92.62), Z(93.45)
BASE = Z(92.9)  # foot of the fronts
HALF = 9.75  # from the middle of the street to the abutments
BODY = dict(color=(136, 140, 138), mat=PAINT)
SHADE = dict(color=(108, 114, 114), mat=PAINT)
TRIM = dict(color=(164, 170, 168), mat=PAINT)
ROOF = dict(color=(64, 65, 66), mat=PAINT)
IRON = dict(color=(26, 26, 28), mat=PAINT)
WALL = dict(color=(168, 162, 144), mat=CONCRETE)
GLOW = dict(color=(226, 190, 128), mat=PAINT, light=0.035, prog=WITH_LAMPS)  # white panes by day, amber behind them at night
poly = shapely.Polygon


def window(f, x, y, w, h, across=2, up_=2, out=0.0, bar=0.035, trim=TRIM, head=0.0):
    """A pane that glows behind painted bars; head: rise of an arched top."""
    g = shapely.box(x, y, x + w, y + h) if not head else poly([(x, y), (x + w, y), *[(x + w / 2 + w / 2 * np.cos(a), y + h - head + head * np.sin(a)) for a in np.linspace(0, np.pi, 9)]])
    f.sheet(g, out + 0.02, **GLOW)
    f.sheet(g.buffer(0.05, join_style="mitre").difference(g), out + 0.06, out, **trim)
    x0, y0, x1, y1 = g.bounds
    for i in range(1, across):
        s = x0 + (x1 - x0) * i / across
        f.blocks([(s - bar / 2, s + bar / 2, y0, y1 - (head * 0.35 if head else 0))], out + 0.05, out + 0.02, faces="flr", **trim)
    for i in range(1, up_):
        s = y0 + (y1 - y0) * i / up_
        f.blocks([(x0, x1, s - bar / 2, s + bar / 2)], out + 0.05, out + 0.02, faces="ftb", **trim)


def plate_(f, pts, out=0.0, back=-0.25, look=BODY):
    f.sheet(poly(pts), out, back, **look)


def door(f, x, w, h, out=0.0, look=SHADE):
    f.blocks([(x, x + w, 0, h)], out + 0.03, out, faces="flrt", **look)
    f.sheet(shapely.box(x - 0.05, 0, x + w + 0.05, h + 0.05).difference(shapely.box(x, 0, x + w, h)), out + 0.06, out, **TRIM)


def railing_(f, x0, x1, y0, h, out):
    f.blocks([(x0, x1, y0 + h - 0.04, y0 + h), (x0, x1, y0 + 0.06, y0 + 0.1)], out + 0.03, out - 0.02, **ROOF)
    n = max(2, int((x1 - x0) / 0.13))
    f.blocks([(s - 0.012, s + 0.012, y0 + 0.1, y0 + h) for s in np.linspace(x0, x1, n)], out + 0.015, out - 0.01, faces="flr", fine=True, **ROOF)


def gable_(f, x0, x1, eave, apex, over=0.12, out=0.02, thick=0.13, look=ROOF):
    """Two sloping edges of a roof."""
    m, k = (x0 + x1) / 2, (apex - eave) / ((x1 - x0) / 2)
    g = poly([(x0 - over, eave - over * k), (m, apex), (x1 + over, eave - over * k), (x1 + over, eave - over * k + thick), (m, apex + thick), (x0 - over, eave - over * k + thick)])
    f.sheet(g, out + 0.08, out - 0.25, **look)


# North side, from the east ------------------------------------------------------------------------------------------------
def gabled(f, x):
    plate_(f, [(x, 0), (x + 1.55, 0), (x + 1.55, 1.55), (x + 0.775, 2.32), (x, 1.55)])
    gable_(f, x, x + 1.55, 1.55, 2.32)
    f.sheet(shapely.Point(x + 0.775, 1.86).buffer(0.1, quad_segs=3), 0.02, **ROOF)
    for s in (0.24, 0.90):
        window(f, x + s, 0.42, 0.42, 0.92, 1, 3)
    plate_(f, [(x + 1.6, 0), (x + 3.4, 0), (x + 3.4, 1.5), (x + 1.6, 1.5)], -0.12, look=SHADE)
    f.sheet(poly([(x + 1.3, 1.5), (x + 3.5, 1.5), (x + 3.4, 2.05), (x + 1.65, 2.05)]), 0.06, -0.25, **ROOF)
    door(f, x + 1.72, 0.42, 1.3, -0.12)
    for s in (2.3, 2.86):
        window(f, x + s, 0.42, 0.4, 0.88, 1, 3, out=-0.12)
    f.blocks([(x + s, x + s + 0.07, 0, 1.5) for s in (2.2, 3.33)], 0.06, -0.02, faces="flr", **TRIM)
    railing_(f, x + 2.27, x + 3.33, 0.0, 0.42, 0.03)
    f.blocks([(x, x + 3.4, -0.02, 0.2)], 0.05, -0.2, **SHADE)
    return 3.4


def shops(f, x):
    W = 4.5
    plate_(f, [(x, 0), (x + W, 0), (x + W, 2.9), (x, 2.9)])
    f.blocks([(x - 0.05, x + W + 0.05, 2.86, 3.0)], 0.12, -0.25, **ROOF)
    for s in (0.38, 1.52, 2.64, 3.78):
        window(f, x + s, 1.72, 0.34, 0.62, 1, 2)
        f.sheet(poly([(x + s - 0.05, 2.12), (x + s + 0.39, 2.12), (x + s + 0.39, 2.42), (x + s - 0.05, 2.42)]), 0.16, 0.0, **ROOF)
    f.sheet(poly([(x + 0.05, 1.18), (x + W - 0.05, 1.18), (x + W - 0.05, 1.32), (x + 0.05, 1.32)]), 0.3, -0.05, **ROOF)
    for s in (0.12, 1.12, 2.78, 3.74):
        window(f, x + s, 0.36, 0.62, 0.8, 4, 4, bar=0.022, trim=ROOF)
        f.blocks([(x + s, x + s + 0.62, 0.02, 0.3)], 0.03, 0.0, faces="flrt", **SHADE)
    door(f, x + 1.86, 0.8, 1.12, look=dict(color=(140, 136, 126), mat=PAINT))
    window(f, x + 1.95, 0.4, 0.62, 0.62, 2, 1, out=0.03)
    f.blocks([(x + s, x + s + 0.06, 0, 1.2) for s in (0.02, 0.86, 1.76, 2.68, 3.52, 4.42)], 0.28, 0.2, faces="flr", **ROOF)
    return W


def gazebo(f, x):
    W = 2.8
    f.sheet(poly([(x, 1.78), (x + W - 0.05, 1.78), (x + W / 2, 2.6)]), 0.05, -0.2, **ROOF)
    f.sheet(poly([(x + 0.75, 1.78), (x + W - 0.8, 1.78), (x + W / 2, 2.58)]), 0.08, 0.05, **BODY)
    f.blocks([(x + 0.05, x + W - 0.1, 1.68, 1.78), (x + 0.05, x + W - 0.1, 1.26, 1.32)], 0.04, -0.1, **TRIM)
    f.blocks([(x + s, x + s + 0.07, 0, 1.7) for s in (0.08, 0.62, 2.0, 2.6)], 0.05, -0.05, faces="flr", **TRIM)
    f.blocks([(x + s, x + s + 0.05, 1.32, 1.68) for s in (0.22, 0.34, 0.46, 2.14, 2.26, 2.38, 2.5)], 0.03, -0.02, faces="flr", fine=True, **TRIM)
    f.blocks([(x, x + 0.75, 0, 0.56), (x, x + W, -0.02, 0.08)], 0.06, -0.15, **SHADE)
    p = f.plan(x + W + 0.12, 0.05)
    b = f.b
    turned(b, p, [(0.13, f.base), (0.13, f.base + 0.08), (0.08, f.base + 0.14), (0.08, f.base + 0.55), (0.045, f.base + 0.62), (0.035, f.base + 1.66), (0.09, f.base + 1.78)], 8, **TRIM)
    lamp(b, p, f.base + 1.92, 0.16, 2.2)
    return W + 0.2


def bungalow(f, x):
    W = 4.1
    plate_(f, [(x, 0), (x + W, 0), (x + W, 1.62), (x, 1.62)])
    f.sheet(poly([(x - 0.05, 1.6), (x + W + 0.05, 1.6), (x + 3.4, 2.08), (x + 0.02, 2.08)]), 0.02, -0.25, **ROOF)
    for c, a in ((2.15, 2.72), (3.2, 2.6)):
        plate_(f, [(x + c - 0.6, 2.05), (x + c + 0.6, 2.05), (x + c, a - 0.03)], 0.05, -0.2)
        gable_(f, x + c - 0.6, x + c + 0.6, 2.05, a, 0.06, 0.05, 0.08)
        window(f, x + c - 0.1, 2.16, 0.2, 0.24, 2, 2, out=0.05, bar=0.02)
    f.sheet(poly([(x + 0.08, 1.55), (x + 2.75, 1.55), (x + 2.5, 1.8), (x + 0.36, 1.8)]), 0.25, 0.0, **TRIM)
    door(f, x + 0.28, 0.46, 1.32)
    window(f, x + 1.08, 0.66, 0.54, 0.76, 1, 3)
    door(f, x + 1.86, 0.62, 1.4, look=ROOF)
    window(f, x + 1.92, 0.12, 0.5, 1.2, 2, 5, out=0.03, bar=0.03)
    window(f, x + 3.08, 0.66, 0.54, 0.76, 1, 2)
    f.blocks([(x + s, x + s + 0.07, 0, 1.56) for s in (0.1, 1.7, 2.66)], 0.24, 0.16, faces="flr", **TRIM)
    railing_(f, x + 0.18, x + 1.7, 0.2, 0.42, 0.2)
    f.blocks([(x, x + W, -0.02, 0.26)], 0.05, -0.2, **SHADE)
    return W


def victorian(f, x):
    W = 4.6
    k = dict(look=SHADE)
    plate_(f, [(x + 0.95, 0), (x + 4.4, 0), (x + 4.4, 3.1), (x + 3.68, 3.62), (x + 2.96, 3.1), (x + 0.95, 3.1)], **k)
    f.sheet(poly([(x + 1.8, 3.1), (x + 3.2, 3.1), (x + 3.1, 3.62), (x + 2.15, 3.62)]), -0.05, -0.25, **ROOF)
    gable_(f, x + 2.96, x + 4.4, 3.1, 3.62, 0.08)
    window(f, x + 3.2, 2.86, 0.96, 0.36, 3, 1, head=0.30)
    window(f, x + 3.16, 2.05, 1.04, 0.72, 3, 3)
    window(f, x + 3.16, 0.46, 1.04, 0.74, 3, 3)
    # Turret, a little in front, with its pointed roof.
    f.blocks([(x + 0.92, x + 1.86, 0, 3.24)], 0.16, -0.25, faces="flrt", **SHADE)
    p = f.plan(x + 1.39, -0.06)
    turned(f.b, p, [(0.62, f.base + 3.2), (0.0, f.base + 4.1)], 8, soft=False, **BODY)
    for s in (1.02, 1.46):
        window(f, x + s, 3.0, 0.3, 0.14, 1, 1, out=0.16)
        window(f, x + s, 2.05, 0.3, 0.76, 1, 3, out=0.16)
        window(f, x + s, 0.46, 0.3, 0.76, 1, 3, out=0.16)
    # Middle bay with its little balcony.
    plate_(f, [(x + 1.95, 1.76), (x + 2.85, 1.76), (x + 2.85, 2.86), (x + 2.4, 3.2), (x + 1.95, 2.86)], 0.12, -0.05, look=SHADE)
    gable_(f, x + 1.95, x + 2.85, 2.86, 3.2, 0.06, 0.12, 0.06, TRIM)
    door(f, x + 2.2, 0.4, 1.0 + 0.0, 0.12)
    window(f, x + 2.22, 1.9, 0.36, 0.86, 1, 2, out=0.12)
    railing_(f, x + 1.98, x + 2.82, 1.76, 0.36, 0.22)
    f.sheet(poly([(x, 1.46), (x + W, 1.46), (x + W - 0.4, 1.72), (x + 0.42, 1.72)]), 0.3, -0.1, **BODY)
    plate_(f, [(x + 1.95, 1.48), (x + 2.85, 1.48), (x + 2.4, 1.86)], 0.34, 0.2)
    door(f, x + 2.14, 0.5, 1.3)
    window(f, x + 1.98, 0.3, 0.12, 0.96, 1, 3)
    window(f, x + 2.68, 0.3, 0.12, 0.96, 1, 3)
    f.blocks([(x + s, x + s + 0.05, 0, 1.48) for s in (0.06, 1.9, 2.88, W - 0.12)], 0.28, 0.2, faces="flr", **TRIM)
    f.blocks([(x, x + W, -0.02, 0.18)], 0.3, -0.2, **BODY)
    return W


def cottage(f, x):
    W = 2.9
    plate_(f, [(x, 0), (x + 1.7, 0), (x + 1.7, 1.9), (x + 1.3, 2.42), (x, 1.4)], look=SHADE)
    f.sheet(poly([(x - 0.1, 1.34), (x + 1.3, 2.42), (x + 2.1, 1.84), (x + 2.1, 1.98), (x + 1.3, 2.56), (x - 0.1, 1.48)]), 0.05, -0.2, **ROOF)
    f.blocks([(x + 0.68, x + 0.92, 0, 2.5)], 0.1, -0.25, faces="flrt", **BODY)
    window(f, x + 0.2, 0.42, 0.26, 0.68, 1, 2)
    window(f, x + 1.06, 0.42, 0.22, 0.68, 1, 2)
    window(f, x + 1.16, 1.86, 0.3, 0.24, 2, 1)
    plate_(f, [(x + 1.38, 0), (x + W, 0), (x + W, 1.46), (x + 2.14, 2.06), (x + 1.38, 1.46)], 0.14, -0.1)
    gable_(f, x + 1.38, x + W, 1.46, 2.06, 0.05, 0.14, 0.07, TRIM)
    window(f, x + 1.72, 0.56, 0.84, 0.76, 3, 2, out=0.14)
    f.blocks([(x + 1.9 - k * 0.05, x + 2.38 + k * 0.05, 0.42 - 0.14 * k, 0.52 - 0.14 * k) for k in range(4)], [0.2 + 0.05 * k for k in range(4)], 0.14, **TRIM)
    return W


# South side, from the west --------------------------------------------------------------------------------------------------
def foursquare(f, x):
    W = 3.3
    plate_(f, [(x, 0), (x + W, 0), (x + W, 2.52), (x, 2.52)])
    f.sheet(poly([(x - 0.14, 2.52), (x + W + 0.14, 2.52), (x + W / 2 + 0.25, 3.28), (x + W / 2 - 0.25, 3.28)]), 0.14, -0.25, **ROOF)
    f.blocks([(x + 1.2, x + 2.1, 2.6, 2.92)], 0.2, 0.0, faces="flr", **BODY)
    f.sheet(poly([(x + 1.08, 2.9), (x + 2.22, 2.9), (x + 1.8, 3.1), (x + 1.5, 3.1)]), 0.24, 0.0, **ROOF)
    window(f, x + 1.3, 2.66, 0.7, 0.2, 2, 1, out=0.2)
    f.blocks([(x + 0.24, x + 0.46, 2.6, 3.24)], 0.02, -0.25, faces="flrt", **BODY)
    for s in (0.22, 2.1):
        window(f, x + s, 1.62, 0.96, 0.62, 3, 3)
    f.sheet(poly([(x - 0.02, 1.14), (x + W + 0.02, 1.14), (x + W - 0.52, 1.46), (x + 0.5, 1.46)]), 0.34, -0.05, **ROOF)
    window(f, x + 0.22, 0.5, 0.98, 0.58, 3, 3)
    door(f, x + 2.2, 0.46, 1.06)
    window(f, x + 2.0, 0.24, 0.12, 0.8, 1, 1)
    window(f, x + 2.74, 0.24, 0.12, 0.8, 1, 1)
    f.blocks([(x + s, x + s + 0.06, 0, 1.16) for s in (0.02, 1.58, W - 0.08)], 0.3, 0.22, faces="flr", **TRIM)
    railing_(f, x + 0.08, x + 1.58, 0.2, 0.34, 0.26)
    f.blocks([(x, x + W, -0.02, 0.24)], 0.3, -0.2, **SHADE)
    return W


def porch(f, x):
    W = 5.2
    plate_(f, [(x, 0), (x + W, 0), (x + W, 1.56), (x, 1.56)], -0.05, look=SHADE)
    f.sheet(poly([(x - 0.05, 1.54), (x + W + 0.05, 1.54), (x + W - 0.55, 2.06), (x + 0.5, 2.06)]), 0.12, -0.25, **ROOF)
    for c, half, a in ((0.82, 0.82, 2.48), (4.34, 0.62, 2.36)):
        plate_(f, [(x + c - half, 1.6), (x + c + half, 1.6), (x + c, a - 0.02)], 0.16, -0.1)
        gable_(f, x + c - half, x + c + half, 1.6, a, 0.06, 0.16, 0.08)
    window(f, x + 0.6, 1.72, 0.44, 0.26, 3, 1, out=0.16, head=0.22)
    window(f, x + 4.24, 1.82, 0.2, 0.22, 1, 1, out=0.16)
    for s in (0.2, 1.02, 3.72, 4.52):
        window(f, x + s, 0.22, 0.36, 1.18, 2, 4, out=-0.05, bar=0.025)
    door(f, x + 2.34, 0.46, 1.26, -0.05)
    f.blocks([(x + s, x + s + 0.08, 0, 1.56) for s in (0.0, 0.76, 1.84, 3.2, 4.3, W - 0.08)], 0.16, 0.06, faces="flr", **BODY)
    railing_(f, x + 0.08, x + 1.84, 0.12, 0.36, 0.1)
    railing_(f, x + 3.28, x + W - 0.08, 0.12, 0.36, 0.1)
    f.blocks([(x, x + W, -0.02, 0.14)], 0.2, -0.2, **BODY)
    return W


def mission(f, x):
    W = 4.9
    m = W / 2
    c = [(-0.95, 1.86), (-0.9, 1.98), (-0.72, 2.05), (-0.62, 2.18), (-0.42, 2.3), (0.0, 2.36), (0.42, 2.3), (0.62, 2.18), (0.72, 2.05), (0.9, 1.98), (0.95, 1.86)]
    outline = [(x, 0), (x + W, 0), (x + W, 2.06), (x + W - 0.42, 2.06), (x + W - 0.56, 1.86), *[(x + m + a, y) for a, y in c[::-1]], (x + 0.56, 1.86), (x + 0.42, 2.06), (x, 2.06)]
    plate_(f, outline, look=BODY)
    top = np.array([p for p in outline if p[1] > 0])
    g = shapely.LineString(top).buffer(0.045, cap_style="flat", join_style="mitre")
    f.sheet(g, 0.08, -0.25, **TRIM)
    f.sheet(shapely.box(x + m - 0.5, 0.0, x + m + 0.5, 1.72), 0.04, 0.0, **SHADE)
    window(f, x + m - 0.42, 0.06, 0.84, 0.92, 2, 1, out=0.04)
    f.blocks([(x + m - 0.55, x + m + 0.55, 1.02, 1.1)], 0.3, 0.0, **ROOF)
    window(f, x + 0.24, 0.46, 2.0 - 0.36, 0.5, 3, 1)
    window(f, x + W - 1.04, 0.46, 0.78, 0.5, 2, 1)
    return W


def shotgun(f, x):
    W = 1.7
    plate_(f, [(x, 0), (x + W, 0), (x + W, 1.42), (x + W / 2, 2.18), (x, 1.42)], look=BODY)
    gable_(f, x, x + W, 1.42, 2.18, 0.08)
    window(f, x + W / 2 - 0.07, 1.64, 0.14, 0.18, 1, 1)
    f.sheet(poly([(x - 0.06, 1.32), (x + W + 0.06, 1.32), (x + W - 0.3, 1.52), (x + 0.3, 1.52)]), 0.26, 0.0, **TRIM)
    window(f, x + 0.24, 0.44, 0.5, 0.74, 1, 3)
    door(f, x + 0.98, 0.42, 1.14)
    f.blocks([(x + s, x + s + 0.05, 0, 1.34) for s in (0.02, W - 0.07)], 0.24, 0.17, faces="flr", **TRIM)
    railing_(f, x + 0.07, x + 0.9, 0.16, 0.36, 0.2)
    f.blocks([(x, x + W, -0.02, 0.16)], 0.26, -0.2, **SHADE)
    return W


def church(f, x):
    W = 3.5
    m = x + W / 2
    plate_(f, [(x, 0), (x + W, 0), (x + W, 1.72), (m, 2.86), (x, 1.72)], look=BODY)
    f.sheet(poly([(x - 0.14, 1.62), (m, 2.94), (x + W + 0.14, 1.62), (x + W + 0.14, 1.78), (m, 3.1), (x - 0.14, 1.78)]), 0.1, -0.25, **ROOF)
    f.blocks([(x + 0.55, x + W - 0.55, 1.98, 2.1)], 0.1, 0.0, **TRIM)
    for s in (0.62, 0.86, 2.52, 2.76):
        f.blocks([(x + s, x + s + 0.12, 0.12, 1.98)], 0.08, 0.0, faces="flr", **SHADE)
    door(f, m - 0.34, 0.68, 1.16)
    window(f, m - 0.34, 1.18, 0.68, 0.36, 4, 1, head=0.34)
    window(f, m - 0.24, 0.1, 0.48, 0.96, 2, 1, out=0.03)
    g = shapely.Point(m, 2.34).buffer(0.17, quad_segs=5)
    f.sheet(g, 0.02, **GLOW)
    f.sheet(shapely.Point(m, 2.34).buffer(0.21, quad_segs=5).difference(g), 0.06, 0.0, **TRIM)
    f.blocks([(m - 0.17, m + 0.17, 2.32, 2.36)], 0.05, 0.02, faces="ftb", **TRIM)
    f.blocks([(m - 0.02, m + 0.02, 2.17, 2.51)], 0.05, 0.02, faces="flr", **TRIM)
    f.blocks([(m - 0.34, m + 0.34, 2.8, 3.16)], 0.12, -0.5, faces="flrt", **BODY)
    p = f.plan(m, -0.19)
    turned(f.b, p, [(0.42, f.base + 3.16), (0.42, f.base + 3.22), (0.32, f.base + 3.24), (0.0, f.base + 5.0)], 8, soft=False, **BODY)
    f.b.beam(up(p, f.base + 4.9), up(p, f.base + 5.35), 0.03, 0.03, up=(1, 0, 0), **TRIM)
    q = f.at(m, 5.22, -0.19)
    f.b.beam(q - f.right * 0.1, q + f.right * 0.1, 0.03, 0.03, **TRIM)
    f.blocks([(x, x + W, -0.02, 0.12)], 0.12, -0.2, **SHADE)
    return W


def dormered(f, x):
    W = 3.2
    plate_(f, [(x, 0), (x + W, 0), (x + W, 1.42), (x, 1.42)], look=SHADE)
    f.sheet(poly([(x - 0.12, 1.4), (x + W + 0.12, 1.4), (x + W - 0.62, 2.2), (x + 0.62, 2.2)]), 0.2, -0.25, **ROOF)
    plate_(f, [(x + 1.2, 1.72), (x + 2.0, 1.72), (x + 2.0, 2.02), (x + 1.6, 2.32), (x + 1.2, 2.02)], 0.26, 0.0)
    gable_(f, x + 1.2, x + 2.0, 2.02, 2.32, 0.08, 0.26, 0.07)
    window(f, x + 1.36, 1.8, 0.48, 0.24, 2, 1, out=0.26)
    for s in (0.3, 0.86):
        window(f, x + s, 0.4, 0.44, 0.76, 1, 2)
    door(f, x + 1.52, 0.44, 1.16)
    window(f, x + 2.32, 0.4, 0.5, 0.76, 2, 2)
    f.blocks([(x + s, x + s + 0.08, 0, 1.42) for s in (0.02, 1.38, 2.06, W - 0.1)], 0.24, 0.14, faces="flr", **BODY)
    railing_(f, x + 0.1, x + 1.38, 0.14, 0.36, 0.18)
    railing_(f, x + 2.14, x + W - 0.1, 0.14, 0.36, 0.18)
    f.blocks([(x, x + W, -0.02, 0.16)], 0.24, -0.2, **BODY)
    return W


def bridge(S, F):
    """Two plate girders with stiffeners, the ballast deck, cross beams, one steel bent at the west kerb, painted abutments."""
    b, d = S.main, S.fine
    L = 12.4
    P = lambda u, v, y: up(F(u, v), y)
    for s in (-1, 1):
        for f in (S.face(F(L, s * 2.42), F(-L, s * 2.42), 0.0), S.face(F(-L, s * 2.42), F(L, s * 2.42), 0.0)):
            f.wall(0, f.L, UNDER, Z(94.55), 0.02, **IRON)
            f.blocks([(0, f.L, Z(94.5), Z(94.6)), (0, f.L, UNDER, UNDER + 0.09)], 0.2, 0.0, faces="ftb", **IRON)
            f.blocks([(x - 0.03, x + 0.03, UNDER + 0.09, Z(94.5)) for x in f.row(1.5)], 0.16, 0.02, faces="flr", **IRON)
    r = [F(-L, -2.4), F(L, -2.4), F(L, 2.4), F(-L, 2.4)]
    lid(b, r, DECK, color=(96, 90, 82), mat=CONCRETE)
    under(b, r, UNDER + 0.35, ao=0.5, **IRON)
    for u in np.arange(-9.0, 9.1, 1.8):
        b.beam(P(u, -2.4, UNDER + 0.2), P(u, 2.4, UNDER + 0.2), 0.25, 0.36, **IRON)
    for v in (-0.72, 0.72):
        b.beam(P(-L - 1, v, DECK + 0.2), P(L + 1, v, DECK + 0.2), 0.07, 0.16, color=(92, 78, 68), mat=METAL)
    for u in np.arange(-L, L, 0.62):
        d.beam(P(u, -1.3, DECK + 0.05), P(u, 1.3, DECK + 0.05), 0.22, 0.14, color=(58, 48, 40), mat=WOOD)
    # Bent.
    u = -HALF + 2.1
    for v in (-2.42, 2.42):
        g = S.ground(F(u, v))
        b.beam(P(u, v, min(g, STREET) - 0.6), P(u, v, STREET + 0.25), 0.9, 0.9, up=(1, 0, 0), **WALL)
        for o in (-0.22, 0.22):
            b.beam(P(u + o, v, STREET + 0.2), P(u + o, v, UNDER), 0.07, 0.42, up=(1, 0, 0), **IRON)
        b.beam(P(u, v, STREET + 0.2), P(u, v, UNDER), 0.42, 0.05, up=(1, 0, 0), **IRON)
        facing(b, [P(u - 0.5, v, STREET + 0.25), P(u + 0.5, v, STREET + 0.25), P(u + 0.24, v, STREET + 0.9), P(u - 0.24, v, STREET + 0.9)], np.array(P(0, np.sign(v), 0)) - np.array(P(0, 0, 0)), **IRON)
    for a, c in (((-2.3, UNDER - 0.1), (2.3, UNDER - 1.5)), ((2.3, UNDER - 0.1), (-2.3, UNDER - 1.5)), ((-2.3, UNDER - 1.6), (2.3, UNDER - 1.6))):
        b.beam(P(u, *a), P(u, *c), 0.12, 0.1, **IRON)
    # Abutments: walls along the pavement that step down with the bank on both sides of the deck.
    for s in (-1, 1):
        a, c = (F(-HALF, 7.6), F(-HALF, -8.4)) if s < 0 else (F(HALF, -8.4), F(HALF, 7.6))
        f = S.face(a, c, STREET)
        if (np.asarray(f.o) @ (np.asarray(F(0, 0)) - np.asarray(F(s * HALF, 0)))) < 0:
            f = S.face(c, a, STREET)
        W = f.L
        steps = [(0, 1.7), (0.9, 2.2), (1.7, 2.8), (2.4, 3.4), (3.1, 4.0), (3.8, 4.55)]
        pts = [(0, -2.0), (W, -2.0)]
        for (x0, h0), (x1, h1) in zip(steps[:-1], steps[1:]):
            pts += [(W - x0, h0), (W - x1, h0)]
        pts += [(W - 3.8, 4.55), (3.8, 4.55)]
        for (x1, h1), (x0, h0) in zip(steps[:0:-1], steps[-2::-1]):
            pts += [(x1, h0), (x0, h0)]
        g = poly(pts).buffer(0)
        hole = shapely.box(W / 2 - 3.1, UNDER - STREET - 0.05, W / 2 + 3.1, 9)
        f.sheet(g.difference(hole), 0.0, -0.9, **WALL)
        f.sheet(g.difference(hole).intersection(shapely.box(3.2, 3.9, W - 3.2, 4.2)), 0.12, 0.0, **WALL)
        f.blocks([(W / 2 - 3.1, W / 2 + 3.1, UNDER - STREET - 0.4, UNDER - STREET - 0.05)], 0.15, -1.6, **WALL)
        back = S.face(tuple(f.plan(W / 2 + 3.1, -1.6)), tuple(f.plan(W / 2 - 3.1, -1.6)), STREET)
        f.wall(W / 2 - 3.1, W / 2 + 3.1, UNDER - STREET - 0.1, DECK - STREET, -1.6, **WALL)


def build(S):
    F = S.frame(6305.05, -2262.15, 6.8)
    S.on(STREET)
    bridge(S, F)
    north = S.face(F(12.1, 2.95), F(-12.1, 2.95), BASE)
    south = S.face(F(-12.1, -2.95), F(12.1, -2.95), BASE)
    for f, row in ((north, (gabled, shops, gazebo, bungalow, victorian, cottage)), (south, (foursquare, porch, mission, shotgun, church, dormered))):
        x = 0.1
        for house in row:
            x += house(f, x) + 0.27
    S.place("cooper-young-trestle", "Cooper-Young Trestle Art", "Railway bridge that has carried twelve steel house fronts by Jill Turman since 8 October 2000, modelled on houses and shops of the quarter. Their windows glow at night since 2007.",
            [F(-13, -3.4), F(13, -3.4), F(13, 3.4), F(-13, 3.4)], UNDER, Z(98.0), clear=False)
