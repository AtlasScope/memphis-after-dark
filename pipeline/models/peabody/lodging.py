"""The hotels round the Peabody and the arena: Holiday Inn, Canopy, DoubleTree, Hilton Garden Inn, Hampton Inn, Westin.

Plans and heights: 2017 lidar, for the two younger hotels the lean and the shadow of their roofs in the June 2025 aerial.
Bays, storeys and colours: photographs. Company marks are redrawn plainly in open typefaces, only so that the houses can
be told apart.
"""
from kit import *
from offices import footbridge, INK, sheer, shopfront, vault

STUCCO = {"mat": CONCRETE}
IVORY = (222, 212, 184)


def low_box(S, ring, y, color, roof_color=(188, 186, 180), parapet=0.6, mat=CONCRETE, foot=FOOT, d=None, well=None):
    """Plain block with a parapet, for podiums and back parts."""
    b = d or S.b
    for f in S.faces(ring):
        f.plane(foot, y + parapet, b=b, color=color, mat=mat)
    return roof(b, rect(*ring) if np.ndim(ring) == 1 else ring, y, parapet, color=roof_color, wall=color, mat=mat, coping=color, holes=[well] if well else ())


def globe(d, p, r=0.12, light=6.0, color=(255, 226, 180)):
    d.lathe([(0.0, -r), (r * 0.87, -r * 0.5), (r, 0), (r * 0.87, r * 0.5), (0.0, r)], center=p, sides=6, color=color, mat=LAMP, light=light)


