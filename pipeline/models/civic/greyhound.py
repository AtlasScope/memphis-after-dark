"""Dixie Greyhound's garage and offices of 1937 on North Main Street, and the older bus barn behind them.

Front and north side are measured in the photographs of the National Register nomination (03001193, about 2003), with the
camera solved and scaled on the lidar roof. The south side mirrors the north, the low rear walls follow the photographs
loosely. A conversion to flats had not begun by the end of 2026, so every window stays dark. Zero is 67.8 m above sea level.
"""
from town import *

YELLOW, DARK, CAST, COPING = (204, 182, 138), (92, 64, 56), (190, 184, 168), (150, 150, 146)
BRICKS, PIER, STONEWORK = dict(color=YELLOW, mat=BRICK), dict(color=DARK, mat=BRICK), dict(color=CAST, mat=CONCRETE)
G = 1.1
UPPER, LOWER = (6.62, 9.13), (2.48, 4.72)
DOG = [(0.0, 0.40), (0.13, 0.43), (0.25, 0.50), (0.33, 0.62), (0.45, 0.72), (0.60, 0.73), (0.70, 0.70), (0.80, 0.78), (0.86, 0.86), (0.90, 0.84), (1.0, 0.74), (0.98, 0.70), (0.88, 0.70), (0.80, 0.58),
       (0.76, 0.48), (0.84, 0.36), (0.93, 0.24), (0.98, 0.16), (0.93, 0.15), (0.78, 0.30), (0.68, 0.40), (0.60, 0.42), (0.50, 0.50), (0.40, 0.48), (0.30, 0.36), (0.18, 0.28), (0.04, 0.24), (0.03, 0.28), (0.16, 0.36), (0.22, 0.42), (0.12, 0.38)]


def framed(m, f, a, c, s0, s1, lights, part, lo, piers_=0.95):
    """Windows over windows in one frame of cast concrete, a dark brick pier on either side. s0, s1: the frame."""
    n = len(lights)
    P = lambda s: tuple(np.asarray(a, float) + axes(a, c)[0] * s)
    k = (s1 - s0 - 0.3) / n
    for y0, y1 in (LOWER, UPPER):
        wall(m, P(s0 + 0.15), P(s1 - 0.15), y0 - 0.1, y1 + 0.1, part=part[0 if y0 < 5 else 1], cols=n, rows=1, **STONEWORK)
    wall(m, P(s0 + 0.15), P(s1 - 0.15), lo, LOWER[0] - 0.1, **STONEWORK)
    wall(m, P(s0 + 0.15), P(s1 - 0.15), LOWER[1] + 0.1, UPPER[0] - 0.1, **STONEWORK)
    ribs(m, a, c, [s0 + 0.15 + k * i for i in range(n + 1)], lo, 9.3, 0.34, 0.1, **STONEWORK)
    rails(m, P(s0), P(s1), [9.3], 0.26, 0.14, **STONEWORK)
    rails(f, P(s0 + 0.2), P(s1 - 0.2), [UPPER[0] - 0.16, LOWER[0] - 0.16], 0.12, 0.14, **STONEWORK)
    for s in (s0 - piers_ / 2, s1 + piers_ / 2):
        ribs(m, a, c, [s], lo, 9.65, piers_, 0.07, **PIER)


def squares(f, a, c, spots, ys=(7.33, 8.1)):
    """Little squares of dark brick in two rows, the pattern of the whole front."""
    ribs_ = [(s, y) for s in spots for y in ys]
    for s, y in ribs_:
        ribs(f, a, c, [s], y, y + 0.48, 0.48, 0.025, foot=True, **PIER)


