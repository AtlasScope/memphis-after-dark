"""The cotton trade and what became of it: Cotton Exchange, the houses of Cotton Row, Gayoso House, Barboro and Van Vleet Flats.

Masses and roof steps come from the lidar. The fronts on the west side of Front Street and the east walls of the three blocks of
flats were read from the leaning aerial of June 2025, the backs above Wagner Place from an oblique aerial photograph of 2014, the rest
from photographs. No usable picture was found of the west fronts
between the Cotton Exchange and Gayoso Avenue: their heights and widths are measured, their windows are typical ones.
The five houses of Cotton Row north of the Exchange belong to the riverfront models.
"""
from kit import *
from offices import shopfront

BUFF = {"color": (150, 128, 98), "mat": BRICK}
CREAM = {"color": (206, 196, 172), "mat": STONE}
GRANITE = {"color": (178, 171, 156), "mat": STONE}
TEAL = (30, 48, 54)
SASH = dict(mull=(0, 0.5), bar=0.07, frame=(206, 200, 186), glass=(34, 36, 38), blinds=0.4, use=FLATS, level=0.0095)


def frieze(f, y, s0, s1, out, h, step, b, **kw):
    """Row of small raised blocks: carved bands and dentils, read as texture from the street."""
    for s in np.arange(s0 + step / 2, s1, step):
        f.block(s - step * 0.3, s + step * 0.3, y, y + h, out, 0.0, "tb", b=b, **kw)


# Cotton Exchange -----------------------------------------------------------------------------------------------------------
def cotton_exchange():
    """Twelve floors of 1925: speckled stone below, buff piers with steel sash above. Ten storeys of 3.2 m fit between the
    base, measured on a photograph of the entrance, and the parapet of the lidar; 3.2 m bays counted on all sides."""
    S = Site("cotton_exchange")
    b, d = S.b, S.d
    U0, V0, U1, V1, TOP, EAVE, Y1, ROW = -15.5, -12.0, 16.3, 10.5, 43.15, 41.1, 9.0, 3.21
    steel = dict(mull=(0.7, 0.62), bar=0.07, frame=TEAL, glass=(40, 48, 54), blinds=0.5, use=OFFICE, cool=0.25, level=0.016)
    S_, E, N, W = S.faces((U0, V0, U1, V1))

    def shaft(f, cols, seed, s0=0.0, s1=None, y0=Y1):
        s1 = f.n if s1 is None else s1
        rows = round((EAVE - y0) / ROW)
        f.grid(y0, EAVE, cols, rows, 1.02, 1.05, 0.42, s0, s1, lead=0.14, sill=0.0, win=steel | dict(seed=seed), **BUFF)
        w = (s1 - s0) / cols
        for r in range(1, rows):
            for c in range(cols):  # carved panel under every window
                m = s0 + (c + 0.5) * w
                f.block(m - 0.95, m + 0.95, y0 + ROW * r - 0.92, y0 + ROW * r - 0.1, 0.05, 0.0, "lrtb", b=b, **CREAM)
        f.block(s0, s1, EAVE - ROW - 0.43, EAVE - ROW, 0.26, 0.0, "", b=b, **CREAM)
        # Parapet: a tall pale band with a scalloped edge
        f.block(s0, s1, EAVE - 0.45, EAVE - 0.05, 0.3, 0.0, "", b=b, **CREAM)
        f.plane(EAVE - 0.05, TOP - 0.65, s0, s1, 0.14, **CREAM)
        for c in range(cols):
            m = s0 + (c + 0.5) * w
            f.poly(arched(m, w - 0.5, TOP - 0.7, TOP + 0.05, 0.5, 6), out=0.14, back=-0.2, b=b, **CREAM)
        f.ribs([s0 + k * w for k in range(cols + 1)], EAVE - 0.05, TOP - 0.25, 0.5, 0.24, -0.2, "b", **CREAM)

    W0, W1 = 13.0, 17.4  # the light well in the south wall
    shaft(N, 10, 0.21)
    shaft(W, 7, 0.34)
    shaft(E, 7, 0.47, y0=Y1 + ROW)
    E.plane(FOOT, Y1 + ROW, **BUFF)
    S_.plane(FOOT, Y1, 0, W0, **BUFF)
    S_.plane(FOOT, Y1, W1, S_.n, **BUFF)
    shaft(S_, 4, 0.58, 0.0, W0 + 0.2)
    shaft(S_, 4, 0.62, W1 - 0.2, S_.n)
    # Light well in the south wall, roofed at the fourth floor
    well = [(U0 + W0, V0), (U0 + W0, -7.8), (U0 + W1, -7.8), (U0 + W1, V0)]
    for a, c in zip(well, well[1:]):
        S.face(a, c).plane(FOOT, TOP - 0.4, cols=1 if abs(a[0] - c[0]) < 0.1 else 2, rows=13, win=steel | dict(bay=2.1875, storey=3.21875, w=1.7, h=2.2, seed=0.7), **BUFF)
    low = S.face((U0 + W0, V0 + 0.6), (U0 + W1, V0 + 0.6))
    low.plane(FOOT, 22.6, cols=1, rows=7, win=steel | dict(bay=4.40625, storey=3.4375, w=1.7, h=2.2, seed=0.75), **BUFF)
    lid(b, [well[0], well[1], well[2], well[3]], 22.0, color=TAR)
    # Stone base with arches
    for f, cols, blind in ((N, 10, (6,)), (W, 7, ())):
        w = f.n / cols
        at = [w * (k + 0.5) for k in range(cols)]
        doors = (4, 5) if f is N else (3,)
        holes = [arched(s, 2.3, 0.45 if k not in doors else 0.0, 4.9) for k, s in enumerate(at) if k not in blind]
        glass = dict(win=dict(bay=2.3125, storey=4.4375, w=2.3, h=4.4, lift=0, mull=(0.76, 1.1), bar=0.09, frame=TEAL, glass=(24, 28, 32), blinds=0, shop=True, use=OFFICE + ONE_ROOM, level=0.022, seed=0.8), color=TEAL)
        f.cut(holes, FOOT, 5.7, -0.3, f.n + 0.3, depth=0.55, out=0.3, behind=glass, **GRANITE)
        for k, s in enumerate(at):
            if k in blind:
                f.poly(arched(s, 2.3, 0.4, 4.9), out=0.31, color=(158, 150, 136), mat=STONE)
                f.block(s - 0.9, s + 0.9, 0.5, 2.6, 0.33, 0.3, b=b, color=TEAL, mat=GLASS)
                f.disc(s, 3.9, 0.5, 0.45, 8, b=d, **GRANITE)
            f.poly(arched(s, 3.0, 2.6, 5.25).difference(arched(s, 2.3, 0, 4.9)), out=0.36, back=0.3, **GRANITE)
            f.block(s - 1.15, s + 1.15, 3.62, 3.8, 0.0, -0.25, "lr", b=d, color=TEAL, mat=PAINT)
        f.block(-0.42, f.n + 0.42, 5.7, 6.05, 0.42, 0.0, "", b=b, **GRANITE)
        frieze(f, 5.72, 0.3, f.n - 0.3, 0.47, 0.28, 0.42, d, **GRANITE)
        # First floor: wide windows between pairs of thin columns, blank panels at the far end of Union Avenue
        blank = range(6, 10) if f is N else ()
        openings = [(s, 1.85) for k, s in enumerate(at) if k not in blank]
        end = at[6] - w / 2 if f is N else f.n
        f.bays(6.05, 8.65, openings, 1, 0.3, 0.45, -0.26, end if blank else f.n + 0.26, out=0.26, lead=0.0, sill=0.3, win=dict(mull=(0.62, 0.8), bar=0.07, frame=TEAL, glass=(36, 42, 46), blinds=0.6, seed=0.9, level=0.016), **GRANITE)
        if blank:
            f.block(end, f.n + 0.26, 6.05, 8.65, 0.26, 0.0, "tb", b=b, **GRANITE)
            for k in blank:
                f.block(at[k] - 0.85, at[k] + 0.85, 6.35, 8.3, 0.31, 0.26, b=d, color=(188, 181, 166), mat=STONE)
        for k in range(cols + 1):
            for o in (-0.27, 0.27) if 0 < k < cols else ((0.3,) if k == 0 else (-0.3,)):
                s = k * w + o
                b.lathe([(0.17, 0), (0.12, 0.25), (0.13, 0.9), (0.1, 2.1), (0.18, 2.35), (0.18, 2.5)], center=f.at(s, 6.1, 0.38), sides=6, **GRANITE)
                f.block(s - 0.17, s + 0.17, 5.45, 5.75, 0.52, 0.3, "t", b=d, **GRANITE)
        f.moulding([(0.26, 0), (0.36, 0.05), (0.36, 0.25), (0.62, 0.4), (0.62, 0.55), (0.3, 0.6), (0.0, 0.6)], 8.65, -0.36, f.n + 0.36, **GRANITE)
    for a, c in (((U1 + 0.3, V1), (U1 + 0.3, V1 + 0.3)), ((U1, V1), (U1 + 0.3, V1)), ((U0 - 0.3, V0 - 0.3), (U0, V0 - 0.3)), ((U0, V0 - 0.3), (U0, V0))):
        S.face(a, c).plane(FOOT, 9.0, **GRANITE)
    # Entrance on Union Avenue: brass doors under a steel canopy
    w = N.n / 10
    m = 5 * w
    for s in (4.5 * w, 5.5 * w):
        N.plane(0.0, 2.6, s - 1.12, s + 1.12, -0.12, color=(186, 140, 62), mat=METAL)
        for o in (-0.52, 0.52):
            N.block(s + o - 0.36, s + o + 0.36, 0.25, 2.25, -0.1, -0.12, b=b, color=(26, 24, 22), mat=GLASS, light=0.02, prog=WITH_LAMPS)
            N.block(s + o * 0.18 - 0.03, s + o * 0.18 + 0.03, 0.8, 1.7, -0.02, -0.1, b=d, color=(206, 164, 84), mat=METAL)
    N.block(m - 3.6, m + 4.6, 2.75, 3.35, 2.6, 0.3, b=b, color=TEAL, mat=PAINT)
    N.block(m - 3.4, m + 4.4, 2.7, 2.75, 2.4, 0.4, b=b, color=(255, 236, 206), mat=LAMP, light=0.12)
    for s in np.linspace(m - 3.2, m + 4.2, 7):
        N.disc(s, 3.05, 0.09, 2.66, 8, b=d, color=(172, 180, 178), mat=METAL)
    for s in (m - 2.4, m + 0.5, m + 3.4):
        d.beam(N.at(s, 3.35, 2.4), N.at(s, 5.2, 0.3), 0.04, 0.04, color=(70, 78, 80), mat=METAL)
    N.block(m - 0.62, m + 0.62, 1.95, 2.35, 0.36, 0.3, b=d, color=(40, 28, 26), mat=METAL)
    N.text(m, 2.19, "COTTON EXCHANGE", 0.1, 0.37, d, font="cinzel", weight=700, depth=0.0, color=(214, 178, 108), mat=PAINT)
    N.text(m, 2.03, "BUILDING", 0.1, 0.37, d, font="cinzel", weight=700, depth=0.0, color=(214, 178, 108), mat=PAINT)
    N.text(m, 1.5, "65", 0.3, 0.31, d, font="playfair-display", weight=700, depth=0.02, color=(196, 160, 90), mat=METAL)
    # Museum banner on the corner of Front Street
    W_ = S.face((U0 - 0.4, V1 - 0.6), (U0 - 1.5, V1 - 0.6))
    for f, s in ((W_, 0.55), (S.face((U0 - 1.5, V1 - 0.55), (U0 - 0.4, V1 - 0.55)), 0.55)):
        f.plane(5.9, 8.4, 0, 1.1, 0.03, color=(112, 32, 36), mat=MATTE)
        for k, t in enumerate(("COTTON", "MUSEUM")):
            f.text(s, 7.3 - 0.42 * k, t, 0.2, 0.045, d, font="anton", depth=0.0, color=(236, 230, 214), mat=PAINT, light=0.02, prog=WITH_LAMPS)
    d.beam(up((U0 - 1.6, V1 - 0.58), 8.42), up((U0, V1 - 0.58), 8.42), 0.05, 0.05, color=(40, 40, 42), mat=METAL)
    # Roofs: a low ring, the raised attic, the machine house
    ring = rect(U0, V0, U1, V1)
    shape = Polygon(ring).difference(Polygon(well))
    lid(b, shape.buffer(-0.3), 42.25, color=(196, 192, 184))
    upright(b, grow(ring, -0.35), 42.25, TOP - 0.1, inward=True, color=(150, 128, 98), mat=BRICK, ao=0.8)
    attic = rect(-12.6, -8.4, 13.0, 8.5)
    for f in S.faces(attic):
        f.plane(42.2, 46.75, cols=round(f.n / 2.12), win=steel | dict(bay=2.125, storey=4.53125, w=1.15, h=1.7, mull=(0.575, 0.85), seed=0.83), rows=1, **BUFF)
    roof(b, attic, 46.35, 0.4, 0.3, (186, 182, 174), (150, 128, 98), BRICK, coping=(190, 182, 164))
    solid(b, rect(-3.5, -7.7, 3.7, 4.9), 46.3, 50.2, top_kw=dict(color=(150, 146, 138), mat=MATTE), **BUFF)
    screen = rect(-4.1, -4.6, 4.2, 2.4)  # a wall round the plant on top of it
    upright(b, screen, 46.3, 53.9, **BUFF)
    upright(b, grow(screen, -0.3), 50.2, 53.9, inward=True, **BUFF)
    sweep(b, screen, [(-0.3, 0), (-0.3, 0.1), (0.05, 0.1), (0.05, 0)], 53.9, **CREAM)
    equipment(d, attic, 46.35, 41, 0.35, keep=[rect(-5, -8, 5, 7)])
    S.place(ring, 46.7)
    return S


