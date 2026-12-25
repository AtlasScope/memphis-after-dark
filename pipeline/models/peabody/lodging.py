"""The hotels round the Peabody and the arena: Holiday Inn, Canopy, DoubleTree, Hilton Garden Inn, Hampton Inn, Westin.

Plans and heights: 2017 lidar, for the two younger hotels the lean and the shadow of their roofs in the June 2025 aerial.
Bays, storeys and colours: photographs. Company marks are redrawn plainly in open typefaces, only so that the houses can
be told apart.
"""
from kit import *
from offices import INK, sheer, shopfront

STUCCO = {"mat": CONCRETE}
IVORY = (222, 212, 184)


def low_box(S, ring, y, color, roof_color=(188, 186, 180), parapet=0.6, mat=CONCRETE, foot=FOOT, d=None):
    """Plain block with a parapet, for podiums and back parts."""
    b = d or S.b
    for f in S.faces(ring):
        f.plane(foot, y + parapet, b=b, color=color, mat=mat)
    return roof(b, rect(*ring) if np.ndim(ring) == 1 else ring, y, parapet, color=roof_color, wall=color, mat=mat, coping=color)


def globe(d, p, r=0.12, light=6.0, color=(255, 226, 180)):
    d.lathe([(0.0, -r), (r * 0.87, -r * 0.5), (r, 0), (r * 0.87, r * 0.5), (0.0, r)], center=p, sides=6, color=color, mat=LAMP, light=light)


# Holiday Inn -----------------------------------------------------------------------------------------------------------
def holiday_inn():
    S = Site("holiday_inn")
    b, d = S.b, S.d
    ivory = {"color": IVORY, "mat": BRICK}
    cream = {"color": (230, 222, 200), "mat": CONCRETE}
    U0, V0, U1, V1, base, eaves = -20.8, -19.2, 24.8, 1.4, 8.2, 37.2
    n = 10
    st = (eaves - base) / n
    pane = dict(mull=(1.95, 0), bar=0.05, frame=(214, 206, 184), glass=(30, 34, 40), mirror=0.15, blinds=0.6, use=HOTEL, cool=0.6, recess=0.04)
    for (a, c), seed in ((((U0, V0), (U1, V0)), 0.2), (((U1, V1), (U0, V1)), 0.4)):
        f = S.face(a, c)
        f.grid(base, eaves, 11, n, 0.32, 1.0, 0.45, 0.6, f.n - 0.6, sill=0.95, win=pane | {"seed": seed}, color=(92, 94, 96), lead=0.0)
        f.ribs(np.linspace(0.6, f.n - 0.6, 12), base, eaves, 0.34, 0.12, -0.45, "tb", **cream)
        for s in (0.3, f.n - 0.3):
            f.block(s - 0.3, s + 0.3, base, eaves, 0.12, -0.45, "tb", **cream)
        f.rails([base + st * k + 0.9 for k in range(n)] + [base + st * k + st - 0.12 for k in range(n)], 0.1, 0.06, b=d, **cream)
    # East end: three blank panels, one tiny window a floor in the middle one
    f = S.face((U1, V0), (U1, V1))
    f.cut([box(f.n / 2 - 0.32, base + st * k + 1.0, f.n / 2 + 0.32, base + st * k + 1.9) for k in range(n)], base - 1, eaves, depth=0.2, behind=dict(color=(34, 38, 42), mat=GLASS), **ivory)
    for s in (0.35, f.n * 0.36, f.n * 0.64, f.n - 0.35):
        f.block(s - 0.35, s + 0.35, base - 1, eaves, 0.22, 0.0, "tb", **cream)
    green = (20, 122, 66)
    f.block(1.7, 5.2, 32.8, 36.2, 0.16, 0.0, b=b, color=green, mat=PAINT, light=0.12, prog=WITH_POWER)
    f.text(3.45, 33.6, "H", 1.85, 0.17, b=b, font="kaushan-script", depth=0.04, color=(240, 244, 238), mat=PAINT, light=0.5, prog=WITH_POWER)
    f.text(3.75, 31.5, "Holiday", 0.72, 0.06, b=b, font="kaushan-script", depth=0.1, color=green, mat=PAINT, light=0.16, prog=WITH_POWER)
    f.text(3.75, 30.2, "Inn", 0.72, 0.06, b=b, font="kaushan-script", depth=0.1, color=green, mat=PAINT, light=0.16, prog=WITH_POWER)
    # West end: blank but for a strip of windows at the corner of Union
    f = S.face((U0, V1), (U0, V0))
    f.plane(base - 1, eaves, 0, f.n - 5.2, **ivory)
    f.grid(base, eaves, 1, n, 0.5, 1.0, 0.45, f.n - 5.2, f.n - 0.6, sill=0.95, win=pane | dict(mull=(1.3, 0), seed=0.55), color=(92, 94, 96))
    f.block(f.n - 0.6, f.n, base - 1, eaves, 0.12, -0.45, "tb", **cream)
    # The top floor is wider than the shaft: bronze glass under a thin white slab
    top = rect(U0 - 1.6, V0 - 1.7, U1 + 1.6, V1 + 1.6)
    lid(b, top, eaves, down=True, **cream)
    for i, f in enumerate(S.faces(top)):
        f.plane(eaves, eaves + 0.9, **cream)
        k = max(2, round(f.n / 2.1))
        f.grid(eaves + 0.9, 41.0, k, 1, 0.16, 0.3, 0.3, win=dict(mull=(0, 0), frame=(120, 100, 74), glass=(58, 42, 28), mirror=0.5, blinds=0.1, use=HOTEL, level=0.014, seed=0.6 + 0.06 * i), color=(150, 134, 104), mat=PAINT)
    eave = grow(top, 1.3)
    solid(b, eave, 41.0, 41.55, bottom=True, **cream)
    lid(b, grow(eave, -0.5), 41.58, color=(186, 184, 180))
    solid(b, rect(-1, -17, 15.8, 1.6), 41.5, 45.3, top_kw={"color": (186, 184, 180)}, **ivory)
    solid(b, rect(-6.5, -16.8, -1, -0.2), 41.5, 43.0, top_kw={"color": (70, 72, 74)}, **cream)
    equipment(d, rect(-5.8, -16, -1.4, -1), 43.0, seed=61, density=1.4)
    mast(d, (12, -8), 45.3, 51.5, 0.08)
    # Podium: shop windows, a band of upright fins, the arched door on Union
    pod = [((-22.6, 21), (-22.6, -22.8)), ((-22.6, -22.8), (25.4, -22.8)), ((25.4, -22.8), (25.4, -20.8))]
    fin = {"color": (204, 184, 146), "mat": CONCRETE}
    for i, (a, c) in enumerate(pod):
        f = S.face(a, c)
        f.plane(FOOT, 0.7, color=(176, 158, 126), mat=BRICK)
        if f.n > 5:
            k = max(2, round(f.n / 5.6))
            shopfront(f, 0, f.n, 0.7, 3.7, 2.8, out=-0.6, color=(56, 52, 46), seed=0.7 + 0.1 * i, level=0.03)
            f.ribs(np.linspace(0.45, f.n - 0.45, k + 1), 0.7, 3.7, 0.9, 0.0, -0.6, "tb", **cream)
            for m in range(k):
                s0, s1 = 0.45 + (f.n - 0.9) * m / k + 0.6, 0.45 + (f.n - 0.9) * (m + 1) / k - 0.6
                if not (i == 1 and 29 < (s0 + s1) / 2 < 35):
                    f.awning(s0, s1, 3.6, 1.0, 1.0, True, (24, 70, 56))
        else:
            f.plane(0.7, 3.7, **cream)
        f.block(0, f.n, 3.7, 4.6, 0.15, -0.6, "lr", **cream)
        f.plane(4.6, 7.3, out=-0.35, color=(120, 104, 80))
        f.ribs(np.arange(0.25, f.n, 0.62), 4.6, 7.3, 0.22, 0.0, -0.35, "tb", b=b if f.n > 5 else d, **fin)
        f.block(0, f.n, 7.3, 8.3, 0.2, -0.35, "lr", **cream)
        f.rails([7.75], 0.12, 0.3, 0, f.n, 0.2, b=d, **cream)
    f = S.face(*pod[1])
    f.poly(arched(32, 8.4, 3.4, 6.6, 1.9, 12), 0.9, 0.0, b=b, **cream)
    f.poly(arched(32, 7.6, 3.6, 6.2, 1.7, 12), 1.0, 0.9, b=d, color=(238, 232, 214))
    f.block(27.8, 36.2, 3.3, 3.62, 0.95, 0.0, b=b, **cream)
    f.text(32, 4.55, "Holiday Inn", 0.62, 1.02, font="kaushan-script", depth=0.05, color=green, mat=PAINT, light=0.12, prog=WITH_POWER)
    f.block(27.9, 28.9, FOOT, 3.4, 0.7, 0.0, "tb", **cream)
    f.block(35.1, 36.1, FOOT, 3.4, 0.7, 0.0, "tb", **cream)
    for k, (s, st_) in enumerate(((24.5, ((178, 34, 52), (240, 240, 240))), (29.5, ((196, 30, 44),)), (38.5, ((40, 70, 150), (214, 60, 50), (236, 190, 70))), (42.5, ((26, 80, 66),)))):
        p, q = f.at(s, 5.0, 0.2), f.at(s, 7.6, 2.2)
        d.beam(p, q, 0.06, 0.06, color=(40, 40, 40), mat=PAINT)
        flag(d, (q[0], -q[2]), q[1] - 1.45, 1.5, 0.95, heading=2.2, stripes=st_, canton=(60, 59, 110) if k == 0 else st_[0])
    for s in np.arange(1.2, f.n, 2.8):
        globe(d, f.at(s, 3.5, 0.35), 0.1, 3.0)
    lid(b, [(-22.6, -22.8), (25.4, -22.8), (25.4, 3), (-22.6, 3)], 7.4, color=(178, 172, 160))
    f = S.face((25.4, -20.8), (25.4, 3))
    f.plane(FOOT, 8.0, **ivory)
    lid(b, rect(-22.6, 3, 2, 21), 6.7, color=(150, 142, 128))
    upright(b, rect(-22.2, 3, 2, 20.6), 6.7, 7.9, inward=True, color=IVORY)
    S.face((2, 21), (-22.6, 21)).plane(FOOT, 7.9, **ivory)
    low_box(S, (2, 1.4, 23.6, 21), 9.8, IVORY, (150, 142, 128), 0.6, BRICK)
    low_box(S, (25.4, -18, 30.5, -10), 5.0, (206, 196, 172))
    S.place([(-22.6, -22.8), (25.4, -22.8), (25.4, 1), (23.6, 21), (-22.6, 21)], 42)
    return S