def wing(m, f, v0, v1, north):
    """One of the two office wings beside the garage doors. north: whether the open side of the wing is the north one."""
    ring = rect(20.6, v0, 46.0, v1)
    a, c = side(ring, 1)
    n = axes(a, c)[2]
    far = (lambda s: n - s) if north else (lambda s: s)
    pane = [m.glazing(1.75, h + 0.2, 1.3, h, lift=0.0, recess=0.14, mull=(0.3, h / 5), bar=0.04, frame=(170, 172, 166), use=OFFICE, blinds=0.5, level=0.0) for h in (2.24, 2.51)]
    wall(m, a, c, FOOT, 11.35, **BRICKS)
    out = lambda d: ((a[0] + d, a[1]), (c[0] + d, c[1]))
    s0, s1 = sorted((far(3.04), far(8.59)))
    framed(m, f, *out(0.05), s0, s1, (1, 2, 3), pane, G)
    # Dark wainscot at the corner, squares high up, the enamel sign with the running dog.
    w0, w1 = sorted((far(0.0), far(2.1)))
    ribs(m, a, c, [(w0 + w1) / 2], G, 3.58, 2.1, 0.06, **PIER)
    squares(f, a, c, [far(s) for s in (0.4, 1.03, 1.66, 9.95, 10.55, 11.15)])
    at, right = on_wall(a, c, far(5.8) - 1.4, 9.75, 0.0)
    sheet(m, Polygon([(0, 0), (2.8, 0), (2.8, 1.12), (0, 1.12)]), at, right, (0, 1, 0), front=0.1, back=0.0, color=(214, 214, 208), mat=PAINT)
    sheet(f, Polygon([(0.07, 0.07), (2.73, 0.07), (2.73, 1.05), (0.07, 1.05)]), at, right, (0, 1, 0), front=0.115, color=(34, 52, 92), mat=PAINT)
    sheet(f, Polygon([(0.38 + 2.0 * x, 0.02 + 1.08 * y) for x, y in DOG]).buffer(0.0), at, right, (0, 1, 0), front=0.13, color=(228, 228, 222), mat=PAINT)
    d = far(10.4)
    ribs(f, a, c, [d], G, 3.35, 1.2, 0.04, color=(196, 198, 196), mat=METAL)
    ribs(f, a, c, [d], G + 0.12, 3.2, 0.95, 0.06, color=(30, 34, 40), mat=GLASS)
    # The open side, four pairs of windows on 6.05 m.
    p, q = side(ring, 2 if north else 0)
    k = axes(p, q)[2]
    wall(m, p, q, FOOT, 11.35, **BRICKS)
    o = axes(p, q)[1] * 0.05
    p1, q1 = tuple(np.asarray(p) + o), tuple(np.asarray(q) + o)
    for i in range(4):
        s = 3.3 + 6.05 * i if north else k - 3.3 - 6.05 * i
        framed(m, f, p1, q1, s - 1.45, s + 1.45, (1, 2), pane, G - 0.4, piers_=0.8)
        if i:
            squares(f, p, q, [s + (-3.03 if north else 3.03) + d for d in (-0.3, 0.3)])
    # Inner side above the garage porch, and the wall over the low rear roof.
    p, q = side(ring, 0 if north else 2)
    wall(m, p, q, 5.0, 11.35, **BRICKS)
    wall(m, *side(ring, 3), 5.5, 11.35, **BRICKS)
    corner = ((44.6, v0), (46.0, v0)) if north else ((46.0, v1), (44.6, v1))  # beside the garage doors
    wall(m, *corner, FOOT, 5.0, **BRICKS)
    small = m.glazing(1.9, 2.71, 1.1, 2.5, lift=0.0, recess=0.14, mull=(0.28, 0.5), bar=0.04, frame=(170, 172, 166), use=OFFICE, level=0.0)
    mid = (axes(p, q)[2] - 2.2) if north else 2.2
    P = lambda s: tuple(np.asarray(p, float) + axes(p, q)[0] * s + axes(p, q)[1] * 0.03)
    wall(m, P(mid - 0.95), P(mid + 0.95), 6.5, 9.2, part=small, cols=1, rows=1, **BRICKS)
    ribs(m, p, q, [mid - 1.2, mid + 1.2], 6.2, 9.5, 0.7, 0.06, **PIER)
    roof(m, ring, 10.35, parapet=1.0, color=MEMBRANE, wall_color=YELLOW, mat=BRICK, coping=COPING)