# Cotton Row ----------------------------------------------------------------------------------------------------------------
def lot(S, u0, v0, u1, v1, steps, foot, wall, cover, parapet=0.45, south=None, north=None):
    """Party walls and roofs of one deep house: steps are (end along u, roof height) from the west. The walls stand two
    centimetres outside the front's own edges, so that the two never share a plane. south=False, north=False leave that wall out."""
    b, u, e = S.b, u0, 0.02
    last = None
    for u2, y in steps:
        if south is not False:
            S.face((u, v0 - e), (u2, v0 - e)).plane(foot, y + parapet, **(south or wall))
        if north is not False:
            S.face((u2, v1 + e), (u, v1 + e)).plane(foot, y + parapet, **(north or wall))
        lid(b, rect(u, v0, u2, v1), y, color=cover, mat=MATTE)
        for a, c in (((u2, v0 + 0.3), (u, v0 + 0.3)), ((u, v1 - 0.3), (u2, v1 - 0.3))):
            S.face(a, c).plane(y, y + parapet, ao=0.8, **wall)
        for v in (v0 - e, v1 - 0.3):
            lid(b, rect(u, v, u2, v + 0.3 + e), y + parapet, color=(150, 144, 134), mat=CONCRETE)
        if last is not None:
            a, c = ((u, v1), (u, v0)) if y > last else ((u, v0), (u, v1))
            S.face(a, c).plane(min(y, last), max(y, last) + parapet, **wall)
        u, last = u2, y
    S.clear(rect(u0, v0, u1, v1), 0.3)