# Holiday Inn -----------------------------------------------------------------------------------------------------------
def holiday_inn():
    S = Site("holiday_inn")
    b, d = S.b, S.d
    ivory = {"color": IVORY, "mat": BRICK}
    cream = {"color": (230, 222, 200), "mat": CONCRETE}
    U0, V0, U1, V1, base, eaves = -21.2, -18.9, 24.1, 1.2, 8.2, 37.2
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
    f.block(1.7, 5.2, 32.8, 36.2, 0.16, 0.0, b=b, color=green, mat=LIGHTBOX, light=0.12, prog=WITH_POWER)
    f.text(3.45, 33.6, "H", 1.85, 0.17, b=b, font="kaushan-script", depth=0.04, color=(240, 244, 238), mat=PAINT, light=0.5, prog=WITH_POWER)
    f.text(3.75, 31.5, "Holiday", 0.72, 0.06, b=b, font="kaushan-script", depth=0.1, color=green, mat=PAINT, light=0.16, prog=WITH_POWER)
    f.text(3.75, 30.2, "Inn", 0.72, 0.06, b=b, font="kaushan-script", depth=0.1, color=green, mat=PAINT, light=0.16, prog=WITH_POWER)
    # West end: blank but for a strip of windows at the corner of Union
    f = S.face((U0, V1), (U0, V0))
    f.plane(base - 1, eaves, 0, f.n - 5.2, **ivory)
    f.grid(base, eaves, 1, n, 0.5, 1.0, 0.45, f.n - 5.2, f.n - 0.6, sill=0.95, win=pane | dict(mull=(1.3, 0), seed=0.55), color=(92, 94, 96))
    f.block(f.n - 0.6, f.n, base - 1, eaves, 0.12, -0.45, "tb", **cream)
    # The top floor is wider than the shaft: bronze glass under a thin white slab
    top = rect(U0 - 1.0, V0 - 1.0, U1 + 1.0, V1 + 1.0)
    lid(b, top, eaves, down=True, **cream)
    for i, f in enumerate(S.faces(top)):
        f.plane(eaves, eaves + 0.9, **cream)
        k = max(2, round(f.n / 2.1))
        f.grid(eaves + 0.9, 41.0, k, 1, 0.16, 0.3, 0.3, win=dict(mull=(0, 0), frame=(120, 100, 74), glass=(58, 42, 28), mirror=0.5, blinds=0.1, use=HOTEL, level=0.014, seed=0.6 + 0.06 * i), color=(150, 134, 104), mat=PAINT)
    eave = grow(top, 1.0)
    solid(b, eave, 41.0, 41.55, bottom=True, **cream)
    lid(b, grow(eave, -0.5), 41.58, color=(186, 184, 180))
    solid(b, rect(2.5, -17.3, 15.4, 2.7), 41.5, 45.27, top_kw={"color": (186, 184, 180)}, **ivory)
    # A well with the cooling tower beside it, open to the sky
    well = rect(-5.7, -17.2, 2.5, 0.2)
    lid(b, well, 41.62, color=(96, 98, 100))
    upright(b, well, 41.5, 44.6, **cream)
    upright(b, grow(well, -0.25), 41.6, 44.6, inward=True, **cream)
    sweep(b, well, [(-0.25, 0.0), (0.0, 0.0)][::-1], 44.6, **cream)
    solid(b, rect(-3.6, -14.0, 0.6, -10.2), 41.6, 43.9, top_kw={"color": (70, 84, 96)}, color=(120, 134, 144), mat=CORRUGATED)
    solid(b, rect(-3.6, -9.0, 0.6, -5.8), 41.6, 44.2, top_kw={"color": (70, 84, 96)}, color=(120, 134, 144), mat=CORRUGATED)
    equipment(d, rect(-5.0, -5.0, 2.0, -0.6), 41.62, seed=61, density=2.4)
    mast(d, (12, -8), 45.3, 51.5, 0.08)
    # Podium: shop windows, a band of upright fins, the arched door on Union
    pod = [((-22.6, 21), (-22.6, -22.8)), ((-22.6, -22.8), (25.4, -22.8)), ((25.4, -22.8), (25.4, -20.8))]
    fin = {"color": (204, 184, 146), "mat": CONCRETE}
    for i, (a, c) in enumerate(pod):
        f = S.face(a, c)
        f.plane(FOOT, 0.7, color=(176, 158, 126), mat=BRICK)
        if f.n > 5:
            k = max(2, round(f.n / 5.6))
            shopfront(f, 0, f.n, 0.7, 3.7, 2.8, out=-0.6, color=(56, 52, 46), seed=0.7 + 0.1 * i, level=0.03, use=HOTEL + ONE_ROOM)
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
    lid(b, rect(-22.6, 3, 2.6, 21), 7.28, color=(150, 142, 128))
    upright(b, rect(-22.2, 3, 2.6, 20.6), 7.28, 7.9, inward=True, color=IVORY)
    equipment(d, rect(-20.5, 5, -1, 19), 7.28, seed=62, density=2.0)
    S.face((2.6, 21), (-22.6, 21)).plane(FOOT, 7.9, **ivory)
    low_box(S, (2.6, 1.4, 23.2, 21), 10.36, IVORY, (150, 142, 128), 0.25, BRICK)
    low_box(S, (25.4, -18, 31.0, -9.4), 4.42, (206, 196, 172), parapet=0.2)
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
            shopfront(f, 0, 21, 0.2, foot - 0.3, 3.0, out=-0.9, seed=0.6, level=0.03, use=HOTEL + ONE_ROOM)
            f.block(21, 27.5, FOOT, foot - 0.1, 0.05, -0.9, "b", color=(120, 58, 34), mat=WOOD)
            f.disc(24.2, 2.2, 0.8, 0.12, 14, color=(40, 26, 20))
            f.block(27.5, f.n, FOOT, foot, 0.0, -0.9, "b", color=(176, 170, 160), mat=STONE)
        elif i == 0:
            shopfront(f, 0, f.n, 0.2, foot - 0.3, 3.0, out=-0.9, seed=0.65, level=0.03, use=HOTEL + ONE_ROOM)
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
    """The old Tennessee Hotel with its rounded corner on Union, the tan tower of 1985 behind it, and a low wing."""
    S = Site("doubletree")
    b, d = S.b, S.d
    brick = {"color": (98, 70, 58), "mat": BRICK}
    cream = {"color": (216, 206, 184), "mat": STONE}
    sash = dict(bay=1.09375, storey=2.0, w=1.07, h=1.96, mull=(0, 0.98), frame=(210, 204, 190), glass=(40, 52, 58), blinds=0.6, use=HOTEL, recess=0.05)
    first, st, eaves = 7.9, 3.17, 29.3
    old = ccw([(-19, 0), (-8, 0), (4.2, 47), (3.9, 52), (0.6, 56.2), (-4.4, 56.6), (-8.4, 53.4)])
    for i, f in enumerate(S.faces(old)):
        n = max(1, round(f.n / 4.2))
        street = f.n < 8 or abs(f.t[1]) > 0.9 and f.o[0] < 0
        at = spread(0.8, f.n - 0.8, n, ends=False)
        pair = street or f.n < 8
        holes = []
        for s in at:
            for k in range(6):
                y = first + 0.9 + st * k
                for e in (-1.12, 0, 1.12) if f.n < 8 else (-0.6, 0.6) if pair else (0,):
                    holes.append(box(s + e - 0.547, y, s + e + 0.547, y + 2.0))
        f.cut(holes, first, eaves, depth=0.25, behind=dict(win=sash | {"seed": 0.2 + 0.05 * i}, color=(210, 204, 190)), **brick)
        w = 1.75 if f.n < 8 else 1.25 if pair else 0.65
        for s in at:
            for k in range(6):
                y = first + 0.9 + st * k
                f.block(s - w, s + w, y - 0.2, y, 0.12, b=d, **cream)
                f.block(s - w, s + w, y + 2.0, y + 2.28, 0.06, b=d, **cream)
            f.disc(s, first + st * 6 + 1.25, 0.55, 0.02, 12, **cream)  # round windows of the attic
            f.disc(s, first + st * 6 + 1.25, 0.37, 0.05, 12, color=(36, 40, 44), mat=GLASS)
        # Two storeys of pale stone, shopfronts below
        f.cut([box(s + e - 0.547, 4.95, s + e + 0.547, 6.95) for s in at for e in ((-0.6, 0.6) if pair else (0,))], 4.0, first, depth=0.3, behind=dict(win=sash | dict(seed=0.5), color=(90, 60, 50)), **cream)
        f.rails([first - 0.45], 0.45, 0.35, **cream)
        f.rails([3.95], 0.3, 0.2, **cream)
        f.plane(FOOT, 0.4, **cream)
        f.cut([box(s - min(1.7, f.n / n / 2 - 0.45), 0.4, s + min(1.7, f.n / n / 2 - 0.45), 3.6) for s in at], 0.4, 4.0, depth=0.45, behind=dict(win=dict(bay=1.75, storey=3.25, w=1.7, h=3.15, mull=(0, 2.3), frame=(60, 52, 46), glass=(28, 32, 34), use=HOTEL + ONE_ROOM, shop=True, level=0.02, seed=0.55), color=(60, 52, 46)), **cream)
        f.moulding([(0, 0), (0.2, 0.05), (0.35, 0.25), (0.35, 0.45), (0, 0.5)], eaves - 0.1, **brick)
        if 3 < f.n < 6.5 and f.o[1] > 0.4:  # carved pediment over the corner
            m = f.n / 2
            f.block(m - 1.7, m + 1.7, first + st * 5 + 0.3, first + st * 5 + 0.75, 0.4, b=b, **cream)
            f.poly(Polygon([(m - 1.7, eaves - 1.9), (m + 1.7, eaves - 1.9), (m, eaves - 0.6)]), 0.35, 0.0, b=b, **cream)
            f.disc(m, eaves - 0.4, 0.45, 0.45, 8, **cream)
            f.ribs([m - 1.45, m + 1.45], first + st * 5 + 0.75, eaves - 1.9, 0.35, 0.25, b=d, **cream)
    roof(b, old, 28.8, 0.95, color=(196, 194, 190), wall=brick["color"], mat=BRICK, coping=cream["color"])
    along = lambda s, w: (np.array([-8.0, 0.0]) + np.array([0.2513, 0.968]) * s + np.array([-0.968, 0.2513]) * w).tolist()
    solid(b, [along(28.5, 0.4), along(28.5, 6.6), along(41.5, 6.6), along(41.5, 0.4)], 28.8, 32.9, top_kw={"color": (180, 176, 170)}, **brick)
    solid(b, [along(23.0, 0.4), along(23.0, 7.6), along(26.6, 7.6), along(26.6, 0.4)], 28.8, 32.4, top_kw={"color": (180, 176, 170)}, **brick)
    # Tower of 1985: tan, a brown cap, single windows. Its east wall is a saw with twelve teeth; rows and teeth were read
    # off that wall in the leaning aerial of 2025.
    tan = {"color": (186, 160, 124), "mat": CONCRETE}
    cap = {"color": (98, 74, 60), "mat": CONCRETE}
    slot = dict(bay=1.6875, storey=1.6875, w=1.65, h=1.64, mull=(0.84, 0), frame=(70, 58, 50), glass=(30, 34, 38), blinds=0.6, use=HOTEL, recess=0.05)
    rows, step, band, edge = 30.6, 2.87, 33.0, 34.4
    teeth = [q for k in range(12) for q in ((22.55, -8.8 + 3.94 * k), (21.75, -8.8 + 3.94 * k + 1.75))]
    plan = [(-6.6, -2.3), *teeth, (22.55, 38.7), (22.0, 41.0), (4.5, 43.5), (-1.5, 21), (-7.0, 0)]
    for i, (p, q) in enumerate(zip(plan, plan[1:] + plan[:1])):
        f = S.face(p, q)
        south, north = i == 0, i == len(plan) - 4
        if south:
            at, n, lo = [4.1, 8.0, 12.0, 15.9], 9, 5.5
        elif north:
            at, n, lo = [f.n - 4.0], 10, FOOT
        elif 0 < i < 24 and i % 2:
            at, n, lo = [f.n / 2], 10, FOOT
        else:
            at, n, lo = [], 0, FOOT if i < 27 else 28.0
        if at:
            holes = [box(s - 0.84, rows - 0.84 - step * k, s + 0.84, rows + 0.84 - step * k) for s in at for k in range(n)]
            f.cut(holes, lo, band, depth=0.2, behind=dict(win=slot | {"seed": 0.6 + 0.02 * (i % 6)}, color=(70, 58, 50)), **tan)
            for s in at:
                for k in range(n):
                    f.block(s - 0.5, s + 0.5, rows - 1.3 - step * k, rows - 1.05 - step * k, 0.05, b=d, skip="lrb", color=(90, 78, 66))
        else:
            f.plane(lo, band, **tan)
        f.plane(band, edge, **cap)
    f = S.face(plan[0], plan[1])
    f.rails([band - 0.12], 0.2, 0.08, **cap)
    court = rect(-1.8, 15.2, 10.4, 31.6)
    roof(b, plan, 33.1, 1.3, color=(172, 168, 162), wall=cap["color"], coping=cap["color"], thick=0.3, holes=[court])
    for i, (p, q) in enumerate(zip(court, np.roll(court, -1, 0))):  # the court with its glass roof, seven storeys up
        S.face(q, p).plane(20.7, 33.1, win=dict(bay=3.9375, storey=2.875, w=1.7, h=1.7, mull=(0.84, 0), frame=(70, 58, 50), glass=(30, 34, 38), blinds=0.6, use=HOTEL, seed=0.66 + 0.03 * i), **tan)
    lid(b, court, 20.6, color=(120, 134, 140), mat=GLASS)
    for k in range(6):
        b.box((4.3, 20.75, -(16.6 + 2.72 * k)), (12.0, 0.35, 0.9), skip=("-y",), color=(176, 180, 180), mat=PAINT)
    # Lifts and stairs over the roof, the block at the north end
    solid(b, [(-7.0, 0.0), (-4.0, -0.4), (-1.9, 7.4), (-2.2, 16.6), (-4.0, 16.8)], 28.6, 39.1, top_kw={"color": (170, 164, 156)}, **cap)
    solid(b, rect(-2.0, 7.4, 9.4, 13.9), 33.1, 39.0, top_kw={"color": (180, 176, 170)}, **tan)
    solid(b, [(6.4, 36.6), (13.4, 36.6), (13.4, 41.9), (6.4, 42.9)], 33.1, 37.0, top_kw={"color": (180, 176, 170)}, **cap)
    equipment(d, rect(12, -5, 20, 34), 33.1, seed=81, density=0.9)
    # Mark on the south wall, seen from Handy Park: brown letters by day, white light at night
    f = S.face(plan[0], plan[1])
    ink = {"color": (74, 66, 60), "mat": LAMP, "light": 0.3, "prog": WITH_POWER}
    m, y, r = 23.0, 30.9, 1.6
    dot = lambda u, v, q, n=7: shapely.Point(u, v).buffer(q, quad_segs=n)
    f.poly(dot(m, y, r).difference(dot(m - 0.42, y, r * 0.98)), 0.12, 0.0, b=b, **(ink | {"color": (214, 210, 202)}))
    f.poly(shapely.union_all([box(m - 0.42, y - 1.2, m - 0.16, y), *[dot(m - 0.29 + a, y + c, 0.45, 3) for a, c in ((-0.5, 0.05), (0.5, 0.05), (-0.22, 0.6), (0.24, 0.6))]]), 0.12, 0.0, b=b, **ink)
    f.text(m, 28.35, "DOUBLETREE", 0.92, 0.06, b=b, font="cinzel", weight=700, depth=0.08, **ink)
    f.text(m, 27.45, "BY HILTON", 0.46, 0.06, b=b, font="cinzel", weight=700, depth=0.06, **ink)
    # Drive-in under a canopy on Union
    can = rect(4.4, 42, 19.4, 55.4)
    solid(b, can, 3.05, 4.4, bottom=True, top_kw={"color": (112, 96, 78)}, **cream)
    lid(b, grow(can, -0.8), 3.03, down=True, color=(236, 222, 190), light=0.06, ao=1.0)
    for u in (5.4, 18.4):
        for v in (43.2, 54.2):
            b.box((u, 1.2, -v), (1.0, 3.8, 1.0), skip=("+y", "-y"), **cream)
    f = S.face((19.4, 55.4), (4.4, 55.4))
    f.text(7.5, 3.5, "DOUBLETREE BY HILTON", 0.45, 0.05, font="cinzel", weight=700, depth=0.05, color=(58, 50, 44), mat=PAINT)
    f.rails([3.05, 4.15], 0.3, 0.16, b=d, **cream)
    # Ballrooms towards Peabody Place, with a deck to the west
    hall = [(-8.3, -21.5), (-8.6, -36.2), (22.4, -42.3), (22.5, -8.6), (-6.4, -2.2)]
    for i, f in enumerate(S.faces(hall)):
        f.plane(FOOT, 6.85, **tan)
        f.rails([6.45], 0.45, 0.08, b=b, **cap)
        if i < 3 and f.n > 20:
            n = max(1, round(f.n / 6))
            f.ribs(spread(0, f.n, n + 1), 0, 6.0, 0.8, 0.25, **tan)
            for s in spread(0, f.n, n, ends=False):
                f.plane(0.8, 3.6, s - 1.6, s + 1.6, 0.04, b=d, color=(34, 38, 42), mat=GLASS)
    roof(b, hall, 6.0, 0.85, color=(206, 204, 198), wall=tan["color"], coping=cap["color"])
    solid(b, [(-8.6, -36.2), (-8.4, -42.3), (9.0, -46.6), (9.4, -39.7)], FOOT, 4.25, top_kw={"color": (122, 98, 90)}, **tan)
    solid(b, [(-8.4, -22.3), (-4.9, -22.8), (-1.6, -4.4), (-5.2, -3.7)], FOOT, 8.9, top_kw={"color": (186, 180, 170)}, **tan)
    west, well = [(-20.2, -5.0), (-22.8, -19.2), (-8.4, -21.9), (-5.6, -4.6)], [(-18.9, -15.7), (-11.05, -17.1), (-10.3, -12.9), (-18.15, -11.5)]
    low_box(S, west, 5.9, (178, 156, 124), (204, 198, 188), 1.2, well=well)
    upright(b, well, 4.5, 5.9, inward=True, **tan)
    lid(b, well, 4.5, color=(96, 86, 76))
    solid(b, rect(-16.6, -2.9, -8.2, -0.4), 2.65, 3.05, bottom=True, top_kw={"color": (150, 140, 124)}, **tan)
    equipment(d, rect(-3, -34, 18, -12), 6.0, seed=82, density=0.8)
    S.place([*old[:2], (-22.8, -19.2), (-8.6, -42.3), (9.0, -46.6), (22.4, -42.3), (22.4, 41), (19.4, 55.4), (4, 55.4), (-4.4, 56.6), (-8.4, 53.4)], 38)
    return S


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
        shopfront(f, s0 + 0.4, s1 - 0.4, 0.5, 3.6, 3.0, out=out + 0.04, seed=seed + 0.03, level=0.02, use=HOTEL + ONE_ROOM)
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
        g.poly(petals, o + 0.14, o, b=b, color=(216, 54, 78), **lit(sign | {"light": 0.3}))
    # Restaurant under a hung canopy at the corner
    for g, s0, s1, o in ((f, n - 11.4, n + 1.8, 1.3), (w, -0.6, 8.0, 0.0)):
        shopfront(g, max(s0, 0), min(s1, g.n), 0.3, 3.7, 2.8, out=o - 0.1, color=(70, 52, 40), seed=0.55, level=0.05, use=HOTEL + ONE_ROOM)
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
    S.clear(rect(-22.8, 15.6, -0.8, 19.2))  # one map still has a shed of 21 m on the pavement, gone since the hotel opened
    return S