def front(m, f):
    """The middle: three garage doors under a flat porch, a taller wall set back above them."""
    a, c = (41.5, -8.3), (41.5, 7.1)
    n = axes(a, c)[2]
    pair_ = m.glazing(3.85, 2.45, 2.3, 2.15, lift=0.0, recess=0.14, mull=(0.575, 0.72), bar=0.045, frame=(170, 172, 166), use=OFFICE, level=0.0)
    wall(m, a, c, 5.5, 6.9, **BRICKS)
    wall(m, a, c, 6.9, 9.35, part=pair_, cols=4, rows=1, **BRICKS)
    wall(m, a, c, 9.35, 13.65, **BRICKS)
    ribs(f, a, c, [(k + 0.5) * n / 4 for k in range(4)], 6.9, 9.3, 0.3, 0.05, **STONEWORK)
    blk(m, 41.15, 41.5, -8.3 + 4.6, -8.3 + 10.8, 13.4, 14.1, **BRICKS)
    ribs(f, a, c, [4.9 + 0.8 * k for k in range(8)], 13.4, 13.9, 0.5, 0.03, foot=True, **PIER)
    squares(f, a, c, [0.45, 1.05, n - 1.05, n - 0.45], ys=(11.9, 12.7))
    wall(m, (41.15, 7.1), (41.15, -8.3), 10.2, 13.65, ao=0.8, **BRICKS)
    for p, q in (((41.5, 7.1), (41.15, 7.1)), ((41.15, -8.3), (41.5, -8.3))):
        wall(m, p, q, 11.3, 13.65, **BRICKS)
    m.flat([up((41.5, -8.3), 13.65), up((41.5, 7.1), 13.65), up((41.15, 7.1), 13.65), up((41.15, -8.3), 13.65)], [(0, 1, 2, 3)], color=COPING, mat=METAL)
    lid(m, rect(27.2, -8.3, 41.2, 7.1), 10.3, color=MEMBRANE, mat=MATTE, ao=0.92)
    wall(m, (27.2, 7.1), (27.2, -8.3), 5.5, 10.3, **BRICKS)
    # The porch: panelled fascia on steel posts, roller doors deep inside.
    blk(m, 41.4, 46.0, -8.3, 7.1, 5.0, 6.15, skip="", color=(186, 178, 158), mat=CORRUGATED)
    p, q = (46.0, -8.3), (46.0, 7.1)
    for s0, s1 in ((0.0, 1.25), (13.55, 15.4)):
        P = lambda s: tuple(np.asarray(p, float) + axes(p, q)[0] * s)
        wall(m, P(s0), P(s1), FOOT, 5.0, color=(192, 186, 170), mat=PAINT)
    ribs(m, p, q, [1.35, 5.2, 9.2, 13.45], G - 0.4, 5.0, 0.3, 0.06, back=0.25, color=(96, 92, 86), mat=PAINT)
    door = m.glazing(3.9, 3.4, 3.5, 3.3, lift=0.0, recess=0.06, mull=(0, 0.3), bar=0.02, frame=(150, 148, 142), glass=(156, 154, 148), use=WAREHOUSE, level=0.0)
    wall(m, (44.6, -8.3), (44.6, 7.1), FOOT, G, **STONEWORK)
    wall(m, (44.6, -8.3), (44.6, 7.1), G, 5.0, part=door, cols=4, rows=1, color=(150, 146, 136), mat=PAINT)


def hall(m, f):
    """The low garage behind: boarded steel windows, a raised roof with a strip of skylights."""
    ring = rect(-46.0, -19.0, 20.6, 19.1)
    win = m.glazing(4.4, 2.6, 2.7, 1.9, lift=0.0, recess=0.14, mull=(0.54, 0.475), bar=0.04, frame=(96, 94, 88), glass=(40, 40, 42), use=WAREHOUSE, blinds=0.0, level=0.0)
    for i in (0, 2, 3):
        a, c = side(ring, i)
        k = 15 if i != 3 else 8
        wall(m, a, c, FOOT, 1.9, **BRICKS)
        wall(m, a, c, 1.9, 4.5, part=win, cols=k, rows=1, **BRICKS)
        wall(m, a, c, 4.5, 6.85, **BRICKS)
        rails(f, a, c, [6.6], 0.25, 0.06, color=COPING, mat=METAL)
    wall(m, (20.6, -8.0), (20.6, 7.0), 5.0, 6.85, **BRICKS)
    wall(m, (20.6, 18.9), (20.6, 19.1), FOOT, 6.85, **BRICKS)  # hall and wings are not quite in line
    wall(m, (20.6, -19.0), (20.6, -19.3), FOOT, 5.5, **BRICKS)
    roof(m, ring, 6.1, parapet=0.75, color=MEMBRANE, wall_color=YELLOW, mat=BRICK, coping=COPING)
    lid(m, rect(20.3, -8.3, 27.4, 7.1), 6.15, color=MEMBRANE, mat=MATTE, ao=0.8)
    base, top = [(-32.0, -8.0), (15.0, -8.0), (15.0, 18.0), (-32.0, 18.0)], [(-25.0, -3.2), (9.0, -3.2), (9.0, 11.4), (-25.0, 11.4)]
    for i in range(4):
        j = (i + 1) % 4
        m.flat([up(base[i], 6.1), up(base[j], 6.1), up(top[j], 8.55), up(top[i], 8.55)], [(0, 1, 2, 3)], color=MEMBRANE, mat=MATTE)
    lid(m, top, 8.55, color=MEMBRANE, mat=MATTE)
    skylight(m, -24.6, 8.6, -0.4, 1.5, 8.6, 9.6, (120, 126, 132))
    ribs(f, (-24.6, -1.9), (8.6, -1.9), grid(0.4, 32.8, 14), 8.5, 9.05, 0.08, 0.02, color=(130, 130, 126), mat=METAL)
    for u0, v0 in ((-43.0, 5.2), (-43.0, -5.8), (-40.4, 13.6)):
        blk(m, u0, u0 + 5.6, v0, v0 + 1.4, 6.0, 6.9, color=(120, 84, 78), mat=METAL)
    equipment_on(m, [(38.0, 12.4, 1.8, 1.4, 1.0), (30.0, -14.0, 2.2, 1.5, 1.1), (36.0, -1.2, 2.4, 1.6, 1.1)], 10.3)