# Canopy ----------------------------------------------------------------------------------------------------------------
def canopy_hilton():
    S = Site("canopy_hilton")
    b, d = S.b, S.d
    metal = {"color": (112, 118, 124), "mat": CORRUGATED}
    brick = {"color": (86, 82, 82), "mat": BRICK}
    black = (24, 25, 27)
    foot, st, top = 4.3, 3.0, 19.3
    pane = dict(frame=black, glass=(28, 40, 40), mirror=0.25, blinds=0.6, use=HOTEL, recess=0.05)
    H = 2.3125
    wide = pane | dict(bay=2.0, storey=H, w=1.96, h=2.28, mull=(0, 0))
    slim = pane | dict(bay=0.8125, storey=H, w=0.79, h=2.28, mull=(0, 0))
    rows = [5.05 + st * k for k in range(4)]

    def brick_part(f, s0, s1, cols, seed):
        w = (s1 - s0) / cols
        holes = [box(s0 + w * (k + 0.5) - 1.0, y, s0 + w * (k + 0.5) + 1.0, y + H) for k in range(cols) for y in rows]
        f.cut(holes, foot, top, s0, s1, depth=0.22, behind=dict(win=wide | {"seed": seed}, color=black), **brick)
        for k in range(cols):
            for y in rows:  # dark side panel and a thin box frame round window and panel
                m = s0 + w * (k + 0.5)
                f.block(m - 1.35, m - 1.0, y, y + H, 0.05, 0.0, b=d, color=(44, 44, 46), mat=PAINT)
                f.frame_(m - 0.17, y, y + H, 2.36, 0.06, 0.12, color=black, mat=PAINT)

    def metal_part(f, s0, s1, at, seed):
        big = at[0] if len(at) == 3 else None
        f.cut([box(s - 0.40625, y, s + 0.40625, y + H) for s in at if s != big for y in rows], foot, top + 0.3, s0, s1, 0.12, depth=0.2, behind=dict(win=slim | {"seed": seed}, color=black), **metal)
        for y in rows:
            f.block(big - 0.95, big + 0.95, y, y + H, 0.16, 0.12, b=b, color=black, mat=PAINT)
            f.plane(y + 0.06, y + H - 0.06, big - 0.88, big + 0.88, 0.17, win=wide | {"seed": seed + 0.03}, cols=1, rows=1, cell=(3, int(y)), color=black)
        f.returns(foot, top + 0.3, 0.12, s0, s1, **metal)
        for s in at:
            for y in rows:
                f.frame_(s, y, y + H, 0.82, 0.06, 0.2, color=black, mat=PAINT)

    E, W, N, Z = 22.3, -23.0, 22.0, -22.0
    f = S.face((E, Z), (E, N))
    metal_part(f, 0, 10.2, [2.4, 6.7, 8.8], 0.2)
    brick_part(f, 10.2, 35.0, 6, 0.3)
    f.plane(foot, top, 35.0, f.n, **brick)
    f.text(6.6, 17.45, "canopy", 1.0, 0.2, b=b, font="damion", depth=0.12, color=(214, 58, 44), mat=PAINT, light=0.5, prog=WITH_POWER)
    f = S.face((W, Z), (E, Z))
    brick_part(f, 0, 34.0, 8, 0.4)
    metal_part(f, 34.0, f.n, [42.4, 36.0, 38.6], 0.45)
    f = S.face((W, N), (W, Z))
    brick_part(f, 0, f.n, 10, 0.5)
    f = S.face((E, N), (W, N))
    brick_part(f, 4, f.n, 9, 0.55)
    f.plane(foot, top, 0, 4, **brick)
    ring = rect(W, Z, E, N)
    # Ground floor set back under the wings: glass, a timber front, pale blocks at the north end
    for i, f in enumerate(S.faces(ring)):
        f.block(0, f.n, foot - 0.35, foot, 0.0, -1.0, "lrt", color=(40, 42, 44), mat=PAINT)
        f.plane(FOOT, 0.4, out=-0.4, color=(120, 118, 114), mat=STONE)
        if i == 1:
            shopfront(f, 0, 21, 0.2, foot - 0.3, 3.0, out=-0.9, seed=0.6, level=0.03)
            f.block(21, 27.5, FOOT, foot - 0.1, 0.05, -0.9, "b", color=(120, 58, 34), mat=WOOD)
            f.disc(24.2, 2.2, 0.8, 0.12, 14, color=(40, 26, 20))
            f.block(27.5, f.n, FOOT, foot, 0.0, -0.9, "b", color=(176, 170, 160), mat=STONE)
        elif i == 0:
            shopfront(f, 0, f.n, 0.2, foot - 0.3, 3.0, out=-0.9, seed=0.65, level=0.03)
        else:
            f.plane(FOOT, foot, **brick)
    for s in np.arange(1.0, 21, 5.0):
        b.box(up(S.face((E, Z), (E, N)).p(s, -0.35), 1.6), (0.35, 5.4, 0.35), skip=("+y", "-y"), color=black, mat=PAINT)
    roof(b, ring, 18.7, 0.6, color=(206, 206, 204), wall=brick["color"], mat=BRICK, coping=(70, 72, 74))
    well = rect(-5, -11, 4, 10)
    lid(b, well, 18.72, color=(60, 62, 64))
    solid(b, rect(-4, 10, 1.5, 20), 18.7, 21.2, color=(150, 152, 152), mat=PAINT)
    equipment(d, rect(6, -18, 20, 18), 18.7, seed=71, density=1.1, big=False)
    equipment(d, rect(-21, -18, -7, 18), 18.7, seed=72, density=1.1, big=False)
    S.place(ring, 20)
    return S