# Hampton Inn -----------------------------------------------------------------------------------------------------------
def hampton():
    S = Site("hampton_inn_beale")
    b, d = S.b, S.d
    grey = {"color": (148, 146, 138), "mat": CONCRETE}
    pale = {"color": (208, 206, 194), "mat": CONCRETE}
    brick = {"color": (118, 74, 62), "mat": BRICK}
    band = {"color": (150, 140, 128), "mat": STONE}
    white = (222, 222, 214)
    first, st, top = 5.4, 2.62, 21.1
    pane = dict(bay=1.5, storey=1.625, w=1.47, h=1.6, mull=(0.75, 0.8), bar=0.05, frame=white, glass=(40, 48, 56), blinds=0.6, use=HOTEL, recess=0.05)

    def wing(f, plan, seed):
        """plan: (kind, width in metres, windows) from left to right. p is a pavilion, b a stack of balconies, w a plain wall."""
        k = f.n / sum(w for _, w, _ in plan)
        s = 0.0
        for c, w, n in plan:
            e = s + w * k
            if c == "b":
                deep = 2.6
                f.plane(first, top - 0.6, s, e, -deep, win=dict(bay=2.5, storey=2.625, w=2.2, h=2.1, mull=(1.1, 0), frame=white, glass=(36, 42, 48), blinds=0.6, use=HOTEL, recess=0.06, seed=seed + 0.1), cols=2, rows=6, **grey)
                S.face(f.p(s), f.p(s, -deep)).plane(first, top - 0.6, **grey)
                S.face(f.p(e, -deep), f.p(e)).plane(first, top - 0.6, **grey)
                f.plane(top - 0.5, top + 0.5, s, e, -deep + 0.3, **pale)
                f.block(s, e, top + 0.1, top + 0.55, -deep + 0.75, -deep, "lr", **pale)
                for j in range(6):
                    y = first + st * j
                    f.block(s, e, y - 0.25, y, -0.1, -deep, "lr", **pale)
                    f.plane(y + 0.1, y + 1.05, s + 0.05, e - 0.05, -0.15, b=d, color=(206, 204, 194), mat=LATTICE)
                    f.block(s, e, y + 1.02, y + 1.1, -0.1, -0.2, "lr", b=d, **pale)
                    if j:
                        globe(d, f.at((s + e) / 2, y - 0.4, -deep + 0.3), 0.1, 2.4)
            else:
                at = spread(s, e, n, ends=False)
                f.cut([box(a - 0.75, first + 0.6 + st * j, a + 0.75, first + 2.225 + st * j) for a in at for j in range(5)], first, top - 2.6, s, e, depth=0.2, behind=dict(win=pane | {"seed": seed}, color=white), **grey)
                f.cut([box(a - 1.1, top - 2.1, a + 1.1, top - 0.6) for a in at], top - 2.6, top + 0.45, s, e, depth=0.2, behind=dict(win=pane | dict(bay=2.1875, storey=1.5, w=2.15, h=1.46, mull=(0.73, 0), seed=seed + 0.05), color=white), **pale)
                f.block(s, e, top - 2.75, top - 2.5, 0.12, 0.0, b=d, **pale)
                f.moulding([(0, 0), (0.15, 0.03), (0.45, 0.3), (0.45, 0.5), (-0.3, 0.52)], top + 0.03, s, e, **pale)
            f.plane(FOOT, 0.4, s, e, 0.05, **brick)
            doors = spread(s, e, max(1, round((e - s) / 4.6)), ends=False)
            f.cut([box(a - 1.7, 0.4, a + 1.7, 3.8) for a in doors], 0.4, 4.7, s, e, 0.05, depth=0.4, behind=dict(win=dict(bay=1.125, storey=1.6875, w=1.08, h=1.64, frame=(40, 40, 42), glass=(30, 34, 38), use=HOTEL + ONE_ROOM, shop=True, level=0.02, seed=seed + 0.15), color=(40, 40, 42)), **brick)
            f.block(s, e, 4.7, first, 0.16, 0.0, "lr", **band)
            s = e

    # The corner is a drum between the last two pavilions; its roof is a horseshoe that runs back over both wings.
    c, R = np.array([14.4, 8.7]), 8.4
    a0, a1 = 4.0, 86.0
    j0, j1 = arc(c, R, a0, a0 + 1, 1)[0], arc(c, R, a1, a1 + 1, 1)[0]
    east = lambda v: 25.0 + (5.0 - v) * 3.6 / 19.4
    e_top, n_top = (east(j0[1]), float(j0[1])), (float(j1[0]), 18.3)
    ring = [(-30, -1), (5.6, -1), (9.1, -17.4), (27.3, -17.1), (east(-14.6), -14.6), e_top, tuple(j0), tuple(j1), n_top, (-30, 18.3)]
    wing(S.face(n_top, (-30, 18.3)), (("p", 10.8, 2), ("b", 6.0, 0), ("p", 12.8, 3), ("b", 5.7, 0), ("p", 10.0, 2)), 0.2)
    wing(S.face((east(-14.6), -14.6), e_top), (("p", 9.6, 2), ("b", 6.5, 0), ("p", 8.1, 2)), 0.35)
    wing(S.face((9.1, -17.4), (27.3, -17.1)), (("w", 4.4, 1),) * 4, 0.45)
    wing(S.face((27.3, -17.1), (east(-14.6), -14.6)), (("w", 3.0, 0),), 0.5)
    back = dict(bay=3.7, storey=st, w=1.5, h=1.6, mull=(0.75, 0.8), frame=white, glass=(40, 48, 56), blinds=0.6, use=HOTEL, recess=0.15)
    for a, q, sd in (((-30, 18.3), (-30, -1), 0.55), ((-30, -1), (5.6, -1), 0.6), ((5.6, -1), (9.1, -17.4), 0.65)):
        S.face(a, q).plane(FOOT, first, **brick).plane(first, first + st * 6, win=back | {"seed": sd}, rows=6, **grey).plane(first + st * 6, top + 0.5, **pale)
    lid(b, ring, top - 0.45, color=(166, 170, 174))
    upright(b, grow(ccw(ring), -0.4), top - 0.45, top + 0.5, inward=True, **pale)
    solid(b, [(18.6, -17.2), (27.2, -17.0), (28.4, -13.4), (18.6, -13.2)], top - 0.5, 23.5, top_kw={"color": (176, 178, 178)}, **pale)
    equipment(d, rect(-27, 2, 2, 16), top - 0.45, seed=101, density=1.0)
    equipment(d, rect(10, -15, 17, -7), top - 0.45, seed=102, density=1.4)
    # Five pilasters with balconies between them, a loggia on the top floor
    q = arc(c, R, a0, a1, 27)
    width = 1.27 / R * 57.3
    gap = (a1 - a0 - 5 * width) / 4
    posts = [a0 + width / 2 + (width + gap) * k for k in range(5)]
    is_post = lambda a: min(abs(a - p) for p in posts) < width / 2
    for p, r in zip(q, q[1:]):
        f = S.face(p, r)
        f.plane(FOOT, 4.7, **brick)
        f.block(0, f.n, 4.7, first, 0.2, 0.0, "lr", **band)
        f.block(0, f.n, 18.05, 18.5, 0.3, -1.4, "lr", **pale)
        f.plane(18.5, 20.4, out=-1.5, win=dict(bay=0.9375, storey=1.875, w=0.86, h=1.7, frame=white, glass=(44, 46, 46), blinds=0.3, use=HOTEL, level=0.02, recess=0.03, seed=0.77), cols=1, rows=1, **pale)
        f.block(0, f.n, 20.4, 21.1, 0.4, -1.6, "lr", **pale)
        f.block(0, f.n, 20.9, 21.1, 0.62, 0.4, "lr", b=d, **pale)
    for k in range(4):  # the balconies
        lo, hi = posts[k] + width / 2, posts[k + 1] - width / 2
        inner = [arc(c, R - 1.3, x, x + 1, 1)[0] for x in (lo, hi)]
        outer = [arc(c, R - 0.12, x, x + 1, 1)[0] for x in (lo, hi)]
        g = S.face(inner[0], inner[1])
        g.plane(first, 18.1, win=dict(bay=1.25, storey=2.625, w=1.1, h=2.2, mull=(0.55, 1.75), bar=0.05, frame=white, glass=(36, 42, 48), blinds=0.5, use=HOTEL, recess=0.05, seed=0.7), cols=1, rows=5, cell=(k, 0), **pale)
        for x, y in ((outer[0], inner[0]), (inner[1], outer[1])):
            S.face(x, y).plane(first, 18.1, **pale)
        h = S.face(outer[0], outer[1])
        for j in range(5):
            y = first + 2.53 * j
            h.block(0, h.n, y - 0.22, y, 0.12, -1.3, "lr", **pale)
            h.plane(y + 0.1, y + 1.0, b=d, color=(214, 212, 200), mat=LATTICE)
            h.block(0, h.n, y + 0.98, y + 1.06, 0.05, -0.05, "lr", b=d, **pale)
            if j % 2:
                globe(d, h.at(h.n / 2, y + 2.1, -0.9), 0.09, 2.0)
    wash = lambda p: 0.0055 * np.clip(1.15 - (p[:, 1] - first) / 9.0, 0.06, 1) ** 2  # lamps at the foot, spent by the third balcony
    for a in posts:
        lo, hi = (arc(c, R + 0.12, a + e * width / 2, a + e * width / 2 + 1, 1)[0] for e in (-1, 1))
        g = S.face(lo, hi)
        for y0, y1 in ((first, first + 3.0), (first + 3.0, first + 6.5), (first + 6.5, 18.1)):
            g.block(0, g.n, y0, y1, 0.0, -0.5, "tb", light=wash, **pale)
        for s in (0.2, g.n / 2, g.n - 0.2):  # three slim posts carry the roof
            b.box(g.at(s, 19.45, -0.25), (0.2, 1.9, 0.2), yaw=g.yaw, skip=("+y", "-y"), **pale)
    for p, r in ((e_top, tuple(j0)), (tuple(j1), n_top)):
        S.face(p, r).plane(FOOT, 4.7, **brick).plane(4.7, first, **band).plane(first, top + 0.5, **grey)
    # The horseshoe: a pale wall that flares out to a thin edge
    axis, side = np.array([1, 1]) / np.sqrt(2), np.array([1, -1]) / np.sqrt(2)

    def shoe(r):
        half = [c + r * (np.cos(k) * side + np.sin(k) * axis) for k in np.linspace(0, np.pi, 25)]
        return [c + r * side - 10.2 * axis, *half, c - r * side - 9.0 * axis]

    wall = flood(21.0, 25.0, 0.0009, 0.8)  # only what its red letters shed on it
    prof = [(R + 0.1, 21.1), (R + 0.1, 23.6), (R + 0.35, 24.1), (R + 1.2, 24.6), (R + 1.2, 24.85)]
    for (r0, y0), (r1, y1) in zip(prof, prof[1:]):
        lo, hi = shoe(r0), shoe(r1)
        for i in range(len(lo) - 1):
            if i in (0, len(lo) - 2) and y0 == 21.1:
                S.face(lo[i], lo[i + 1]).plane(20.6, y1, light=wall, **pale)
            else:
                b.flat([up(lo[i], y0), up(lo[i + 1], y0), up(hi[i + 1], y1), up(hi[i], y1)], [(0, 1, 2, 3)], light=wall if y1 < 24.7 else 0, **pale)
    lid(b, shoe(R + 1.2), 24.85, color=(196, 198, 196))
    lid(b, shoe(R - 0.2), 24.9, color=(160, 164, 166))
    solid(b, [(2, 5.5), (6.2, 1.3), (10.3, 6), (5.5, 10.3)], top - 0.5, 26.4, top_kw={"color": (176, 178, 178)}, **pale)
    crate = [(6.2, 1.3), (13.2, -4.6), (16.8, -0.6), (10.3, 6)]
    for i, f in enumerate(S.faces(crate)):
        f.plane(top - 0.5, 26.3, **pale)
    lid(b, crate, 22.0, color=(120, 122, 122))
    upright(b, grow(ccw(crate), -0.3), 22.0, 26.3, inward=True, **pale)
    equipment(d, grow(ccw(crate), -1.0), 22.0, seed=103, density=3.0)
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
    bent(R + 0.24, 21.85, 12.8 / sum(wide), 45, b, **neon)
    rim = arc(c, R + 1.9, 2, 88, 11)
    for p, r in zip(rim, rim[1:]):
        f = S.face(p, r)
        f.block(0, f.n, 3.0, 4.35, 0.0, -1.95, "lr", color=(150, 154, 156), mat=PAINT)
        lid(d, [f.p(0, -0.1), f.p(f.n, -0.1), f.p(f.n, -1.9), f.p(0, -1.9)][::-1], 2.98, down=True, color=(255, 232, 196), light=0.25, ao=1.0)
    bent(R + 1.96, 3.35, 8.4 / sum(wide), 45, d, **(neon | {"depth": 0.08}))
    door = arc(c, R + 0.05, 12, 78, 7)
    for p, r in zip(door, door[1:]):
        f = S.face(p, r)
        shopfront(f, 0.1, f.n - 0.1, 0.1, 2.9, 1.2, out=0.06, color=(220, 220, 214), seed=0.8, level=0.05, use=HOTEL + ONE_ROOM)
    # Lobby wing with a glass vault towards the court, bridge to the garage over Peabody Place
    low_box(S, [(-12.5, -14), (8.2, -13.4), (5.6, -1), (-12.5, -1)], 5.05, brick["color"], (176, 178, 178), 0.3, BRICK)
    k = np.radians(np.linspace(0, 180, 9))
    line = [(3.6 * np.cos(a), 5.2 + 2.9 * np.sin(a)) for a in k]
    for (x0, y0), (x1, y1) in zip(line, line[1:]):
        b.flat([(x0, y0, 16.5), (x0, y0, 3), (x1, y1, 3), (x1, y1, 16.5)][::-1], [(0, 1, 2, 3)], color=(188, 194, 194), mat=PAINT)
    b.flat([(x, y, 16.5) for x, y in line], [tuple(range(len(line)))], color=(70, 84, 90), mat=GLASS)
    b.flat([(x, y, 3) for x, y in line[::-1]], [tuple(range(len(line)))], color=(70, 84, 90), mat=GLASS)
    S.face((-3.6, -16.5), (3.6, -16.5)).plane(FOOT, 5.2, win=dict(bay=1.8125, storey=3.375, w=1.7, h=3.2, mull=(0.85, 2.4), frame=white, glass=(36, 42, 48), use=HOTEL, level=0.03, seed=0.9), rows=1, **brick)
    for a, q_ in (((3.6, -16.5), (3.6, -13)), ((-3.6, -13), (-3.6, -16.5))):
        S.face(a, q_).plane(FOOT, 5.2, **brick)
    pair = [S.face((-36.0, 39.1), (-36.0, 16.1)), S.face((-29.7, 16.1), (-29.7, 39.1))]  # length, floor and vault from the lidar
    footbridge(S, pair, 8.0, 9.65, 12.7, 13.0, seed=0.85, level=0.0075)
    lid(b, rect(-36.0, 16.1, -29.7, 39.1), 8.0, down=True, color=(150, 148, 142))
    vault(b, *pair, 13.0, 1.25, color=(204, 202, 196), mat=PAINT)
    for p in ((-35.4, 17.2), (-30.3, 17.2)):
        b.box(up(p, (FOOT + 8.0) / 2), (0.9, 8.0 - FOOT, 0.9), color=(190, 184, 172), mat=CONCRETE, skip=("-y", "+y"))
    S.clear([(-12.5, -16.6), (8.4, -16.6), (6.6, -0.4), (-12.5, -0.4)])  # the map holds the lobby wing as a house of its own
    S.place([(-30, -1), (5.6, -1), (9.1, -17.4), (27.3, -17.1), (28.6, -14.6), *arc(c, R + 1.2, a0, a1, 7), (-30, 18.3)], 26)
    return S