def house(f, top, eave, cols, rows, y1, wall, trim, seed, shop=(38, 36, 34), arch=0.0, pier=1.0, belt=1.5, frame=(66, 62, 58), blinds=0.35, brackets=True, deep=0.7, use=FLATS):
    """An old commercial front: glass and iron below, masonry with sash windows above, a bracketed cornice on top."""
    b, d = f.b, f.d
    shopfront(f, 0.7, f.n - 0.7, 0.0, y1 - 0.75, 2.6, -0.55, shop, 0.022, seed)
    for a, c in ((0, 0.7), (f.n - 0.7, f.n)):
        f.block(a, c, FOOT, y1, 0.08, -0.55, "b", b=b, **trim)
    n = max(1, round((f.n - 1.4) / 2.9))
    f.ribs([0.7 + (f.n - 1.4) / n * k for k in range(1, n)], FOOT, y1 - 0.75, 0.22, 0.0, -0.3, "tb", color=shop, mat=PAINT)
    f.block(0, f.n, y1 - 0.75, y1 - 0.1, 0.05, -0.55, "l r", b=b, color=shop, mat=PAINT)
    f.block(0, f.n, y1 - 0.1, y1 + 0.15, 0.22, 0.0, "", b=b, **trim)
    f.plane(FOOT, 0.0, 0.7, f.n - 0.7, -0.2, color=(120, 116, 108), mat=CONCRETE)
    f.grid(y1 + 0.15, eave, cols, rows, pier, belt, 0.32, lead=0.06, sill=0.55, win=dict(mull=(0, 0.5), bar=0.08, frame=frame, glass=(34, 36, 38), blinds=blinds, arch=arch, seed=seed, use=use, level=0.0095), **wall)
    w, h = f.n / cols, (eave - y1 - 0.15) / rows
    for r in range(rows):  # sills and lintels
        for c in range(cols):
            m, y = (c + 0.5) * w, y1 + 0.15 + r * h
            q = (w - pier) / 2 + 0.14
            f.block(m - q, m + q, y + belt * 0.55 - 0.16, y + belt * 0.55, 0.12, 0.0, "b", b=d, **trim)
            if arch:
                f.poly(arched(m, w - pier + 0.36, y + h - belt * 0.45 - 0.5, y + h - belt * 0.45 + 0.24, 0.3, 6).difference(arched(m, w - pier + 0.02, y, y + h - belt * 0.45 + 0.04, 0.24, 6)), out=0.12, back=0.0, b=d, **trim)
            else:
                f.block(m - q, m + q, y + h - belt * 0.45, y + h - belt * 0.45 + 0.24, 0.1, 0.0, "", b=d, **trim)
    f.plane(eave, top, **wall)
    f.moulding([(0, -0.75), (0.1, -0.72), (0.1, -0.5), (deep * 0.45, -0.42), (deep, -0.12), (deep, 0.06), (0.0, 0.1), (-0.3, 0.1)], top, **trim)
    if brackets:
        for s in np.arange(0.35, f.n, 1.05):
            f.block(s - 0.1, s + 0.1, top - 1.05, top - 0.3, deep * 0.5, 0.0, "t", b=d, **trim)


def back(f, foot, top, cols, rows, wall, seed, w=1.4, h=2.2, frame=(60, 58, 56), balcony=0, sill=0.0, rail=(24, 24, 26)):
    """Rear towards the river: large panes for the flats, steel balconies where the plans show them."""
    storey = (top - foot) / rows
    f.plane(FOOT + min(0, foot) - 1.0, foot, **wall)
    f.plane(foot, top, cols=cols, rows=rows, win=dict(bay=round(f.n / cols * 32) / 32, storey=round(storey * 32) / 32, w=w, h=h, lift=sill, mull=(w / 3, h / 3), bar=0.06, frame=frame, glass=(36, 40, 44), blinds=0.25, seed=seed, use=FLATS, level=0.0095), **wall)
    for r in range(1, rows) if balcony else ():
        y = foot + storey * r
        for c in range(cols):
            m = f.n / cols * (c + 0.5)
            f.block(m - w / 2 - 0.35, m + w / 2 + 0.35, y + 0.05, y + 0.18, balcony, 0.0, b=f.b, color=rail, mat=PAINT)
            q = [(*f.p(m + s * (w / 2 + 0.33), o), y + 0.18) for s, o in ((-1, 0.0), (-1, balcony), (1, balcony), (1, 0.0))]
            railing(f.d, q, 1.05, 1.4, "bars", color=rail)