# DoubleTree ------------------------------------------------------------------------------------------------------------
def doubletree():
    S = Site("doubletree")
    b, d = S.b, S.d
    brick = {"color": (98, 70, 58), "mat": BRICK}
    cream = {"color": (216, 206, 184), "mat": STONE}
    sash = dict(bay=1.09375, storey=2.0, w=1.07, h=1.96, mull=(0, 0.98), frame=(210, 204, 190), glass=(40, 52, 58), blinds=0.6, use=HOTEL, recess=0.05)
    first, st = 9.2, 3.4
    old = ccw([(-19, 0), (-8, 0), (4.2, 47), (3.9, 52), (0.6, 56.2), (-4.4, 56.6), (-8.4, 53.4)])
    for i, f in enumerate(S.faces(old)):
        n = max(1, round(f.n / 4.2))
        street = f.n < 8 or abs(f.t[1]) > 0.9 and f.o[0] < 0
        at = spread(0.8, f.n - 0.8, n, ends=False)
        pair = street or f.n < 8
        holes, tops = [], []
        for s in at:
            for k in range(6):
                y = first + 0.9 + st * k
                for e in (-1.12, 0, 1.12) if f.n < 8 else (-0.6, 0.6) if pair else (0,):
                    holes.append(box(s + e - 0.547, y, s + e + 0.547, y + 2.0))
        f.cut(holes, first, 33.4, depth=0.25, behind=dict(win=sash | {"seed": 0.2 + 0.05 * i}, color=(210, 204, 190)), **brick)
        w = 1.75 if f.n < 8 else 1.25 if pair else 0.65
        for s in at:
            for k in range(6):
                y = first + 0.9 + st * k
                f.block(s - w, s + w, y - 0.2, y, 0.12, b=d, **cream)
                f.block(s - w, s + w, y + 2.0, y + 2.3, 0.06, b=d, **cream)
            f.disc(s, first + st * 6 + 1.75, 0.62, 0.02, 12, **cream)  # round windows of the attic
            f.disc(s, first + st * 6 + 1.75, 0.42, 0.05, 12, color=(36, 40, 44), mat=GLASS)
        # Two storeys of pale stone, shopfronts below
        f.cut([box(s + e - 0.547, 5.7, s + e + 0.547, 7.8) for s in at for e in ((-0.6, 0.6) if pair else (0,))], 4.5, first, depth=0.3, behind=dict(win=sash | dict(storey=2.09375, h=2.05, seed=0.5), color=(90, 60, 50)), **cream)
        f.rails([first - 0.5], 0.5, 0.35, **cream)
        f.rails([4.5], 0.35, 0.2, **cream)
        f.plane(FOOT, 0.5, **cream)
        f.cut([box(s - min(1.7, f.n / n / 2 - 0.45), 0.5, s + min(1.7, f.n / n / 2 - 0.45), 4.0) for s in at], 0.5, 4.5, depth=0.45, behind=dict(win=dict(bay=1.75, storey=3.5, w=1.7, h=3.4, mull=(0, 2.5), frame=(60, 52, 46), glass=(28, 32, 34), use=SHOP, shop=True, level=0.02, seed=0.55), color=(60, 52, 46)), **cream)
        f.moulding([(0, 0), (0.2, 0.05), (0.35, 0.25), (0.35, 0.45), (0, 0.5)], 33.0, **brick)
        if 3 < f.n < 6.5 and f.o[1] > 0.4:  # carved pediment over the corner
            m = f.n / 2
            f.block(m - 1.7, m + 1.7, first + st * 5 + 0.3, first + st * 5 + 0.75, 0.4, b=b, **cream)
            f.poly(Polygon([(m - 1.7, 31.1), (m + 1.7, 31.1), (m, 32.4)]), 0.35, 0.0, b=b, **cream)
            f.disc(m, 32.6, 0.5, 0.45, 8, **cream)
            f.ribs([m - 1.45, m + 1.45], first + st * 5 + 0.75, 31.1, 0.35, 0.25, b=d, **cream)
    roof(b, old, 32.6, 0.9, color=(196, 194, 190), wall=brick["color"], mat=BRICK, coping=cream["color"])
    # Tower of 1985: tan, a brown cap, narrow windows one above the other
    tan = {"color": (186, 160, 124), "mat": CONCRETE}
    cap = {"color": (98, 74, 60), "mat": CONCRETE}
    slot = dict(bay=1.6875, storey=1.6875, w=1.65, h=1.64, mull=(0.84, 0), frame=(70, 58, 50), glass=(30, 34, 38), blinds=0.6, use=HOTEL, recess=0.05)
    plan = [(-5, -8), (22.2, -8.6), (22.2, 41), (4.5, 43.5), (-1.5, 21), (-7.5, 0)]
    plan = ccw(plan)
    for i, f in enumerate(S.faces(plan)):
        n = {True: 13, False: 1}[f.n > 40]
        west = f.o[0] < -0.5
        at = spread(1.5, f.n - 1.5, n, ends=False) if f.n > 40 else [f.n - 4.2] if f.o[1] > 0.5 else []
        lo = 7.6 if not west else 28
        holes = [box(s - 0.84, 8.9 + 2.95 * k, s + 0.84, 8.9 + 1.6875 + 2.95 * k) for s in at for k in range(9)]
        f.cut(holes, lo, 36.0, depth=0.2, behind=dict(win=slot | {"seed": 0.6 + 0.05 * i}, color=(70, 58, 50)), **tan)
        for s in at:
            for k in range(9):
                f.block(s - 0.5, s + 0.5, 8.45 + 2.95 * k, 8.7 + 2.95 * k, 0.05, b=d, color=(90, 78, 66))
        south = f.o[1] < -0.9
        f.plane(36.0, 40.0, **(tan if south else cap))
        if not south:
            f.rails([35.9], 0.18, 0.1, **cap)
    roof(b, plan, 39.1, 0.9, color=(172, 168, 162), wall=cap["color"], coping=cap["color"])
    hall = rect(-2, 15, 11, 31)
    lid(b, hall, 39.12, color=(50, 54, 58))
    for k in range(5):
        b.box((4.5, 39.4, -(17 + 3 * k)), (12.6, 0.5, 2.2), skip=("-y",), color=(150, 172, 178), mat=GLASS)
    solid(b, rect(-5, 7, 9, 15), 39.1, 41.6, top_kw={"color": (180, 176, 170)}, **cap)
    equipment(d, rect(12, -5, 21, 38), 39.1, seed=81, density=0.9)
    # Mark on the south wall, seen from Handy Park
    f = S.face((-5, -8), (22.2, -8.6))
    white = {"color": (240, 240, 236), "mat": PAINT, "light": 0.35, "prog": WITH_POWER}
    m, y = 19.6, 35.3
    f.poly(shapely.Point(m, y).buffer(2.15, quad_segs=8).difference(shapely.Point(m, y).buffer(1.75, quad_segs=8)), 0.12, 0.0, b=b, **white)
    f.poly(shapely.union_all([box(m - 0.17, y - 1.85, m + 0.17, y), *[shapely.Point(m + a, y + c).buffer(0.6, quad_segs=3) for a, c in ((-0.6, 0.15), (0.6, 0.15), (0, 0.8))]]), 0.12, 0.0, b=b, **white)
    f.text(m, 31.6, "DOUBLETREE", 1.0, 0.06, b=b, font="cinzel", weight=700, depth=0.08, **white)
    f.text(m, 30.6, "BY HILTON", 0.55, 0.06, b=b, font="cinzel", weight=700, depth=0.06, **white)
    # Drive-in under a deep canopy on Union
    can = rect(4.4, 42, 19.4, 55.4)
    solid(b, can, 5.0, 7.4, bottom=True, top_kw={"color": (112, 96, 78)}, **cream)
    lid(b, grow(can, -0.8), 4.97, down=True, color=(236, 222, 190), light=0.06, ao=1.0)
    for u in (5.4, 18.4):
        for v in (43.2, 54.2):
            b.box((u, 2.2, -v), (1.0, 5.8, 1.0), skip=("+y", "-y"), **cream)
    f = S.face((19.4, 55.4), (4.4, 55.4))
    f.text(7.5, 5.85, "DOUBLETREE BY HILTON", 0.5, 0.05, font="cinzel", weight=700, depth=0.05, color=(58, 50, 44), mat=PAINT)
    f.rails([5.0, 7.0], 0.4, 0.18, b=d, **cream)
    # Ballroom and garage wing towards Peabody Place
    low_box(S, [(-20.5, -5.5), (-22.5, -20), (-8, -22), (-9.5, -38), (22, -42), (22.2, -8.6), (-5, -8)], 8.2, (178, 156, 124), (206, 204, 198), 0.7)
    for i, f in enumerate(S.faces([(-9.5, -38), (22, -42), (22.2, -8.6), (-5, -8)])):
        if i < 2:
            n = max(1, round(f.n / 6))
            f.ribs(spread(0, f.n, n + 1), 0, 8.0, 0.8, 0.25, **tan)
            for s in spread(0, f.n, n, ends=False):
                f.plane(1.0, 4.2, s - 1.6, s + 1.6, 0.04, b=d, color=(34, 38, 42), mat=GLASS)
    equipment(d, rect(-4, -36, 18, -12), 8.2, seed=82, density=0.8)
    S.place([*old[:2], (-22.5, -20), (-9.5, -38), (22, -42), (22.2, 41), (19.4, 55.4), (4, 55.4), (-4.4, 56.6), (-8.4, 53.4)], 41)
    return S