# Westin ----------------------------------------------------------------------------------------------------------------
def westin():
    """Brick wings, a tan slab and a glass corner whose nine floors lean out further and further under a flat white blade.
    The slab, the corner and the wing on B.B. King follow that street and stand four degrees off the rest."""
    S = Site("westin")
    b, d = S.b, S.d
    brick = {"color": (112, 52, 42), "mat": BRICK}
    tan = {"color": (190, 156, 108), "mat": CONCRETE}
    white = {"color": (214, 212, 208), "mat": PAINT}
    buff = {"color": (206, 190, 156), "mat": STONE}
    pane = dict(mull=(2.0, 1.62), bar=0.06, frame=(214, 208, 192), glass=(36, 44, 50), blinds=0.6, use=HOTEL, recess=0.05)
    deck, st = 32.2, 2.857
    rows = [31.0 - 2.1 - st * k for k in range(7)]
    room = pane | dict(bay=2.6, storey=2.09375, w=2.56, h=2.06)
    # South front of the long wing: nine by seven square windows, tall ones below, a hall of glass in a white frame
    f = S.face((-26.6, -15), (14.4, -15))
    at = spread(0, f.n, 9, ends=False)
    f.cut([box(s - 1.3, y, s + 1.3, y + 2.1) for s in at for y in rows], 11.0, deck + 0.9, depth=0.25, behind=dict(win=room | {"seed": 0.3}, color=(214, 208, 192)), **brick)
    f.cut([arched(s, 1.7, 5.9, 10.4, 0.35, 6) for s in at[:4]] + [box(s - 1.6, 0.5, s + 1.6, 3.7) for s in at[:4]], FOOT, 11.0, 0, 18.6, depth=0.4, behind=dict(win=dict(bay=1.6875, storey=2.21875, w=1.62, h=2.14, mull=(0.42, 0), frame=(214, 208, 192), glass=(34, 40, 44), use=HOTEL, level=0.025, seed=0.2), color=(214, 208, 192)), **brick)
    for y in (4.6, 10.9):
        f.rails([y], 0.16, 0.06, 0, 18.6, b=d, **buff)
    f.plane(FOOT, 5.4, 18.6, f.n, **buff)
    f.sub(21.5, f.n - 1.0, 0.06).plane(0.0, 3.6, win=dict(bay=2.0, storey=3.59375, w=1.9, h=3.4, mull=(0.95, 2.5), frame=(60, 60, 58), glass=(30, 34, 36), use=HOTEL, level=0.05, seed=0.25), rows=1, color=(60, 60, 58))
    hall = f.sub(18.6, f.n, 1.35)
    sheer(hall, 6.0, 10.7, 1.35, 1.55, glass=(44, 54, 58), frame=(200, 200, 196), mirror=0.1, blinds=0.0, level=0.03, seed=0.28, use=HOTEL)
    for y0, y1 in ((5.35, 6.0), (10.7, 11.45)):
        hall.block(0, hall.n, y0, y1, 0.15, -1.35, **white)
    hall.rails([8.3], 0.3, 0.12, **white)
    hall.ribs([0.25, hall.n / 3, hall.n * 2 / 3, hall.n - 0.25], 5.4, 11.4, 0.5, 0.18, -0.1, "tb", **white)
    S.face(hall.p(0, -1.35), hall.p(0)).plane(5.4, 11.4, **white)
    S.face((13.0, 7), (-31, 7)).plane(FOOT, 11.0, **brick).plane(11.0, 31.0, win=pane | dict(bay=4.0, storey=st, w=2.6, h=2.1, seed=0.4, recess=0.2), rows=7, **brick).plane(31.0, deck + 0.9, **brick)
    for a, c in (((-26.6, -9), (-26.6, -15)), ((-31, -9), (-26.6, -9)), ((-31, 7), (-31, -9))):
        S.face(a, c).plane(FOOT, 33.9 if a[0] == -31 else deck + 0.9, **brick)
    roof(b, [(-26.6, -15), (14.4, -15), (13.0, 7), (-31, 7), (-31, -9), (-26.6, -9)], deck, 0.9, color=(176, 178, 178), wall=brick["color"], mat=BRICK, coping=(206, 200, 188))
    solid(b, rect(-31, -4, -27, 7), deck, 33.8, top_kw={"color": (170, 170, 168)}, **brick)
    equipment(d, rect(-24, -13, 11, 5), deck, seed=111, density=1.0)
    # The tan slab is a screen of panels round a sunk roof
    slab_ = [(14.4, -20.2), (23.1, -20.2), (25.9, 18.0), (13.0, 18.0)]
    for i, g in enumerate(S.faces(slab_)):
        g.plane(7.6, 36.0, light=flood(7.6, 24.0, 0.010, 0.12) if i == 0 else 0.0, **tan)
        g.block(-0.06, g.n + 0.06, FOOT, 7.6, 0.06, 0.0, "lrb", light=flood(0.0, 9.0, 0.018, 0.2) if i == 0 else 0.0, **buff)
        g.rails(np.arange(10.4, 35, 2.86), 0.05, 0.02, b=d, color=(140, 112, 74), mat=CONCRETE)
        for s in (spread(0, g.n, 2, ends=False)[:1] if i in (0, 2) else spread(0, g.n, 9)[1:-1]):
            s = g.n / 2 if i in (0, 2) else s
            g.block(s - 0.025, s + 0.025, 7.6, 36.0, 0.02, 0.0, "tb", b=d, color=(140, 112, 74), mat=CONCRETE)
    roof(b, slab_, deck, 3.8, 0.45, color=(176, 178, 178), wall=(176, 146, 102), mat=CONCRETE, coping=(196, 168, 122))
    solid(b, [(13.4, 13.0), (25.2, 13.0), (25.5, 17.6), (13.4, 17.6)], deck, 35.9, top_kw={"color": (176, 178, 178)}, **tan)
    solid(b, rect(17.0, -2.0, 20.6, 7.4), deck, 33.6, top_kw={"color": (186, 188, 188)}, color=(170, 168, 160), mat=CONCRETE)
    solid(b, rect(16.6, -11.4, 23.4, -5.8), deck, 35.15, top_kw={"color": (186, 188, 188)}, color=(170, 168, 160), mat=CONCRETE)
    equipment(d, rect(15.6, -17.6, 22.0, -12.6), deck, seed=112, density=2.0)
    f = S.faces(slab_)[0]
    for o, k, col, lit in ((0.1, 0.03, (226, 226, 222), 0.35), (0.17, 0.0, (28, 32, 56), 0.0)):
        f.text(f.n / 2 + 0.2 - k, 4.9 - k, "THE WESTIN", 0.95, o, b=b, font="cinzel", weight=700, depth=0.05, color=col, mat=PAINT, light=lit, prog=WITH_POWER)
    for k, st_ in enumerate((((236, 236, 236), (60, 60, 120)), ((178, 34, 52), (240, 240, 240)), ((196, 30, 44),))):
        p, q = f.at(1.8 + 2.0 * k, 7.6, 0.1), f.at(1.8 + 2.0 * k, 9.3, 1.1)
        d.beam(p, q, 0.05, 0.05, color=(210, 210, 206), mat=METAL)
        flag(d, (q[0], -q[2]), q[1] - 0.95, 1.1, 0.7, heading=2.2, stripes=st_, canton=st_[-1])
    # The leaning corner: every floor stands a hand's width further out, white bands cover the steps
    sill, n = 5.9, 9
    lean = 3.2 / n
    plan = lambda k: [(23.1, -20.3), (30.9 + lean * k, -20.1), (31.7 + lean * k, -8.0), (23.9, -8.0)]
    for k in range(n):
        y0, y1 = sill + st * k, sill + st * (k + 1)
        for i, g in enumerate(S.faces(plan(k))[:2]):
            cols = 4 if i else 5
            g.plane(y0, y1, win=dict(bay=2.0, storey=2.84375, w=1.97, h=2.8, mull=(0, 0), frame=(150, 156, 156), glass=(44, 66, 72), mirror=0.25, blinds=0.45, recess=0.02, use=HOTEL, level=0.022, seed=0.5 + 0.07 * i), cols=cols, rows=1, cell=(i * 7, k), color=(150, 156, 156))
            g.block(0, g.n, y0 - 0.2, y0 + 0.24, 0.16, -0.7, "", **white)
            g.rails([y0 + 0.85, y0 + 1.5, y0 + 2.12], 0.07, 0.07, b=d, **white)
        S.face(plan(k)[2], plan(k)[3]).plane(y0, y1, **buff)
    y = sill + st * n
    for i, g in enumerate(S.faces(plan(n - 1))):
        g.plane(y - 0.2, 33.5, **(buff if i == 0 else white))
        if i == 0:
            g.block(0, g.n, y - 0.1, y + 0.2, 0.14, 0.0, **white)
    blade = [(22.8, -18.4), (23.0, -20.6), (36.0, -21.1), (37.2, -8.4), (24.1, -7.8)]
    solid(b, blade, 33.42, 33.86, bottom=True, top_kw={"color": (196, 196, 194)}, **white)
    lid(b, grow(ccw(blade), -0.3), 33.41, down=True, light=0.004, prog=WITH_POWER, **white)
    # Its stone foot with the restaurant, a dark canopy with a green tube along the edge
    foot = [(23.1, -20.6), (31.2, -20.4), (32.0, -8.0)]
    for i, g in enumerate((S.face(foot[0], foot[1]), S.face(foot[1], foot[2]))):
        g.cut([box(0.8, 0.0, 6.6, 3.1)] if i == 0 else [box(s - 1.2, 0.0, s + 1.2, 3.1) for s in spread(0, g.n, 4, ends=False)], FOOT, sill - 0.2, depth=0.7, behind=dict(win=dict(bay=1.4375, storey=3.09375, w=1.36, h=3.0, mull=(0, 2.3), frame=(50, 52, 50), glass=(32, 38, 38), use=SHOP + ONE_ROOM, shop=True, level=0.045, seed=0.6), color=(50, 52, 50)), **buff)
        for s in spread(0, g.n, 4 if i else 3, ends=False):
            g.block(s - 0.5, s + 0.5, 4.2, 5.0, 0.03, 0.0, b=d, color=(30, 34, 36), mat=GLASS)
        out = 1.9 if i else 1.5
        g.block(0 if i == 0 else -1.5, g.n, 3.2, 3.62, out, 0.0, "", color=(58, 54, 48), mat=PAINT)
        g.block(0 if i == 0 else -1.5, g.n, 3.24, 3.33, out + 0.05, out, "b", b=b, color=(60, 255, 120), mat=LIGHTBOX, light=2.2)
        lid(d, [g.p(0.1, 0.1), g.p(g.n - 0.1, 0.1), g.p(g.n - 0.1, out - 0.1), g.p(0.1, out - 0.1)], 3.19, down=True, color=(200, 255, 214), light=0.05, prog=WITH_LAMPS, ao=1.0)
    # B.B. King side: brick over a stone storey that comes forward under a terrace
    e = S.face((32.0, -8.0), (33.9, 15.8))
    e.cut([box(s - 1.1, y, s + 1.1, y + 2.1) for s in spread(0.6, e.n - 0.4, 5, ends=False) for y in rows] + [box(s - 1.1, 6.4, s + 1.1, 10.4) for s in spread(0.6, e.n - 0.4, 5, ends=False)], 5.6, deck + 0.9, depth=0.25, behind=dict(win=room | dict(bay=2.1875, w=2.14, seed=0.75), color=(214, 208, 192)), **brick)
    S.face((33.9, 15.8), (25.7, 15.8)).plane(FOOT, deck + 0.9, **brick)
    roof(b, [(23.9, -8), (32.0, -8), (33.9, 15.8), (25.7, 15.8)], deck, 0.9, color=(176, 178, 178), wall=brick["color"], mat=BRICK, coping=(206, 200, 188))
    equipment(d, rect(26, -5, 31, 13), deck, seed=113, density=1.0)
    w = S.face((34.6, -7.6), (36.4, 15.4))
    mids = spread(0, w.n, 4, ends=False)
    w.cut([box(s - 2.0, 0.3, s + 2.0, 4.0) for s in mids], FOOT, 5.75, depth=0.5, behind=dict(win=dict(bay=2.0, storey=3.6875, w=1.9, h=3.5, mull=(0.95, 2.6), frame=(50, 52, 50), glass=(32, 38, 38), use=SHOP + ONE_ROOM, shop=True, level=0.03, seed=0.7), color=(50, 52, 50)), **buff)
    w.moulding([(0, 0), (0.18, 0.05), (0.18, 0.3), (0, 0.35)], 5.4, **buff)
    for s in mids:
        w.awning(s - 2.1, s + 2.1, 3.9, 1.3, 0.8, False, (24, 58, 44))
        w.block(s - 2.1, s + 2.1, 2.86, 2.93, 1.34, 1.3, b=d, color=(60, 255, 120), mat=LIGHTBOX, light=1.6)
    for a, c in (((32.0, -7.6), (34.6, -7.6)), ((36.4, 15.4), (33.8, 15.4))):
        S.face(a, c).plane(FOOT, 5.75, **buff)
    lid(b, [(32.0, -7.6), (34.6, -7.6), (36.4, 15.4), (33.8, 15.4)], 5.65, color=(150, 142, 130))
    railing(d, [(*w.p(0.2, -0.2), 5.75), (*w.p(w.n - 0.2, -0.2), 5.75)], 1.0, 1.5, "bars", (40, 42, 44), step=0.14)
    # Ballroom wing to the north, a pane of glass on rods over the drive, a white porch under it
    low_box(S, (-30.6, 7, 13.0, 17.4), 10.86, brick["color"], (196, 198, 198), 0.35, BRICK)
    canopy = [(-4.0, -25.2), (1.2, -26.4), (8.6, -24.4), (8.8, -16.6), (-3.4, -16.6)]
    ys = (4.75, 4.75, 4.8, 5.0, 5.0)
    b.flat([up(p, y) for p, y in zip(canopy, ys)], [(0, 1, 2, 3, 4), (4, 3, 2, 1, 0)], color=(120, 156, 148), mat=GLASS)
    for u in np.linspace(-3.4, 8.6, 6):
        b.beam((u, 4.66, 24.9), (u, 4.9, 16.6), 0.1, 0.2, color=(190, 194, 194), mat=PAINT)
    for v in (-24.4, -21.6, -18.8):
        b.beam((-3.8, 4.7, -v), (8.7, 4.74, -v), 0.1, 0.16, color=(190, 194, 194), mat=PAINT)
    for u, top_ in ((-2.8, 0.25), (4.6, hall.n / 3)):
        b.beam((u, 4.8, 24.2), hall.at(top_, 10.4, 0.3), 0.14, 0.14, color=(200, 202, 202), mat=METAL)
    for u in (-2.6, 7.6):
        b.beam((u, -0.5, 24.0), (u, 4.7, 24.0), 0.16, 0.16, color=(200, 202, 202), mat=METAL)
    porch = rect(3.4, -19.6, 8.4, -15.0)
    for i, g in enumerate(S.faces((3.4, -19.6, 8.4, -15.0))):
        g.plane(FOOT, 3.6, win=dict(bay=2.5, storey=3.5, w=1.9, h=2.9, mull=(0.95, 0), frame=(220, 220, 216), glass=(40, 46, 48), use=HOTEL + ONE_ROOM, shop=True, level=0.06, seed=0.85) if i in (0, 3) else None, cols=2, rows=1, **white)
    lid(b, porch, 3.6, **white)
    for u in (-2, 1.5, 5):
        d.box((u, 4.5, 21.5), (0.5, 0.06, 2.6), color=(255, 244, 226), mat=LAMP, light=3.0)
    # Café terraces: parasols, tables, a rail towards the street
    for u, v, col in ((25.6, -23.4, (34, 34, 36)), (28.6, -23.9, (34, 34, 36)), (-22, -19, (196, 190, 206)), (-18.5, -20.5, (196, 190, 206)), (-14.6, -19.2, (196, 190, 206)), (-11, -20.6, (196, 190, 206))):
        h = float(S.ground([(u, v)])[0])
        d.lathe([(1.35, h + 2.3), (0.06, h + 2.85), (0.0, h + 2.9)], center=up((u, v), 0), sides=8, color=col, mat=MATTE)
        d.lathe([(1.33, h + 2.28), (0.0, h + 2.82)][::-1], center=up((u, v), 0), sides=8, color=col, mat=MATTE)
        d.beam(up((u, v), h), up((u, v), h + 2.7), 0.06, 0.06, color=(120, 120, 118), mat=METAL)
        d.lathe([(0.5, h + 0.72), (0.5, h + 0.76), (0.0, h + 0.76)], center=up((u, v), 0), sides=8, color=(70, 72, 74), mat=METAL)
    edge = [(22.6, -24.6), (27.0, -26.2), (31.4, -25.6), (34.6, -22.6), (35.6, -17.0)]
    hs = S.ground(edge)
    railing(d, [(u, v, float(h)) for (u, v), h in zip(edge, hs)], 1.0, 1.5, "bars", (150, 152, 152), step=0.16)
    S.place([(-26.6, -15), (14.4, -15), (14.4, -20.4), (23.1, -20.6), (31.2, -20.4), (34.6, -7.6), (36.4, 15.4), (25.8, 17.4), (-30.6, 17.4), (-31, -9), (-26.6, -9)], 36)
    return S


if __name__ == "__main__":
    for fn in (holiday_inn, canopy_hilton, doubletree, garden_inn, hampton, westin):
        s = fn()
        print(s.id, sum(len(i) for i in s.b.i), sum(len(i) for i in s.d.i))