def skylight(m, u0, u1, v, half, y0, y1, color):
    """A ridge of glass along u, closed at both ends."""
    P = [up(p, y) for p, y in (((u0, v - half), y0), ((u1, v - half), y0), ((u1, v + half), y0), ((u0, v + half), y0), ((u0, v), y1), ((u1, v), y1))]
    m.flat(P, [(0, 1, 5, 4), (2, 3, 4, 5), (1, 2, 5), (3, 0, 4)], color=color, mat=GLASS)


def barn(m, f):
    """The bus barn at Front Street and Sycamore Avenue: two rows of large boarded windows in brown brick.

    Its east wall shows in the aerial of 2025 as one pale face without windows, with a small gable that the lidar has too.
    """
    x0, x1, v0, v1 = -52.4, 1.0, -77.6, -39.3
    brown, base = dict(color=(150, 116, 92), mat=BRICK), 0.6
    ring = rect(x0, v0, x1, v1)
    board = [m.glazing(5.3, h + 0.4, 2.7, h, lift=0.0, recess=0.12, mull=(0.9, h / 4), bar=0.04, frame=(74, 70, 66), glass=(46, 44, 42), use=WAREHOUSE, blinds=0.0, level=0.0) for h in (2.3, 1.95)]
    for i, k in ((0, 10), (2, 10), (3, 7)):
        a, c = side(ring, i)
        n = axes(a, c)[2]
        wall(m, a, c, FOOT, base + 1.3, **brown)
        wall(m, a, c, base + 1.3, base + 4.0, part=board[0], cols=k, rows=1, **brown)
        wall(m, a, c, base + 4.0, base + 5.8, **brown)
        wall(m, a, c, base + 5.8, base + 8.15, part=board[1], cols=k, rows=1, **brown)
        wall(m, a, c, base + 8.15, 10.1, **brown)
        at = [(j + 0.5) * n / k for j in range(k)]
        ribs(f, a, c, at, base + 1.35, base + 1.5, 2.95, 0.08, foot=True, color=(176, 160, 136), mat=STONE)
        ribs(f, a, c, at, base + 5.83, base + 5.98, 2.95, 0.08, foot=True, color=(176, 160, 136), mat=STONE)
        rails(f, a, c, [9.85], 0.25, 0.06, color=COPING, mat=METAL)
        if i == 3:  # the way in for the buses, fourth from the north
            ribs(m, a, c, [at[3]], base - 0.4, base + 3.7, 3.5, 0.08, color=(206, 204, 198), mat=CORRUGATED)
    a, c = side(ring, 1)
    peak = Polygon([(0, FOOT), (v1 - v0, FOOT), (v1 - v0, 10.1), (9.5, 10.1), (5.5, 12.2), (1.6, 10.1), (0, 10.1)])
    q, right = on_wall(a, c, 0, 0)
    sheet(m, peak, q, right, (0, 1, 0), 0.0, -0.3, color=(204, 180, 146), mat=MATTE)
    behind(m, a, c, peak, 0.3, 9.2, color=(190, 166, 134), mat=MATTE)
    roof(m, ring, 9.25, parapet=0.85, color=(118, 116, 120), wall_color=brown["color"], mat=BRICK, coping=COPING)
    # A long skylight on the ridge, and two broad ventilators near the corner at Front Street.
    skylight(m, -38.6, -12.0, -58.5, 1.2, 9.2, 10.45, (74, 84, 96))
    for u in (-46.2, -43.2):
        m.lathe([(0.55, 9.2), (0.55, 11.2), (1.35, 11.45), (1.2, 11.75), (0.0, 12.05)], center=(u, 0, 41.2), sides=14, color=(96, 94, 92), mat=METAL)


def build(m, f):
    wing(m, f, 7.1, 18.9, True)
    wing(m, f, -19.3, -8.3, False)
    front(m, f)
    hall(m, f)
    barn(m, f)
    return dict(places={"greyhound": ([(-46.0, -19.3), (46.0, -19.3), (46.0, 19.1), (-46.0, 19.1)], 13.7), "greyhound-barn": (rect(-52.4, -77.6, 1.0, -39.3), 10.2)})