# Hilton Garden Inn -----------------------------------------------------------------------------------------------------
def garden_inn():
    S = Site("hilton_garden_inn")
    b, d = S.b, S.d
    taupe = {"color": (112, 100, 88), "mat": BRICK}
    white = {"color": (204, 202, 194), "mat": CONCRETE}
    grey = {"color": (108, 112, 118), "mat": CLADDING}
    warm = {"color": (152, 98, 70), "mat": BRICK}
    dark = (38, 40, 42)
    first, st, top = 4.6, 3.06, 23.6
    pane = dict(bay=1.40625, storey=1.8125, w=1.38, h=1.78, mull=(0.7, 0), frame=(226, 224, 216), glass=(40, 50, 58), blinds=0.6, use=HOTEL, recess=0.05)
    big = dict(frame=dark, glass=(34, 48, 60), mirror=0.35, mull=(1.45, 1.4), bar=0.05, blinds=0.5, use=HOTEL, level=0.014)
    u0, u1, v0, v1 = -32.0, 33.0, -10.2, 11.6

    def stretch(f, s0, s1, cols, y1, skins, seed, out=0.0, cornice_=False):
        """One stretch of the long fronts: render in upright strips, one window a room with its grille below."""
        w = (s1 - s0) / cols
        for k in range(cols):
            a = s0 + k * w
            skin = skins[k % len(skins)]
            f.cut([box(a + w / 2 - 0.703, first + 0.75 + st * j, a + w / 2 + 0.703, first + 2.5625 + st * j) for j in range(6)], first, y1, a, a + w, out, depth=0.2, behind=dict(win=pane | {"seed": seed}, color=(226, 224, 216)), **skin)
            for j in range(6):
                f.block(a + w / 2 - 0.7, a + w / 2 + 0.7, first + 0.25 + st * j, first + 0.68 + st * j, out + 0.03, out, b=d, color=(70, 66, 62), mat=CORRUGATED)
        f.plane(0.4, first, s0, s1, out, **white)
        f.ribs([s0 + w * k for k in range(cols + 1)], 0.0, first, 0.7, out + 0.05, out - 0.3, "tb", b=d, **taupe)
        shopfront(f, s0 + 0.4, s1 - 0.4, 0.5, 3.6, 3.0, out=out + 0.04, seed=seed + 0.03, level=0.02)
        f.plane(FOOT, 0.4, s0, s1, out, **taupe)
        if out:
            f.returns(FOOT, y1, out, s0, s1, **taupe)
        if cornice_:
            f.moulding([(0, 0), (0.35, 0.3), (0.35, 0.7), (0.8, 1.0), (0.8, 1.5), (0, 1.6)], y1 - 0.4, s0 - 0.3, s1 + 0.3, **white)
        else:
            f.moulding([(0, 0), (0.25, 0.1), (0.25, 0.5), (0, 0.55)], y1 - 0.4, s0, s1, **white)

    f = S.face((u1, v1), (u0, v1))  # Union Avenue, the corner of B.B. King at its right end
    n = f.n
    stretch(f, 0, 7.6, 2, top, [taupe, white], 0.2)
    stretch(f, 7.6, 22.4, 4, top + 1.6, [taupe, white, white, taupe], 0.25, 0.9, True)
    stretch(f, 22.4, 34.6, 3, top, [taupe, white, taupe], 0.3)
    stretch(f, 34.6, 50.4, 4, top + 1.6, [taupe, white, white, taupe], 0.35, 0.9, True)
    stretch(f, 50.4, n - 11.2, 1, top, [taupe], 0.4)
    # The corner: grey frames, windows from floor to floor
    f.grid(first, 22.9, 2, 6, 0.95, 1.15, 0.35, n - 11.2, n, out=1.3, win=big | {"seed": 0.45}, **grey)
    f.plane(22.9, 27.4, n - 11.2, n, 1.33, **grey)
    f.returns(first, 27.4, 1.33, n - 11.2, n, **grey)
    w = S.face((u0, v1 + 1.33), (u0, v0))
    w.grid(first, 22.9, 1, 6, 0.95, 1.15, 0.35, 0, 5.6, out=0.0, win=big | {"seed": 0.5}, **grey)
    w.plane(22.9, 27.4, 0, 5.6, 0.03, **grey)
    corner = rect(u0, v1 - 4.3, u0 + 11.2, v1 + 1.3)
    roof(b, corner, 26.6, 0.8, color=(190, 190, 188), wall=grey["color"], mat=CLADDING, coping=(120, 124, 130))
    S.face((u0 + 11.2, v1 - 4.3), (u0 + 11.2, v1 + 1.3)).plane(top, 27.4, **grey)
    S.face((u0, v1 - 4.3), (u0 + 11.2, v1 - 4.3)).plane(top, 27.4, **grey)
    sign = {"mat": PAINT, "prog": WITH_POWER}
    for g, m in ((f, n - 5.6), (w, 2.8)):
        o = 1.33 if g is f else 0.03
        if g is f:
            g.text(m + 0.9, 25.1, "Hilton", 0.62, o + 0.04, b=b, font="lora", weight=700, depth=0.1, color=(240, 240, 236), light=0.4, **sign)
            g.text(m + 0.9, 24.0, "Garden Inn", 0.78, o + 0.04, b=b, font="lora", weight=700, depth=0.1, color=(240, 240, 236), light=0.4, **sign)
        c = m - 3.5 if g is f else m
        petals = shapely.union_all([shapely.affinity.rotate(shapely.affinity.scale(shapely.Point(c, 25.1 + 0.62).buffer(1.0, quad_segs=5), 0.42, 0.62), a, origin=(c, 25.1)) for a in (45, 135, 225, 315)])
        g.poly(petals, o + 0.14, o, b=b, color=(216, 54, 78), light=0.3, **sign)
    # Restaurant under a hung canopy at the corner
    for g, s0, s1, o in ((f, n - 11.4, n + 1.8, 1.3), (w, -0.6, 8.0, 0.0)):
        shopfront(g, max(s0, 0), min(s1, g.n), 0.3, 3.7, 2.8, out=o - 0.1, color=(70, 52, 40), seed=0.55, level=0.05)
        g.plane(FOOT, 0.3, max(s0, 0), min(s1, g.n), o, **grey)
        g.plane(3.7, first, max(s0, 0), min(s1, g.n), o, **grey)
        g.block(s0, s1, 3.75, 3.95, o + 2.2, o - 0.1, b=b, color=(124, 126, 128), mat=PAINT)
        for s in np.arange(max(s0, 0) + 1.2, min(s1, g.n), 2.6):
            d.beam(g.at(s, 3.95, o + 2.0), g.at(s, 5.6, o), 0.05, 0.05, color=dark, mat=PAINT)
        g.plane(0.0, 1.0, s0, s1, o + 2.4, b=d, color=(46, 40, 34), mat=LATTICE)
    f.text(n - 9.4, 4.05, "Garden Grille", 0.42, 3.55, font="sacramento", depth=0.04, color=(150, 200, 230), mat=LAMP, light=1.2)
    f.block(27.0, 33.0, 3.5, 3.9, 2.8, 0.0, b=b, color=(96, 64, 48), mat=PAINT)  # hotel door
    lid(d, [f.p(27.2, 0.1), f.p(32.8, 0.1), f.p(32.8, 2.7), f.p(27.2, 2.7)], 3.48, down=True, color=(255, 230, 190), light=0.2, ao=1.0)
    # End walls and the back
    w.plane(FOOT, top - 1.4, 5.6, w.n, **warm)
    w.plane(top - 1.4, top + 0.9, 5.6, w.n, 0.12, **white)
    for j in range(6):
        w.block(8.3, 9.4, first + 0.75 + st * j, first + 2.4 + st * j, 0.03, 0.0, b=d, color=(34, 38, 42), mat=GLASS)
    e = S.face((u1, v0), (u1, v1))
    e.plane(FOOT, top - 1.4, 0, 9.4, **taupe)
    e.plane(FOOT, top - 1.4, 9.4, e.n, **white)
    e.plane(top - 1.4, top + 0.9, 0, e.n, 0.12, **white)
    e.cut([box(9.9, first + 0.8 + st * j, 10.9, first + 2.3 + st * j) for j in range(6)], first, top - 2, 9.42, 11.4, 0.03, depth=0.1, behind=dict(color=(34, 38, 42), mat=GLASS), **white)
    g = S.face((u0, v0), (u1, v0))
    stretch(g, 0, 20, 5, top, [white, taupe], 0.6)
    stretch(g, 20, 45, 6, top, [taupe, white], 0.65, 0.5, True)
    stretch(g, 45, g.n, 5, top, [white, taupe], 0.7)
    solid(b, rect(0, -13, 10, v0), FOOT, 25.6, top_kw={"color": (200, 200, 198)}, **taupe)
    roof(b, rect(u0, v0, u1, v1), top, 0.9, color=(210, 210, 208), wall=white["color"], coping=white["color"])
    equipment(d, rect(-18, -8, 30, 9), top, seed=91, density=1.1)
    mast(d, S.face((u0, v1), (u1, v1)).p(-3.5, 1.5), 0, 10.5, 0.07)
    flag(d, S.face((u0, v1), (u1, v1)).p(-3.5, 1.5), 8.8, 2.1, 1.25)
    S.place(rect(u0, v0, u1, v1 + 1.3), 27)
    return S