def cotton_row():
    """Fifteen houses on both sides of Front Street from Union Avenue to the garden beside the AutoZone building."""
    S = Site("cotton_row")
    b, d = S.b, S.d
    red, brown, pink, tan = ({"color": c, "mat": BRICK} for c in ((140, 72, 54), (106, 70, 56), (142, 100, 84), (164, 138, 108)))
    cream, white, dark = ({"color": c, "mat": PAINT} for c in ((206, 184, 136), (214, 212, 206), (58, 40, 38)))
    stone, lime = {"color": (190, 178, 156), "mat": STONE}, {"color": (176, 166, 148), "mat": STONE}
    # West side, from the north. Their backs stand 6.5 m lower, on Wagner Place
    W = -45.2
    rear = lambda v0, v1, u: S.face((u, v1), (u, v0))
    east = lambda v0, v1, u=W: S.face((u, v0), (u, v1))
    # Timpani and Memphis Tourism stand inside the block along Union Avenue
    lot(S, -87.4, 55.3, -73.6, 86.0, [(-73.6, 9.5)], -5.5, brown, (176, 174, 170), south=False, north=False)
    lot(S, -73.6, 55.3, -58.0, 86.0, [(-58.0, 9.9)], -5.0, red, (204, 200, 192), south=False, north=False)
    house(S.face((-73.6, 86.0), (-87.4, 86.0)), 10.2, 9.3, 5, 2, 1.6, brown, lime, 0.12, arch=0.25)
    house(S.face((-58.0, 86.0), (-73.6, 86.0)), 11.4, 10.4, 5, 2, 1.9, red, stone, 0.18)
    back(S.face((-87.4, 55.3), (-73.6, 55.3)), -3.0, 9.4, 4, 3, brown, 0.2)
    back(S.face((-73.6, 55.3), (-58.0, 55.3)), -2.4, 9.8, 5, 3, red, 0.22)
    # Farmhouse: a cream front with a plain gable wall behind
    lot(S, -117.6, 21.7, W, 35.7, [(-116.0, 8.3), (-104.0, 11.6), (-88.0, 10.2), (W, 9.1)], -8.0, tan, (208, 205, 198))
    house(east(21.7, 35.7), 10.4, 9.3, 5, 1, 4.6, cream, {"color": (216, 204, 172), "mat": PAINT}, 0.3, shop=(52, 60, 58), pier=1.3)
    back(rear(21.7, 35.7, -117.6), -5.6, 8.6, 5, 4, red, 0.33, w=1.2, h=2.0)
    # Joseph N. Oliver Building: the tall one, with red bays in a cream front and bare brick flanks
    v0, v1 = -0.9, 19.7
    flank = {"color": (112, 62, 50), "mat": BRICK}
    lot(S, -118.6, v0, W, v1, [(-102.5, 24.7), (-78.0, 26.1), (W, 24.8)], -8.0, flank, (204, 201, 194), 0.5)
    f = east(v0, v1)
    k = f.n / 19.2  # places along this front and the next two were read from photographs, their full widths from the lidar
    limewall = {"color": (186, 170, 142), "mat": STONE}
    maroon = {"color": (122, 38, 30), "mat": PAINT}
    f.cut([arched(9.6 * k, 5.6, 0.0, 4.9, 1.2), box(1.4 * k, 0.0, 4.6 * k, 4.2), box(14.6 * k, 0.0, 17.8 * k, 4.2)], FOOT, 5.8, depth=0.9, behind=dict(win=dict(bay=3.1875, storey=4.1875, w=3.1, h=4.0, mull=(1.0, 1.1), bar=0.1, frame=(100, 34, 28), glass=(26, 28, 30), shop=True, use=SHOP, level=0.02, seed=0.4), color=(100, 34, 28)), **limewall)
    f.block(0, f.n, 5.8, 6.25, 0.3, 0.0, "", b=b, **stone)
    y0, y1 = 6.25, 17.2
    sash = SASH | dict(frame=(150, 142, 126))
    for a, c, m in ((0.0, 4.9 * k, 2.3 * k), (14.3 * k, f.n, 16.9 * k)):
        f.strips(y0, y1, [m], 1.3125, sash | dict(bay=1.3125, storey=3.65625, w=0.9, h=1.7, seed=0.42), 3, a, c, **limewall)
    f.plane(y0, y1, 7.0 * k, 12.2 * k, cols=2, rows=3, win=sash | dict(bay=2.59375, storey=3.65625, w=1.5, h=1.9, mull=(0.75, 0.95), seed=0.44), **limewall)
    for m in (5.95 * k, 13.25 * k):  # two tall bays with red frames
        w = 1.05 * k
        q = [f.p(m - w), f.p(m - 0.6, 0.75), f.p(m + 0.6, 0.75), f.p(m + w)]
        for a, c in zip(q, q[1:]):
            g = S.face(a, c)
            g.grid(y0 + 0.5, y1 - 0.4, 1, 3, 0.24, 1.25, 0.1, lead=0.0, win=dict(mull=(0, 1.1), frame=(100, 34, 28), glass=(44, 46, 48), blinds=0.7, seed=0.46, use=OFFICE, level=0.014), **maroon)
        lid(b, q, y1 - 0.4, **maroon)
        lid(b, q, y0 + 0.5, down=True, **maroon)
        f.plane(y0, y0 + 0.5, m - w, m + w, **limewall)
        f.plane(y1 - 0.4, y1, m - w, m + w, **limewall)
    f.block(0, f.n, 17.2, 17.6, 0.25, 0.0, "", b=b, **stone)
    f.plane(17.6, 21.0, cols=8, rows=1, win=sash | dict(bay=2.40625, storey=3.40625, w=1.1, h=1.8, seed=0.48), **limewall)
    for m in (0.9 * k, 4.6 * k, 14.6 * k, 18.3 * k):
        f.block(m - 0.55, m + 0.55, 18.2, 20.3, 0.08, 0.0, "", b=b, **maroon)
    f.moulding([(0, -0.6), (0.2, -0.5), (0.2, -0.2), (0.95, 0.15), (0.95, 0.4), (0.0, 0.5)], 21.0, **stone)
    for s in np.arange(0.5, f.n, 0.95):
        f.block(s - 0.12, s + 0.12, 20.3, 21.0, 0.7, 0.0, "", b=d, **stone)
    f.plane(21.5, 25.3, **limewall)
    f.ribs(spread(0.6, f.n - 0.6, 7), 21.5, 25.6, 0.7, 0.15, 0.0, "b", **stone)
    f.block(0, f.n, 25.3, 25.65, 0.25, -0.4, "", b=b, **stone)
    f = rear(v0, v1, -118.6)  # a blank brick cliff above the railway: a shop floor, a stair tower, five small openings on top
    f.plane(-3.0, 25.2, **flank)
    f.grid(-6.4, -3.0, 5, 1, 0.9, 0.7, 0.4, lead=0.05, sill=0.1, foot=-8.0, win=dict(mull=(1.0, 2.0), bar=0.09, frame=(40, 40, 42), glass=(26, 28, 30), shop=True, use=SHOP, level=0.016, seed=0.52), color=(84, 52, 46), mat=BRICK)
    f.plane(-8.0, -6.3, out=-0.05, **flank)
    for s in np.linspace(3.5, f.n - 3.0, 5):
        f.block(s - 0.45, s + 0.45, 21.3, 22.4, 0.02, 0.0, "lrtb", b=b, color=(30, 28, 27), mat=GLASS)
    f.awning(1.2, 8.4, -3.3, 1.5, 0.8, False, (38, 92, 150), b=b)
    f.block(0.0, 3.4, 25.2, 27.6, 0.0, -4.5, "b", b=b, **flank)
    # Stewart: glass front in a dark red iron frame
    v0, v1 = -8.5, -0.9
    lot(S, -117.0, v0, W, v1, [(-104.0, 11.5), (-68.0, 12.0), (W, 14.8)], -8.0, red, (198, 196, 190))
    f = east(v0, v1)
    shopfront(f, 0.4, f.n - 0.4, 0.0, 4.3, 2.4, -0.5, (74, 72, 70), 0.022, 0.55)
    f.block(0, f.n, 4.3, 6.0, 0.1, -0.5, "", b=b, color=(146, 144, 138), mat=STONE)
    iron = {"color": (74, 30, 28), "mat": PAINT}
    f.bays(6.0, 15.0, [(m * f.n / 8.9, w * f.n / 8.9) for m, w in ((1.55, 1.9), (4.45, 2.9), (7.35, 1.9))], 2, 0.5, 0.35, lead=0.12, sill=0.5, win=dict(mull=(0.62, 1.15), bar=0.12, frame=(206, 204, 196), glass=(64, 66, 66), blinds=0.95, seed=0.57, use=OFFICE, level=0.012), **iron)
    f.plane(15.0, 16.3, **iron)
    f.moulding([(0, -0.5), (0.15, -0.45), (0.15, -0.2), (0.55, 0.05), (0.55, 0.25), (0, 0.3)], 16.2, **iron)
    f.plane(FOOT, 0.0, color=(120, 116, 108), mat=CONCRETE)
    back(rear(v0, v1, -117.0), -5.5, 11.9, 3, 5, red, 0.58, w=1.8, h=2.2)
    # Vergos: white painted, a triple window between two single ones
    v0, v1 = -19.4, -8.5
    lot(S, -119.4, v0, W, v1, [(-117.0, 9.3), (-66.0, 14.0), (W, 15.5)], -8.0, pink, (128, 132, 134), south={"color": (188, 172, 146), "mat": PAINT})
    f = east(v0, v1)
    shopfront(f, 0.7, f.n - 0.7, 0.0, 4.4, 2.5, -0.5, (44, 46, 46), 0.022, 0.6)
    for a, c in ((0, 0.7), (f.n - 0.7, f.n)):
        f.block(a, c, FOOT, 5.2, 0.08, -0.5, "b", b=b, **white)
    f.block(0, f.n, 4.4, 5.2, 0.1, -0.5, "", b=b, **white)
    f.bays(5.2, 15.6, [(m * f.n / 8.9, w * f.n / 8.9) for m, w in ((1.35, 0.95), (4.45, 2.9), (7.55, 0.95))], 3, 1.45, 0.3, lead=0.08, sill=0.5, win=dict(mull=(0.95, 1.0), bar=0.1, frame=(86, 48, 38), glass=(36, 38, 40), blinds=0.3, seed=0.62, use=OFFICE, level=0.012), **white)
    f.plane(15.6, 16.9, **white)
    f.moulding([(0, -0.7), (0.12, -0.6), (0.12, -0.3), (0.6, 0.0), (0.6, 0.2), (-0.3, 0.25)], 16.8, color=(82, 56, 46), mat=PAINT)
    f.plane(FOOT, 0.0, color=(120, 116, 108), mat=CONCRETE)
    f = rear(v0, v1, -119.4)
    back(f, -5.5, 9.7, 3, 4, tan, 0.64, w=1.9, h=2.2)
    f.block(0.4, f.n - 0.4, 5.6, 5.8, 1.6, 0.0, b=b, color=(40, 42, 42), mat=PAINT)
    f.awning(0.3, f.n - 0.3, 9.4, 1.7, 0.9, False, (34, 84, 62), b=b)
    S.face((-117.0, v1), (-117.0, v0)).plane(9.3, 14.45, out=0.03, cols=3, rows=1, win=dict(bay=2.96875, storey=5.0, w=1.9, h=2.4, seed=0.65, use=FLATS), **tan)
    # Barton Flats: tan arches on Front Street, red with steel balconies towards the river
    v0, v1 = -38.3, -27.3
    lot(S, -117.4, v0, W, v1, [(-108.0, 10.9), (-94.0, 13.4), (W, 12.4)], -8.0, red, (140, 142, 142), south=False)
    f = east(v0, v1)
    house(f, 12.9, 11.4, 5, 2, 4.3, tan, lime, 0.7, shop=(46, 34, 30), arch=0.4, pier=0.75, belt=1.3)
    painted = {"color": (124, 34, 36), "mat": PAINT}
    f = S.face((-117.4, v0), (W, v0))
    f.strips(-5.0, 10.0, [2.2, 5.6, 9.2, 14.4, 17.4, 20.4, 26.0, 29.4, 32.8, 39.0, 42.4, 45.8, 52.0, 55.4, 58.8, 65.0, 68.4], 1.3125, dict(bay=1.3125, storey=3.75, w=1.05, h=2.1, mull=(0, 1.05), bar=0.12, frame=(206, 202, 194), glass=(40, 44, 48), blinds=0.4, seed=0.73, use=FLATS, level=0.0095), 4, **painted)
    f.plane(-8.0, -5.0, **painted)
    for s0, s1, y in ((0.0, 9.4, 11.35), (9.4, 23.4, 13.85), (23.4, f.n, 12.85)):
        f.plane(10.0, y, s0, s1, **painted)
    f = rear(v0, v1, -117.4)
    f.plane(-8.0, -5.0, **tan)
    f.grid(-5.0, 10.0, 2, 4, 1.3, 1.0, 0.3, lead=0.12, sill=0.4, win=dict(mull=(0.62, 0.7), bar=0.06, frame=(52, 54, 56), glass=(48, 54, 58), blinds=0.3, seed=0.72, use=FLATS, level=0.0095), **painted)
    f.plane(10.0, 11.4, **tan)
    f.moulding([(0, 0), (0.25, 0.1), (0.25, 0.3), (-0.3, 0.32)], 11.3, color=(120, 60, 50), mat=PAINT)
    for r in range(1, 4):
        for m in (f.n * 0.25, f.n * 0.75):
            y = -5.0 + 3.75 * r + 0.35
            f.block(m - 1.9, m + 1.9, y - 0.12, y, 1.35, 0.0, b=b, color=(30, 30, 32), mat=PAINT)
            railing(d, [(*f.p(m + s, o), y) for s, o in ((-1.88, 0.0), (-1.88, 1.33), (1.88, 1.33), (1.88, 0.0))], 1.05, 1.3, "bars", color=(30, 30, 32))
            for s in (-1.6, 1.6):
                d.beam(f.at(m + s, y - 0.1, 1.2), f.at(m + s, y - 1.0, 0.05), 0.06, 0.06, color=(30, 30, 32), mat=PAINT)
    S.face((-104.0, v1), (-107.4, v1)).block(0, 3.4, -8.0, 15.0, 0.7, 0.0, b=b, **tan)
    # Raised garden between Vergos and Barton with a passage beside it, garage doors under it on Wagner Place
    n0, n1, y = -25.7, -19.4, -2.55
    f = S.face((-117.6, n1), (-117.6, v1))
    f.cut([box(0.5, -6.4, 3.0, -4.0), box(3.5, -6.4, 6.0, -4.0), arched(7.1, 1.0, -6.4, -4.2)], -8.0, y, depth=0.5, behind=dict(color=(70, 62, 56), mat=WOOD), **red)
    lid(b, rect(-117.6, n0, W - 1.6, n1), y, color=(132, 86, 72), mat=BRICK)
    for bed in (rect(-116.8, n0 + 0.5, -102, -23.4), rect(-99, -21.3, -76, n1 - 0.1), rect(-72, n0 + 0.5, -55, -22.6)):
        solid(b, bed, y, y + 0.4, color=(120, 72, 58), mat=BRICK, top_kw=dict(color=(66, 84, 46), mat=PLANTING))
    S.face((-117.6, n0), (W - 1.6, n0)).block(0, 70.6, -8.0, y + 0.95, 0.0, -0.25, "lr", b=b, **red)
    f = S.face((W - 1.2, v1), (W - 1.2, n1))
    f.block(0, f.n, FOOT, 2.3, 0.0, -0.4, "", b=b, **red)
    # East side of Front Street. Street fronts are typical ones for the row
    U = -23.5
    west = lambda v0, v1: S.face((U, v1), (U, v0))
    alley = lambda v0, v1, u: S.face((u, v0), (u, v1))
    for v0, v1, y, cover, args in (
        (44.8, 51.4, 8.9, (196, 192, 184), dict(cols=3, rows=1, wall=pink, trim=stone, seed=0.8, shop=(34, 52, 46))),
        (37.8, 44.8, 9.1, (200, 196, 188), dict(cols=3, rows=1, wall=red, trim=lime, seed=0.82, arch=0.35, shop=(40, 38, 36))),
        (30.0, 37.8, 9.2, (206, 203, 196), dict(cols=3, rows=1, wall=brown, trim=stone, seed=0.84, shop=(58, 34, 30))),
        (23.0, 30.0, 12.0, (116, 46, 42), dict(cols=3, rows=2, wall=red, trim=cream, seed=0.86, arch=0.35, shop=(30, 40, 52)))):
        lot(S, U, v0, 6.8, v1, [(6.8, y)], FOOT, args["wall"], cover)
        house(west(v0, v1), y + 1.0, y + 0.1, y1=4.3, **args)
        back(alley(v0, v1, 6.8), 0.3, y + 0.4, 2, 2 if y < 10 else 3, args["wall"], args["seed"], w=1.1, h=1.9)
    for p, y in (((-15.5, 41.0), 9.1), ((-7.5, 41.0), 9.1)):
        b.box(up(p, y + 0.45), (4.4, 0.9, 2.0), color=(70, 82, 104), mat=GLASS, skip=("-y",))
    b.box(up((-3.0, 25.6), 12.7), (6.6, 1.4, 3.0), color=(206, 204, 198), mat=MATTE, skip=("-y",))
    b.box(up((-15.0, 25.8), 12.4), (6.0, 0.9, 2.6), color=(150, 78, 74), mat=GLASS, skip=("-y",))
    # Union Commons along the alley, with a yard in its middle
    for v0, v1 in ((29.8, 53.0), (59.2, 86.4)):
        r = rect(8.6, v0, 17.9, v1)
        for i, f in enumerate(S.faces(r)):
            f.plane(FOOT, 11.8, win=SASH | dict(bay=3.0, storey=3.3125, w=1.4, h=1.9, seed=0.9 + 0.01 * i), rows=4, **brown)
        roof(b, r, 11.2, 0.6, 0.3, (200, 197, 190), (106, 70, 56), BRICK, coping=(176, 166, 148))
    S.clear(rect(8.6, 29.8, 17.9, 86.4), 0.4)  # both halves at once: the map holds them as one house
    for y in (3.3, 6.6, 9.9):
        d.box(up((13.2, 56.1), y), (6.0, 0.15, 6.2), color=(70, 72, 74), mat=METAL)
    # AutoZone's old offices: Formanek and Johnson behind one alley, Perkins-Golden with its gravel roof
    lot(S, U, -8.2, 22.7, 6.0, [(-16.0, 16.8), (-7.0, 18.0), (6.0, 12.3), (22.7, 11.2)], -3.0, brown, (206, 203, 196), 0.6)
    house(west(-8.2, 6.0), 19.0, 17.6, 5, 3, 4.6, brown, stone, 0.88, arch=0.35, shop=(48, 34, 30), use=OFFICE)
    back(alley(-8.2, 6.0, 22.7), -0.6, 11.6, 5, 4, brown, 0.89, w=1.1, h=1.9)
    v = np.array([(3.6, -5.6), (13.6, -2.2), (12.6, 1.0), (2.6, -2.4)])
    solid(b, v, 11.2, 14.2, top_kw=dict(color=(66, 82, 108), mat=GLASS), color=(120, 128, 134), mat=CLADDING)
    lot(S, U, -27.0, 22.7, -8.2, [(-7.0, 15.3), (22.7, 9.4)], -3.0, red, (208, 205, 198), 0.5)
    house(west(-27.0, -8.2), 16.6, 15.4, 7, 3, 4.6, red, cream, 0.92, shop=(34, 36, 38), use=OFFICE, blinds=0.5)
    back(alley(-27.0, -8.2, 22.7), -0.8, 9.6, 8, 3, red, 0.93, w=1.2, h=1.9)
    lot(S, U, -37.3, 22.7, -27.0, [(22.7, 11.2)], -3.0, tan, (170, 154, 126), 0.5)
    house(west(-37.3, -27.0), 12.6, 11.5, 4, 2, 4.4, tan, lime, 0.95, arch=0.3, shop=(56, 44, 36), use=OFFICE)
    back(alley(-37.3, -27.0, 22.7), -0.8, 11.4, 4, 3, tan, 0.96, w=1.1, h=1.9)
    f = S.face((U, -37.3), (22.7, -37.3))
    f.strips(1.2, 8.6, spread(3.0, f.n - 3.0, 11), 1.3125, SASH | dict(bay=1.3125, storey=3.6875, w=1.2, h=2.0, seed=0.97, use=OFFICE), 2, out=0.02, **tan)
    for i, (r, y, seed) in enumerate(((rect(-112, 2, -50, 18), 24.8, 11), (rect(-5, -26, 21, -10), 9.4, 12), (rect(-20, -36, 20, -28), 11.2, 13), (rect(-100, 25, -50, 34), 9.4, 14), (rect(-5, -7, 2, 5), 12.3, 15), (rect(-112, -36, -50, -29), 12.4, 16), (rect(-115, -16, -50, -10), 14.4, 17))):
        equipment(d, r, y, seed, 0.12)
    S.place(rect(-119.4, -38.3, W, 35.7), 24, clear=False)
    return S


# Gayoso House --------------------------------------------------------------------------------------------------------------
def gayoso_house():
    """The old Gayoso Hotel: five storeys of orange brick round a court open to Front Street."""
    S = Site("gayoso_house")
    b, d = S.b, S.d
    wall, trim = {"color": (158, 82, 62), "mat": BRICK}, {"color": (212, 188, 142), "mat": STONE}
    base = {"color": (134, 66, 54), "mat": BRICK}
    ring = [(-23, -33), (22.6, -33), (22.6, 32.8), (-23, 32.8), (-23, 17.6), (5.2, 17.6), (7.6, 15.2), (7.6, 9.2), (5.4, 6.8), (5.4, -8.6), (7.6, -11.0), (7.6, -17.4), (5.2, -19.8), (-23, -19.8)]
    COURT = 1.1
    for i, f in enumerate(S.faces(ring)):
        inside = 4 <= i <= 12 and f.n > 0
        pair = max(1, round(f.n / 3.6))
        win = SASH | dict(bay=1.0, w=0.96, mull=(0, 0.95), bar=0.09, frame=(214, 202, 176), glass=(36, 38, 40), blinds=0.6)
        w = f.n / pair
        at = [(k + 0.5) * w + o for k in range(pair) for o in ((-0.74, 0.74) if w > 3.0 else (0.0,))]
        seed = 0.1 + 0.05 * i
        foot = COURT if inside else 0.0
        if inside:
            f.plane(FOOT, 3.65, **base)
        else:  # taller openings along the streets
            f.grid(-0.6 if i in (0, 3, 13) else -1.6, 3.65, pair, 1, w - 2.2, 1.5, 0.3, lead=0.03, sill=0.62, foot=FOOT - 1.4, win=dict(mull=(0.73, 1.6), bar=0.08, frame=(96, 60, 50), glass=(30, 32, 34), blinds=0.3, seed=seed, use=SHOP if i == 0 else HOUSE, level=0.012), **base)
            f.plane(FOOT - 1.4, -0.5, out=-0.02, **base)
        f.strips(3.65, 11.35, at, 1.0, win | dict(storey=3.84375, h=2.0, lift=0.02, seed=seed), 2, **wall)
        f.strips(11.35, 20.95, at, 1.0, win | dict(storey=3.1875, h=1.85, lift=0.0, seed=seed + 0.02), 3, cell=(0, 2), **wall)
        f.rails([3.5, 7.5, 11.25], 0.16, 0.09, b=b, **trim)
        for y in (4.6, 8.44, 12.02, 15.22, 18.42):
            hh = 2.0 if y < 11 else 1.85
            for k in range(pair):
                m, s = (k + 0.5) * w, 1.36 if w > 3.0 else 0.62
                f.block(m - s, m + s, y + hh - 0.02, y + hh + 0.27, 0.07, 0.0, "", b=d, **trim)
                f.block(m - s, m + s, y - 0.15, y, 0.12, 0.0, "", b=d, **trim)
        f.plane(20.95, 21.4, **trim)
        for s in np.arange(0.4, f.n, 0.8):
            f.block(s - 0.1, s + 0.1, 20.85, 21.35, 0.62, 0.0, "t", b=d, **trim)
    sweep(b, ccw(ring), [(0, 20.0), (0.12, 20.05), (0.12, 20.25), (0.05, 20.3), (0.05, 20.8), (0.25, 20.95), (0.25, 21.3), (0.95, 21.45), (0.95, 21.65)], 0, **trim)
    sweep(b, ccw(ring), [(0.95, 21.65), (0.98, 21.85), (-0.35, 22.15), (-0.35, 21.5)], 0, color=(136, 52, 44), mat=PAINT)
    lid(b, grow(ccw(ring), -0.35), 21.5, color=(200, 197, 190))
    for i, p in enumerate(((-15, 26), (-5, 27), (4, 25), (13, 26), (-14, -26), (-4, -27), (6, -26), (14, -26), (14, -12), (15, 1), (14, 14))):
        d.box(up(p, 22.0), (1.2 + 0.5 * (i % 3), 1.0, 1.0), color=(182, 180, 174), mat=PAINT, skip=("-y",))
    for v in (17.5, 9.1, -10.9, -19.7):  # white downpipes in the court
        d.tube([up((7.4 if abs(v) < 16 else 4.9, v), 1.2), up((7.4 if abs(v) < 16 else 4.9, v), 20.6)], 0.07, sides=5, color=(222, 216, 204), mat=PAINT)
    # Bridge to the house across the alley
    for f in S.faces((22.6, 10.2, 31.0, 15.0)):
        f.plane(6.0, 20.6, **wall)
    lid(b, rect(22.6, 10.2, 31.0, 15.0), 20.6, color=(196, 192, 184))
    lid(b, rect(22.6, 10.2, 31.0, 15.0), 6.0, down=True, **wall)
    S.clear(rect(22.6, 10.2, 30.6, 15.0), 0.0)
    # Court: planters, a drive, and a plain twisted shaft where the hotel's sculpture stands
    S.carpet(rect(-22.6, -19.6, 7.4, 17.4), 0.06, 5.0, color=(128, 124, 116), mat=CONCRETE)
    for v0, v1 in ((-18.5, -13.5), (-12.0, -7.0), (-5.0, 3.0), (5.0, 9.5), (11.0, 15.5)):
        solid(b, rect(-19.5, v0, -17.4, v1), 0.0, 1.75, top=False, **base)
        lid(b, rect(-19.4, v0 + 0.1, -17.5, v1 - 0.1), 1.9, color=(58, 78, 42), mat=PLANTING)
        d.box(up((-18.45, (v0 + v1) / 2), 2.2), (1.5, 0.9, v1 - v0 - 0.7), color=(54, 74, 40), mat=PLANTING)
    solid(b, rect(-9.3, -0.8, -7.7, 0.8), 0.0, 2.3, color=(28, 42, 36), mat=STONE)
    for k in (0.0, np.pi):  # two plain ribbons turning round each other, our own
        t = np.linspace(0, 1, 26)
        r = 0.62 * np.sin(np.pi * np.clip(t * 0.94 + 0.03, 0, 1)) ** 0.7
        path = [up((-8.5 + q * np.cos(3.6 * np.pi * x * 0.5 + k), q * np.sin(3.6 * np.pi * x * 0.5 + k)), 2.3 + 6.0 * x) for x, q in zip(t, r)]
        for a, c, x in zip(path, path[1:], t):
            b.beam(a, c, 0.55 * (1.1 - 0.75 * x), 0.22, color=(22, 23, 25), mat=METAL)
    S.place(ring, 21.6)
    return S