# Hampton Inn -----------------------------------------------------------------------------------------------------------
def hampton():
    S = Site("hampton_inn_beale")
    b, d = S.b, S.d
    grey = {"color": (148, 146, 138), "mat": CONCRETE}
    pale = {"color": (208, 206, 194), "mat": CONCRETE}
    brick = {"color": (118, 74, 62), "mat": BRICK}
    first, st, top = 5.4, 2.62, 21.1
    pane = dict(bay=1.5, storey=1.625, w=1.47, h=1.6, mull=(0.75, 0.8), bar=0.05, frame=(222, 222, 214), glass=(40, 48, 56), blinds=0.6, use=HOTEL, recess=0.05)

    def wing(f, plan, seed):
        """plan: letters from left to right, w a window bay of 3.7 m, b a stack of balconies of 5 m, p a corner pavilion."""
        size = {"w": 3.7, "b": 5.0, "p": 7.4}
        k = f.n / sum(size[c] for c in plan)
        s = 0.0
        for c in plan:
            e = s + size[c] * k
            m = (s + e) / 2
            if c == "b":
                f.plane(first, top - 0.6, s, e, -1.7, win=dict(bay=2.5, storey=2.625, w=2.2, h=2.1, mull=(1.1, 0), frame=(222, 222, 214), glass=(36, 42, 48), blinds=0.6, use=HOTEL, recess=0.06, seed=seed + 0.1), cols=2, rows=6, **grey)
                S.face(f.p(s), f.p(s, -1.7)).plane(first, top - 0.6, **grey)
                S.face(f.p(e, -1.7), f.p(e)).plane(first, top - 0.6, **grey)
                f.block(s, e, top - 0.6, top - 0.2, 0.0, -1.7, "lrt", **grey)
                f.plane(top - 0.6, top + 0.8, s, e, -0.4, **grey)
                for j in range(6):
                    y = first + st * j
                    f.block(s, e, y - 0.25, y, 0.25, -1.7, "lr", **pale)
                    f.plane(y + 0.1, y + 1.05, s + 0.05, e - 0.05, 0.2, b=d, color=(206, 204, 194), mat=LATTICE)
                    f.block(s, e, y + 1.02, y + 1.1, 0.24, 0.16, b=d, **pale)
                    if j:
                        globe(d, f.at(m, y - 0.4, -1.4), 0.1, 2.4)
            else:
                at = [m] if c == "w" else [m - 1.7, m + 1.7]
                o = 0.0 if c == "w" else 0.35
                f.cut([box(a - 0.75, first + 0.6 + st * j, a + 0.75, first + 2.225 + st * j) for a in at for j in range(5)], first, top - 2.6, s, e, o, depth=0.2, behind=dict(win=pane | {"seed": seed}, color=(222, 222, 214)), **grey)
                f.cut([box(a - 1.1, top - 2.1, a + 1.1, top - 0.6) for a in at], top - 2.6, top + 0.9, s, e, o, depth=0.2, behind=dict(win=pane | dict(bay=2.1875, storey=1.5, w=2.15, h=1.46, mull=(0.73, 0), seed=seed + 0.05), color=(222, 222, 214)), **pale)
                f.block(s, e, top - 2.75, top - 2.5, o + 0.12, o, b=d, **pale)
                f.block(s - 0.1, e + 0.1, top + 0.45, top + 0.95, o + 0.45, o - 0.2, **pale)
                if o:
                    f.returns(first, top + 0.9, o, s, e, **grey)
            f.plane(FOOT, 0.4, s, e, 0.05, **brick)
            f.cut([box(m - (e - s) * 0.33, 0.4, m + (e - s) * 0.33, 3.7)], 0.4, 4.7, s, e, 0.05, depth=0.4, behind=dict(win=dict(bay=1.25, storey=1.65, w=1.2, h=1.6, frame=(40, 40, 42), glass=(30, 34, 38), use=SHOP, shop=True, level=0.02, seed=seed + 0.15), color=(40, 40, 42)), **brick)
            f.block(s, e, 4.7, first, 0.16, 0.0, "lr", color=(150, 140, 128), mat=STONE)
            s = e

    c, R = np.array([13.0, 9.5]), 11.6
    wing(S.face((5.2, 19), (-30, 19)), "wbwwbp", 0.2)  # Peabody Place, from the drum westwards
    wing(S.face((28.6, -18), (23.0, 3.6)), "pbw", 0.35)  # B.B. King
    wing(S.face((6.5, -18.4), (28.6, -18)), "wwwwww", 0.45)
    back = dict(bay=3.7, storey=st, w=1.5, h=1.6, mull=(0.75, 0.8), frame=(222, 222, 214), glass=(40, 48, 56), blinds=0.6, use=HOTEL, recess=0.15)
    for a, q, sd in (((-30, 19), (-30, 0), 0.55), ((-30, 0), (6.5, 0), 0.6), ((6.5, 0), (6.5, -18.4), 0.65)):
        S.face(a, q).plane(FOOT, first, **brick).plane(first, first + st * 6, win=back | {"seed": sd}, rows=6, **grey).plane(first + st * 6, top + 0.9, **pale)
    ring = Polygon([(-30, 0), (6.5, 0), (6.5, -18.4), (28.6, -18), (23, 3.6), (13, 9.5), (5.2, 19), (-30, 19)])
    lid(b, ring, top - 0.1, color=(166, 170, 174))
    equipment(d, rect(-27, 2, 2, 17), top - 0.1, seed=101, density=1.0)
    equipment(d, rect(9, -15, 24, -2), top - 0.1, seed=102, density=1.0)
    # The drum: brick foot, five tall pilasters with balconies between, loggia, sign ring, wide flat disc
    a0, a1 = -38, 128
    q = arc(c, R, a0, a1, 28)
    for i, (p, r) in enumerate(zip(q, q[1:])):
        f = S.face(p, r)
        f.plane(FOOT, 3.0, **brick)
        f.plane(3.0, 4.7, **brick)
        f.block(0, f.n, 4.7, first, 0.2, 0.0, "lr", color=(150, 140, 128), mat=STONE)
        side = i < 5 or i > 22
        if side:
            f.plane(first, 20.6, **pale)
        else:
            f.plane(first, 20.6, out=-1.5, win=dict(bay=f.n, storey=2.53125, w=f.n * 0.9, h=2.1, mull=(0, 0), frame=(222, 222, 214), glass=(36, 42, 48), blinds=0.5, use=HOTEL, recess=0.05, seed=0.7), cols=1, rows=6, cell=(i, 0), **pale)
            for j in range(6):
                y = first + 2.53 * j
                f.block(0, f.n, y - 0.22, y, 0.0, -1.5, "lr", **pale)
                f.plane(y + 0.1, y + 1.0, 0, f.n, -0.1, b=d, color=(214, 212, 200), mat=LATTICE)
                f.block(0, f.n, y + 0.98, y + 1.05, -0.05, -0.14, "lr", b=d, **pale)
        f.block(0, f.n, 20.3, 21.0, 0.35, -1.5, "lr", **pale)
        f.plane(21.0, 23.0, out=-1.6, color=(66, 70, 74), light=0.004)
        f.plane(22.7, 25.6, out=0.1, light=flood(22.7, 25.8, 0.02, 0.5), **pale)
        f.block(0, f.n, 22.5, 22.8, 0.3, -1.6, "lr", **pale)
        if i % 4 == 1:
            for e in (-0.35, 0.35):
                b.box(up(f.p(e, -0.35), 21.85), (0.3, 1.7, 0.3), yaw=f.yaw, skip=("+y", "-y"), **pale)
    for p, r in ((q[-1], (5.2, 19.0)), ((23.0, 3.6), q[0])):
        S.face(p, r).plane(FOOT, top + 0.9, **grey)
    upright(b, [(-29.6, 0.4), (6.9, 0.4), (6.9, -18.0), (28.1, -17.6), (22.6, 3.4), (13, 9.5), (5.0, 18.6), (-29.6, 18.6)], top - 0.1, top + 0.9, inward=True, **pale)
    for a in np.linspace(-6, 96, 5):  # pilasters
        p = arc(c, R + 0.1, a, a + 1, 1)[0]
        b.box(up(p, (first + 20.4) / 2), (1.0, 20.4 - first, 1.5), yaw=float(np.radians(90 - a)), skip=("+y", "-y"), light=flood(first, 20.4, 0.05, 0.25), **pale)
    b.lathe([(R + 0.1, 25.5), (R + 1.0, 26.0), (R + 1.9, 26.4), (R + 1.9, 26.75), (0.0, 27.0)], center=up(c, 0), sides=44, smooth=False, **pale)
    b.lathe([(R - 1.4, 21.0), (R - 1.4, 25.6)], center=up(c, 0), sides=36, **pale)
    # Script on the ring and on the canopy over the door
    words = "Hampton  Inn & Suites"
    wide = [lettering(ch, "yellowtail", None, 1.0)[1] if ch != " " else 0.42 for ch in words]

    def bent(r, y, cap, mid, target, **kw):
        total, x = sum(wide) * cap, 0.0
        for ch, w_ in zip(words, wide):
            a = mid - np.degrees((total / 2 - x - w_ * cap / 2) / r)
            x += w_ * cap
            if ch != " ":
                p = c + np.array([np.cos(np.radians(a)), np.sin(np.radians(a))]) * r
                right = (-np.sin(np.radians(a)), 0, -np.cos(np.radians(a)))
                target.text(ch, up(p, y), right=right, cap=cap, font="yellowtail", **kw)

    neon = dict(color=(196, 32, 36), mat=PAINT, light=0.9, prog=WITH_LAMPS, depth=0.14, side=(70, 16, 20))
    bent(R + 0.16, 23.55, 1.35, 40, b, **neon)
    for i, (p, r) in enumerate(zip(arc(c, R + 2.3, 4, 78, 10), arc(c, R + 2.3, 4, 78, 10)[1:])):
        f = S.face(p, r)
        f.block(0, f.n, 3.0, 4.35, 0.0, -2.4, "lr", color=(150, 154, 156), mat=PAINT)
        lid(d, [f.p(0, -0.1), f.p(f.n, -0.1), f.p(f.n, -2.3), f.p(0, -2.3)][::-1], 2.98, down=True, color=(255, 232, 196), light=0.25, ao=1.0)
    bent(R + 2.36, 3.35, 0.72, 41, d, **(neon | {"depth": 0.08}))
    for i, (p, r) in enumerate(zip(arc(c, R + 0.05, 12, 70, 6), arc(c, R + 0.05, 12, 70, 6)[1:])):
        shopfront(S.face(p, r), 0.1, S.face(p, r).n - 0.1, 0.1, 2.9, 1.2, out=0.06, color=(220, 220, 214), seed=0.8, level=0.05)
    # Lobby wing towards the court, bridge to the garage over Peabody Place
    low_box(S, (-12, -15, 6.5, 0), 7.6, brick["color"], (176, 178, 178), 0.6, BRICK)
    k = np.radians(np.linspace(0, 180, 9))
    line = [(0.0 + 3.6 * np.cos(a), 8.2 + 3.2 * np.sin(a)) for a in k]
    for (x0, y0), (x1, y1) in zip(line, line[1:]):
        b.flat([(x0, y0, 16), (x0, y0, 4), (x1, y1, 4), (x1, y1, 16)][::-1], [(0, 1, 2, 3)], color=(160, 178, 182), mat=GLASS)
    for (a, q) in (((-36, 17), (-36, 28.5)), ((-29, 28.5), (-29, 17))):
        f = S.face(a, q)
        sheer(f, 8.6, 12.6, 2.0, 4.0, glass=(60, 74, 80), mirror=0.3, frame=(200, 200, 194), seed=0.85, level=0.014)
        f.rails([7.7, 12.6], 0.9, 0.2, **pale)
        for j in range(4):
            y = (8.6, 12.6) if j % 2 else (12.6, 8.6)
            d.beam(f.at(f.n * j / 4, y[0], 0.25), f.at(f.n * (j + 1) / 4, y[1], 0.25), 0.2, 0.18, **pale)
    lid(b, rect(-36, 17, -29, 28.5), 13.5, color=(190, 190, 186))
    lid(b, rect(-36, 17, -29, 28.5), 7.7, down=True, color=(170, 170, 164))
    S.place([(-30, 0), (6.5, 0), (6.5, -18.4), (28.6, -18), *arc(c, R, a0, a1, 7), (-30, 19)], 27)
    return S