# Barboro Flats --------------------------------------------------------------------------------------------------------------
def barboro_flats():
    """Flats of 2010 round a raised yard: brick and white panels between corners of ribbed metal."""
    S = Site("barboro_flats")
    b, d = S.b, S.d
    red, white = {"color": (134, 66, 54), "mat": BRICK}, {"color": (206, 201, 188), "mat": BRICK}
    metal = {"color": (104, 112, 126), "mat": CORRUGATED}
    dark = {"color": (44, 46, 50), "mat": PAINT}
    band = {"color": (208, 203, 190), "mat": STONE}
    Y0, EAVE, TOP = 6.6, 19.6, 24.0
    tall = dict(bay=1.6875, storey=3.25, w=0.95, h=2.1, lift=-0.1, mull=(0, 1.0), bar=0.09, frame=(196, 196, 190), glass=(44, 52, 52), blinds=0.5, use=FLATS, level=0.0095)

    def wall(f, s0, s1, cols, skin, top, seed, square=True, out=0.0):
        """Four rows of tall windows in pairs, small square ones under the eaves."""
        f.plane(Y0, EAVE, s0, s1, out, cols=2 * cols, rows=4, win=tall | dict(bay=round((s1 - s0) / cols * 16) / 32, seed=seed), **skin)
        f.rails([Y0 + 3.25 * k - 0.1 for k in range(1, 5)], 0.18, out + 0.06, s0, s1, out, "", b=b, **band)
        if square:
            f.plane(EAVE, 22.6, s0, s1, out + 0.04, cols=2 * cols, rows=1, win=tall | dict(bay=round((s1 - s0) / cols * 16) / 32, storey=3.0, w=0.75, h=0.8, lift=0.1, mull=(0, 0), seed=seed + 0.03), **(white if skin is red else metal))
            f.block(s0, s1, 22.6, 22.95, out + 0.22, 0.0, "", b=b, color=(96, 104, 118), mat=PAINT)
        f.plane(22.95 if square else EAVE, top, s0, s1, out, **metal)

    def corner(f, s0, s1, top, seed, balcony=True):
        f.plane(Y0, top, s0, s1, 0.02, **metal)
        m = (s0 + s1) / 2
        for k in range(4):
            y = Y0 + 3.25 * k
            f.block(m - 0.55, m + 0.55, y + 0.1, y + 2.35, 0.05, 0.02, "", b=b, color=(150, 158, 160), mat=GLASS, light=0.006 if k % 2 else 0.0, prog=WITH_POWER)
            if balcony:
                f.block(s0 + 0.1, s1 - 0.1, y - 0.12, y + 0.05, 1.5, 0.0, b=b, **dark)
                railing(d, [(*f.p(s, o), y + 0.05) for s, o in ((s0 + 0.15, 0.0), (s0 + 0.15, 1.45), (s1 - 0.15, 1.45), (s1 - 0.15, 0.0))], 1.05, 1.3, "cables", color=(44, 46, 50))

    def ground_floor(f, foot, seed):
        """Dark steel and glass along the pavement, two levels of parking behind."""
        n = max(1, round(f.n / 6.2))
        f.grid(0.2 + foot, 4.6, n, 1, 0.7, 0.7, 0.45, lead=0.08, sill=0.2, foot=FOOT + min(0, foot), win=dict(mull=(1.5, 2.6), bar=0.1, frame=(40, 42, 46), glass=(30, 34, 36), blinds=0.1, shop=True, use=FLATS + ONE_ROOM, level=0.018, seed=seed), **dark)
        f.plane(FOOT + min(0, foot), 0.25 + foot, out=-0.4, color=(110, 106, 100), mat=CONCRETE)
        f.plane(4.6, Y0, **dark)
        f.block(0, f.n, 6.2, Y0 + 0.05, 0.25, 0.0, "", b=b, color=(96, 104, 118), mat=PAINT)

    U0, U1, V0, V1 = -23.0, 23.0, -27.2, 27.0
    s_, e_, n_, w_ = S.faces((U0, V0, U1, V1))
    for s0, s1, out in ((6.4, 16.4, 2.1), (16.4, 23.6, 3.2), (23.6, 31.6, 2.1)):  # flat canopy over the pavement at the yard of trees
        w_.block(s0, s1, 3.2, 3.5, out, 0.0, "", b=b, **dark)
    ground_floor(s_, 0.2, 0.2)
    ground_floor(n_, -0.4, 0.3)
    ground_floor(w_, 0.4, 0.4)
    # Main Street, from the north: metal corner, brick, white, brick, balconies, brick
    corner(w_, 0.0, 4.0, TOP, 0.1)
    wall(w_, 4.0, 11.0, 2, red, TOP, 0.12)
    wall(w_, 11.0, 18.0, 2, white, TOP, 0.16, out=-0.0)
    wall(w_, 18.0, 32.0, 4, red, TOP, 0.2)
    corner(w_, 32.0, 36.0, TOP, 0.24)
    wall(w_, 36.0, 43.2, 2, white, TOP, 0.26)
    wall(w_, 43.2, 50.2, 2, red, TOP, 0.3)
    corner(w_, 50.2, w_.n, TOP, 0.32)
    # North side towards Peabody Place, south side
    corner(n_, n_.n - 3.6, n_.n, TOP, 0.4, False)
    wall(n_, n_.n - 14.0, n_.n - 3.6, 3, red, TOP, 0.42, False)
    wall(n_, 0.0, n_.n - 14.0, 9, red, 21.6, 0.46, False)
    corner(s_, 0.0, 3.6, TOP, 0.5, False)
    wall(s_, 3.6, 17.6, 4, red, TOP, 0.52)
    wall(s_, 17.6, 28.0, 3, white, TOP, 0.56)
    wall(s_, 28.0, 42.0, 4, red, TOP, 0.6)
    corner(s_, 42.0, s_.n, TOP, 0.64)
    # Ends towards the alley, and the yard on the roof of the garage
    plain = tall | dict(w=0.85, mull=(0, 1.0), bar=0.07)
    brick2 = {"color": (150, 92, 76), "mat": BRICK}
    e1, e2 = S.face((U1, V0), (U1, -12.0)), S.face((U1, 12.0), (U1, V1))
    e1.plane(FOOT - 1.0, Y0, **brick2)
    wall(e1, 0.0, e1.n, 4, red, TOP, 0.7, False)
    e2.plane(FOOT - 1.0, 9.6, **brick2)
    e2.plane(9.6, 21.6, 0, 11.0, cols=4, rows=4, win=plain | dict(bay=2.75, storey=3.0, w=0.9, h=1.5, seed=0.72), **white)
    e2.plane(9.6, 21.6, 11.0, e2.n, **white)
    S.face((U1, -12.0), (U1, 12.0)).plane(FOOT - 1.0, 8.8, **brick2)
    yard = [((U1, -12.0), (6.0, -12.0), TOP), ((6.0, -12.0), (6.0, 12.0), 21.6), ((6.0, 12.0), (U1, 12.0), 21.6)]
    for a, c, top in yard:
        f = S.face(c, a) if a[1] > 0 else S.face(c, a)
    for a, c, top, seed in (((6.0, -12.0), (6.0, 12.0), 21.6, 0.8), ((U1, -12.0), (6.0, -12.0), TOP, 0.84), ((6.0, 12.0), (U1, 12.0), 21.6, 0.88)):
        f = S.face(a, c)
        f.plane(8.0, 20.0, rows=4, win=plain | dict(bay=2.6875, storey=3.0, w=0.9, h=1.5, seed=seed), **white)
        f.plane(20.0, top, **white)
        for k in range(1, 4):
            f.block(f.n * k / 4 - 0.04, f.n * k / 4 + 0.04, 8.0, top, 0.04, 0.0, "tb", b=d, **dark)
    lid(b, rect(6.0, -12.0, U1, 12.0), 8.0, color=(150, 150, 146), mat=CONCRETE)
    solid(b, rect(15.8, -12.0, 23.2, -6.0), FOOT, 21.5, top_kw=dict(color=(196, 192, 184), mat=MATTE), **metal)
    for r, kw in ((rect(16.6, 2.2, 21.6, 4.6), dict(color=(72, 92, 48), mat=TURF)), (rect(8.0, -3.0, 13.8, 1.8), dict(color=(116, 100, 84), mat=WOOD))):
        lid(b, r, 8.08, **kw)
    for p in ((9.5, 6.5), (13.0, 8.6), (18.6, 7.4), (10.5, -7.0)):
        d.lathe([(0.02, 1.0), (1.5, 0.62), (1.5, 0.56), (0.0, 0.9)], center=up(p, 9.6), sides=8, color=(208, 204, 194), mat=MATTE)
        d.tube([up(p, 8.0), up(p, 10.5)], 0.04, sides=5, color=(150, 150, 150), mat=METAL)
    d.lathe([(0.9, 0.0), (0.9, 0.5), (0.0, 0.5)], center=up((21.0, 2.8), 8.0), sides=14, color=(220, 220, 216), mat=PAINT)
    high = Polygon([(U0, V0), (U1, V0), (U1, -12.0), (-9.0, -12.0), (-9.0, V1), (U0, V1)])
    low = Polygon([(-9.0, -12.0), (6.0, -12.0), (6.0, 12.0), (U1, 12.0), (U1, V1), (-9.0, V1)])
    lid(b, high.buffer(-0.3, join_style="mitre"), 23.6, color=(204, 201, 194))
    lid(b, low.buffer(-0.3, join_style="mitre"), 21.1, color=(204, 201, 194))
    for r, y in ((high, TOP), (low, 21.6)):
        q = ccw(r)
        upright(b, grow(q, -0.3), y - 0.5, y, inward=True, color=(170, 168, 160), ao=0.8)
        sweep(b, q, [(0.05, -0.05), (0.05, 0.05), (-0.3, 0.05), (-0.3, -0.05)], y, color=(96, 104, 118), mat=PAINT)
    for a, c in (((-9.0, -12.0), (-9.0, V1)), ((U1, -12.0), (-9.0, -12.0))):
        S.face(a, c).plane(21.1, TOP, **metal)
    at = [(-18.0, v) for v in (22, 13, 4, -4, -12, -21)] + [(u, 18.0) for u in (0, 9, 17)] + [(-2.0, v) for v in (6, -5)] + [(u, -21.0) for u in (-1, 4, 9, 14, 19)]
    for p in at:
        for o in ((-0.8, -0.8), (0.8, -0.8), (0.8, 0.8), (-0.8, 0.8)):
            d.box(up((p[0] + o[0], p[1] + o[1]), (23.6 if p[0] < -9 or p[1] < -12 else 21.1) + 0.45), (0.8, 0.9, 0.8), color=(186, 186, 180), mat=PAINT, skip=("-y",))
    S.place(rect(U0, V0, U1, V1), 24)
    return S


# Van Vleet Flats ------------------------------------------------------------------------------------------------------------
def van_vleet():
    """Eight floors for a wholesale druggist: dark brick with white corner bays. Floor heights read from the east wall in
    the aerial, bays from a photograph."""
    S = Site("van_vleet")
    b, d = S.b, S.d
    U0, V0, U1, V1 = -23.7, -13.4, 22.8, 13.9
    dark, white = {"color": (92, 54, 44), "mat": BRICK}, {"color": (198, 192, 182), "mat": BRICK}
    cream = {"color": (208, 201, 186), "mat": STONE}
    pane = dict(mull=(1.05, 1.0), bar=0.1, frame=(196, 192, 184), glass=(40, 44, 46), blinds=0.55, use=FLATS, level=0.0095)
    # (foot, top, window height) of the storeys above the ground floor
    floors = [(4.9, 8.8, 2.4), (8.8, 12.8, 2.7), (12.8, 16.6, 2.3), (16.6, 19.55, 1.8), (19.55, 22.5, 1.8), (22.5, 25.45, 1.8)]
    for i, f in enumerate(S.faces((U0, V0, U1, V1))):
        end, bays = (5.6, 6) if i in (0, 2) else (4.6, 3)
        q = 1.0  # brick pier on every corner
        s0, s1 = q + end, f.n - q - end
        w = (s1 - s0) / bays
        at = [(s0 + (k + 0.5) * w, w - 1.05) for k in range(bays)]
        ends = [(q + end / 2, 3.2 if i in (0, 2) else 2.4), (f.n - q - end / 2, 3.2 if i in (0, 2) else 2.4)]
        for r, (y0, y1, h) in enumerate(floors):
            belt = y1 - y0 - h
            f.bays(y0, y1, at, 1, belt, 0.32, s0 - 0.3, s1 + 0.3, lead=0.1, sill=0.62, win=pane | dict(mull=((w - 1.05) / 3, h / 2), seed=0.1 * i + 0.03 * r + 0.02), cell=(0, r), **dark)
            for a, c, m in ((q, s0 - 0.3, ends[0]), (s1 + 0.3, f.n - q, ends[1])):
                f.bays(y0, y1, [m], 1, belt, 0.3, a, c, lead=0.0, sill=0.62, win=pane | dict(mull=(m[1] / 3, h / 2), seed=0.1 * i + 0.03 * r + 0.06), cell=(20, r), **white)
            for m, k in at:  # white studs in the brick between the floors
                f.block(m - k / 2, m + k / 2, y0 + belt * 0.62 - 0.12, y0 + belt * 0.62, 0.1, 0.0, "b", b=d, **cream)
                for s in np.linspace(m - k / 2 + 0.25, m + k / 2 - 0.25, 5):
                    f.block(s - 0.07, s + 0.07, y0 + 0.22, y0 + 0.36, 0.04, 0.0, b=d, **cream)
        for a, c in ((0, q), (f.n - q, f.n)):
            f.block(a, c, 4.9, 25.45, 0.12, 0.0, "tb", b=b, **dark)
        f.block(0, f.n, 25.35, 25.85, 0.34, 0.0, "", b=b, **cream)
        f.bays(25.85, 28.4, [*ends[:1], *at, *ends[1:]], 1, 0.75, 0.32, lead=0.08, sill=0.45, win=pane | dict(mull=((w - 1.05) / 3, 0.88), h=1.75, seed=0.1 * i + 0.21), **dark)
        f.moulding([(0, 0), (0.12, 0.04), (0.12, 0.35), (0.4, 0.55), (0.4, 0.7), (0.05, 0.75), (0.05, 1.45), (-0.35, 1.45)], 28.0, ends=False, **cream)
        for a, c in ((0, q + end), (f.n - q - end, f.n)):  # raised ornate ends of the parapet
            f.block(a, c, 28.6, 30.1, 0.3, -0.35, "b", b=b, **cream)
            f.block(a, c, 30.1, 30.35, 0.45, -0.45, "", b=b, **cream)
            for s in np.linspace(a + 0.7, c - 0.7, 6):
                f.block(s - 0.18, s + 0.18, 28.95, 29.85, 0.38, 0.3, b=d, **cream)
        # Ground floor: glass between brick piers
        f.block(0, f.n, 4.35, 4.9, 0.3, 0.0, "", b=b, **cream)
        f.bays(0.0, 4.35, [*ends[:1], *at, *ends[1:]], 1, 0.9, 0.5, lead=0.12, sill=0.55, foot=FOOT, win=dict(mull=(1.1, 2.5), bar=0.09, frame=(60, 50, 46), glass=(28, 30, 32), blinds=0.15, shop=True, use=SHOP, level=0.016, seed=0.1 * i + 0.3), **dark)
        f.plane(FOOT, 0.05, out=-0.05, **cream)
    # Canopy over the entrance on the south side
    f = S.face((U0, V0), (U1, V0))
    m = f.n / 2 - 0.3
    f.block(m - 5.4, m + 5.4, 4.0, 4.8, 3.0, 0.0, b=b, color=(40, 42, 44), mat=PAINT)
    f.block(m - 5.0, m + 5.0, 3.96, 4.0, 2.7, 0.3, b=b, color=(255, 230, 196), mat=LAMP, light=0.1)
    f.text(m, 4.18, "VAN VLEET FLATS", 0.36, 3.02, d, font="josefin-sans", weight=600, spacing=0.12, depth=0.03, color=(214, 208, 196), mat=PAINT, light=0.05, prog=WITH_LAMPS)
    for s in (m - 5.0, m + 5.0):
        d.tube([f.at(s, 0.0, 2.7), f.at(s, 4.0, 2.7)], 0.09, sides=8, color=(40, 42, 44), mat=PAINT)
    ring = rect(U0, V0, U1, V1)
    lid(b, grow(ring, -0.35), 28.7, color=(196, 190, 180))
    upright(b, grow(ring, -0.35), 28.7, 29.45, inward=True, ao=0.8, **cream)
    solid(b, rect(-13.6, 5.6, -6.0, 13.0), 28.7, 34.0, top_kw=dict(color=(190, 186, 178), mat=MATTE), color=(168, 162, 152), mat=CLADDING)
    b.box(up((19.8, -2.6), 29.6), (3.2, 1.8, 6.0), color=(170, 168, 162), mat=PAINT, skip=("-y",))
    for u, v in ((-13.0, -4.6), (-9.0, -4.6), (-3.6, -2.4), (2.6, -2.8), (8.4, -4.8), (12.4, -4.8), (13.0, 7.0), (-16.6, 6.6), (-16.6, -0.6), (5.4, 3.0)):
        for k in range(3):
            for o in (-0.7, 0.7):
                d.box(up((u + o, v - 1.1 + 1.1 * k), 29.15), (0.85, 0.9, 0.85), color=(184, 184, 178), mat=PAINT, skip=("-y",))
    S.place(ring, 29.4)
    return S