# Westin ----------------------------------------------------------------------------------------------------------------
def westin():
    S = Site("westin")
    b, d = S.b, S.d
    brick = {"color": (124, 62, 48), "mat": BRICK}
    tan = {"color": (186, 156, 112), "mat": STONE}
    white = {"color": (214, 214, 208), "mat": PAINT}
    buff = {"color": (206, 188, 152), "mat": STONE}
    pane = dict(mull=(1.0, 0), bar=0.06, frame=(206, 200, 184), glass=(36, 44, 50), blinds=0.55, use=HOTEL, recess=0.05)
    roof_y = 32.2
    f = S.face((-31, -15), (13, -15))
    f.plane(FOOT, 0.4, **brick)
    f.grid(0.4, 8.2, 11, 2, 2.0, 1.7, 0.25, 0, 22, win=pane | {"seed": 0.2}, **brick)
    shopfront(f, 22, f.n, 0.2, 4.0, 3.2, out=-0.2, seed=0.25, level=0.03)
    f.block(22, f.n, 4.0, 4.8, 0.3, -0.2, **white)
    sheer(f, 4.8, 10.6, 1.8, 2.9, 22, f.n, out=0.6, frame=(210, 210, 204), glass=(40, 52, 58), mirror=0.15, level=0.03, seed=0.28, use=HOTEL)
    f.returns(4.8, 10.6, 0.6, 22, f.n, **white)
    f.block(21.6, f.n + 0.2, 10.6, 11.2, 0.9, 0.0, **white)
    f.plane(8.2, 11.0, 0, 22, **brick)
    f.grid(11.0, 31.0, 11, 7, 1.95, 1.1, 0.28, win=pane | {"seed": 0.3}, **brick)
    f.plane(31.0, roof_y + 0.9, **brick)
    n = S.face((13, 7), (-31, 7))
    n.plane(FOOT, 11.0, **brick)
    n.grid(11.0, 31.0, 11, 7, 1.95, 1.1, 0.28, win=pane | {"seed": 0.4}, **brick)
    n.plane(31.0, roof_y + 0.9, **brick)
    S.face((-31, 7), (-31, -15)).plane(FOOT, 34.6, **brick)
    S.face((-26, -15), (-26, 7)).plane(roof_y, 34.6, **brick)
    lid(b, rect(-31, -15, -26, 7), 34.6, color=(150, 146, 140))
    roof(b, rect(-31, -15, 13, 7), roof_y, 0.9, color=(158, 162, 166), wall=brick["color"], mat=BRICK, coping=(196, 190, 176))
    equipment(d, rect(-24, -13, 11, 5), roof_y, seed=111, density=1.0)
    # Tan slab that carries the name
    slab_ = (13, -20.4, 24.6, 18)
    for i, g in enumerate(S.faces(slab_)):
        g.plane(FOOT, 36.8, light=flood(0.0, 13.0, 0.02, 0.0) if i == 0 else 0.0, **tan)
        for y in np.arange(4, 36, 3.6):
            g.rails([y], 0.05, 0.02, b=d, color=(150, 122, 82))
    roof(b, rect(*slab_), 35.9, 0.9, color=(170, 166, 158), wall=tan["color"], mat=STONE, coping=(170, 140, 96))
    solid(d, rect(15.4, -12, 21, 12), 35.9, 38.0, color=(150, 152, 154), mat=CORRUGATED)
    f = S.face((13, -20.4), (24.6, -20.4))
    f.text(5.8, 9.1, "THE WESTIN", 0.9, 0.05, b=b, font="gelasio", weight=700, spacing=0.02, depth=0.1, color=(240, 240, 236), mat=PAINT, light=0.3, prog=WITH_POWER)
    # Glass prow: nine storeys between white bands, a white blade on top
    prow = [(24.6, -21.0), (35.0, -20.0), (37.0, -17.2), (34.6, -8.0), (24.6, -8.0)]
    for i, g in enumerate(S.faces(prow)):
        if i in (3, 4) or g.n < 1:
            continue
        sheer(g, 4.6, 33.4, 1.7, 3.2, glass=(46, 74, 82), frame=(186, 192, 192), mirror=0.35, blinds=0.35, level=0.02, seed=0.5 + 0.1 * i, use=HOTEL, mull=(0, 1.6))
        g.rails([4.3 + 3.2 * k for k in range(10)], 0.42, 0.28, **white)
        shopfront(g, 0, g.n, 0.2, 3.6, 2.4, out=-0.3, color=(60, 66, 66), seed=0.6, level=0.05)
        g.plane(FOOT, 0.2, **buff)
        g.ribs([0.25, g.n - 0.25], 0.2, 4.3, 0.5, 0.05, -0.3, "tb", **buff)
        g.block(0, g.n, 3.6, 4.3, 0.9, -0.3, **white)
        g.block(-0.1, g.n + 0.1, 3.86, 3.98, 0.98, 0.9, b=d, color=(60, 255, 120), mat=LAMP, light=2.2)
    blade = [(19.5, -23.2), (38.0, -22.4), (41.0, -16.4), (37.0, -6.6), (19.5, -7.0)]
    ys = [34.6, 36.6, 37.0, 35.6, 34.6]
    b.flat([up(p, y) for p, y in zip(blade, ys)], [(0, 1, 2, 3, 4)], **white)
    b.flat([up(p, y - 0.55) for p, y in zip(blade, ys)], [(4, 3, 2, 1, 0)], light=0.012, **white)
    for k in range(5):
        p, q = blade[k], blade[(k + 1) % 5]
        b.flat([up(p, ys[k] - 0.55), up(q, ys[(k + 1) % 5] - 0.55), up(q, ys[(k + 1) % 5]), up(p, ys[k])], [(0, 1, 2, 3)], **white)
    lid(b, prow, 33.6, color=(170, 170, 166))
    # B.B. King side: brick again
    e = S.face((33.4, -8.0), (33.4, 16))
    e.plane(FOOT, 0.3, **buff)
    shopfront(e, 0, e.n, 0.3, 3.8, 3.2, out=-0.2, seed=0.7, level=0.04)
    e.ribs(np.linspace(0.4, e.n - 0.4, 5), 0.3, 4.6, 0.8, 0.05, -0.2, "tb", **buff)
    e.block(0, e.n, 3.8, 4.8, 0.12, -0.2, **buff)
    for s in spread(0, e.n, 4, ends=False):
        e.awning(s - 2.2, s + 2.2, 3.8, 1.3, 0.8, False, (24, 70, 48))
    e.grid(4.8, 32.6, 6, 9, 1.9, 1.1, 0.28, win=pane | {"seed": 0.75}, **brick)
    e.plane(32.6, 34.2, **brick)
    m = S.face((33.4, 16), (24.6, 16))
    m.plane(FOOT, 34.2, **brick)
    roof(b, rect(24.6, -8, 33.4, 16), 33.2, 1.0, color=(158, 162, 166), wall=brick["color"], mat=BRICK, coping=(196, 190, 176))
    # Ballroom wing to the north, glass roof over the drive
    low_box(S, (-30, 7, 13, 18), 10.2, brick["color"], (176, 180, 182), 0.8, BRICK)
    canopy = [(-6, -27), (8.4, -27), (8.4, -15.2), (-6, -15.2)]
    b.flat([up(p, y) for p, y in zip(canopy, (5.2, 5.2, 6.4, 6.4))], [(0, 1, 2, 3), (3, 2, 1, 0)], color=(150, 190, 190), mat=GLASS)
    for u in np.linspace(-6, 8.4, 5):
        b.beam((u, 5.1, 27), (u, 6.3, 15.2), 0.14, 0.3, color=(190, 194, 194), mat=PAINT)
    for u in (-4.5, 7.0):
        for w in (-1.2, 1.2):
            b.beam((u, 0, 24.5), (u + w, 5.3, 24.5 - w), 0.2, 0.2, color=(190, 194, 194), mat=PAINT)
    for u in (-3, 1, 5):
        d.box((u, 5.0, 21), (0.5, 0.06, 3.0), color=(255, 240, 214), mat=LAMP, light=3.0)
    S.place([(-31, -15), (13, -15), (13, -20.4), *prow[:3], (33.4, -8), (33.4, 16), (24.6, 18), (-30, 18)], 37)
    return S


if __name__ == "__main__":
    for fn in (holiday_inn, canopy_hilton, doubletree, garden_inn, hampton, westin):
        s = fn()
        print(s.id, sum(len(i) for i in s.b.i), sum(len(i) for i in s.d.i))
