"""100 North Main, 1965: white piers that run unbroken from base to sky, a glazed disc on the roof, and no light at all.

Storeys and courses were read off the west wall in a photograph of 23 February 2026, bays counted on the south wall.
The base follows three photographs of 25 July 2023 and lidar returns from the tops of its piers.
"""
import numpy as np

from mesh_format import CONCRETE, CORRUGATED, MATTE, METAL, OFFICE, PAINT, SHOP, STONE

from .parts import Site, bays, beacon, deck, middles, parapet

WALL, FIN, SLAT = (227, 226, 221), (232, 231, 227), (212, 205, 189)
NICHE = (184, 175, 158)  # the wall between the fins as it looks from afar, where nothing else tells of the shade in there
NAVY, GRANITE, GOLD = (24, 31, 60), (42, 37, 32), (176, 148, 86)
TOP = 117.8
TOWER = (-16.3, -9.75, 38.5, 16.45)
STOREY = 3.365
OPEN = 1.5       # width of the window columns
PANEL, OUT, LIP = 0.24, 0.57, 0.50  # how far the pier panels, their fins and the lips between them stand out from the glass
DECKS = (18.2, 15.45, 12.65, 9.9, 6.95)  # parking decks, from the edges in photographs and the lidar's roof
FOOT, EDGE = 5.6, 19.3  # lower and upper edge of the ribbed wall


def tower(b, fine, s):
    s.start(b, fine)
    walls = s.faces(*TOWER)
    for side, w in walls.items():
        n, margin = (18, 0.4) if side in "SN" else (8, 0.3)
        e = bays(n, w.length, margin)
        bay = e[1] - e[0]
        look = dict(bay=bay, w=OPEN, recess=0.12, bar=0.03, frame=(142, 140, 132), glass=(20, 22, 24), blinds=0.25, level=0.0, use=OFFICE)
        usual = b.glazing(storey=STOREY, h=1.64, lift=0.84, mull=(0.75, 0.82), seed=0.11, **look)
        tall = b.glazing(storey=4.16, h=3.16, lift=0.46, mull=(0.75, 2.2), seed=0.23, **look)
        upper = b.glazing(storey=3.72, h=1.72, lift=0.97, mull=(0.75, 0.86), seed=0.31, **look)
        low = 104.34 - 25 * STOREY
        kw = dict(color=NICHE, mat=MATTE, ao=0.8)
        w.wall(b, 0, w.length, 16.5, low, **kw)
        for z0, z1, part, rows in ((low, 104.34, usual, 25), (104.34, 108.5, tall, 1), (108.5, 115.94, upper, 2)):
            for a, c in ((0, margin), (w.length - margin, w.length)):
                w.wall(b, a, c, z0, z1, **kw)
            w.wall(b, margin, w.length - margin, z0, z1, part=part, cols=n, rows=rows, **kw)
        w.sunk(b, fine, [(q - OPEN / 2 + 0.08, q + OPEN / 2 - 0.08) for q in middles(e)], 115.94, TOP, 0.12, color=WALL, mat=CONCRETE)
        w.boxes(b, [(0, w.length, TOP - 0.03, TOP - 0.01, 0.12, PANEL)], skip="FLRT", color=WALL, mat=CONCRETE, ao=0.6)  # under the coping
        # Piers: a rough flat panel between two smooth fins, which end as small spikes against the sky.
        half = (bay - OPEN) / 2
        spans = [(x - half + 0.08, x + half - 0.08) for x in e[1:-1]]
        w.sunk(b, fine, spans, 16.5, TOP, PANEL, color=WALL, mat=CONCRETE)
        ends = [(-PANEL, margin + half - 0.08), (w.length - margin - half + 0.08, w.length + PANEL)]
        w.boxes(b, [(a, c, 16.5, TOP, 0, PANEL) for a, c in ends], skip="BLRT", color=WALL, mat=CONCRETE)
        w.boxes(b, [(a, c, 16.5, TOP, 0, PANEL) for a, c in spans + ends], skip="FBLR", color=WALL, mat=CONCRETE)
        fins = np.concatenate([e[1:] - half, e[:-1] + half])
        # The north side never sees the sun from September to March, but the coarse shadows of distant views would let it fall
        # on the sides of these fins; from afar they are left out there.
        w.boxes(b, [(x - 0.08, x + 0.08, 16.5, TOP + 0.45, 0, OUT) for x in fins], skip="BLR" if side == "N" else "B", color=FIN, mat=PAINT)
        if side == "N":
            w.boxes(fine, [(x - 0.08, x + 0.08, 16.5, TOP + 0.45, 0, OUT) for x in fins], skip="FTB", color=FIN, mat=PAINT)
        # Every storey has two sloping panels and two rows of glass, and under each of the four a lip as deep as the fins.
        mid = middles(e)
        a = mid - OPEN / 2
        rows = [low + k * STOREY for k in range(25)]
        s0, z = [q.ravel() for q in np.meshgrid(a, rows, indexing="ij")]
        panel = [(LIP, 0.0), (LIP, 0.07), (0.08, 0.80)]
        rail = [(LIP, 0.0), (LIP, 0.07), (0.0, 0.10)]
        lips = [(s0, z + q, panel) for q in (0.0, 0.84)] + [(s0, z + q, rail) for q in (1.66, 2.48)]
        lips += [(a, q, panel) for q in (104.34, 108.5, 109.4, 112.25, 113.15)] + [(a, q, rail) for q in (105.22, 106.2, 110.35, 111.25, 114.1, 114.98)]
        if side == "S":  # two columns beside the lifts are blind in the lower half; the pier between them has vents
            for k in (7, 10):
                w.wall(b, a[k], a[k] + OPEN, low, low + 13 * STOREY, d=0.03, color=SLAT, ao=0.7)
                lips += [(np.full(13, a[k]), np.array(rows[:13]) + q, panel) for q in (1.66, 2.48)]
            w.boxes(fine, [(e[9] + q - 0.11, e[9] + q + 0.11, h + 2.62, h + 2.84, PANEL, PANEL + 0.01) for q in (-0.47, 0.47) for h in rows], skip="BLRT", color=(30, 29, 28))
        for q, h, shape in lips:
            w.moulds(fine, q, q + OPEN, h, shape, ends=False, color=SLAT if shape is panel else FIN)
            w.moulds(fine, q, q + OPEN, h, [(0.0, 0.0), (LIP, 0.0)], ends=False, color=SLAT, ao=0.45)
    ring = [(-16.6, -10.05), (38.8, -10.05), (38.8, 16.75), (-16.6, 16.75)]
    deck(b, s, [(TOWER[0], TOWER[1]), (TOWER[2], TOWER[1]), (TOWER[2], TOWER[3]), (TOWER[0], TOWER[3])], 116.9, color=(212, 209, 202))
    parapet(b, s, ring, 116.9, TOP - 116.9, thick=0.45, color=WALL, coping=FIN)


def roof(b, fine, s):
    """The disc, once a revolving restaurant, under two navy screens that somebody painted white letters on."""
    u, v, r = 7.75, 3.2, 12.35
    c = s.at(u, v, 0)
    white = dict(color=(226, 225, 220), mat=PAINT)
    b.lathe([(9.6, 116.9), (9.6, 118.2)], center=c, sides=40, color=(70, 72, 74))
    b.lathe([(9.6, 118.2), (r - 1.2, 118.2), (r - 1.2, 120.0), (r - 1.5, 120.05)], center=c, sides=48, **white)
    # 48 leaning panes in white frames. Many are covered from inside, no light burns behind them.
    pane = 2 * np.pi * (r - 1.0) / 48
    glass = b.glazing(bay=pane, storey=3.5, w=pane - 0.06, h=3.46, recess=0.03, mull=(0, 2.25), bar=0.035, frame=(226, 225, 220), glass=(34, 40, 44), blinds=0.6, level=0.0, use=OFFICE, seed=0.41)
    ray = lambda a, q, z: (c[0] + q * np.cos(a), c[1] + z, c[2] + q * np.sin(a))
    for k in range(24):
        right, left = k * np.pi / 12, (k + 1) * np.pi / 12
        q = np.array([ray(left, r - 1.4, 120.0), ray(right, r - 1.4, 120.0), ray(right, r - 0.6, 123.4), ray(left, r - 0.6, 123.4)])
        nrm = np.cross(q[1] - q[0], q[2] - q[0])
        x = 2 * pane * (23 - k)
        b.add(q, np.tile(nrm / np.linalg.norm(nrm), (4, 1)), [(0, 1, 2), (0, 2, 3)], part=glass, uv=[(x, 0), (x + 2 * pane, 0), (x + 2 * pane, 3.5), (x, 3.5)], **white)
    b.lathe([(r - 0.8, 123.35), (r, 123.35), (r, 123.85), (r - 0.4, 123.95), (5.6, 126.5), (0.0, 126.7)], center=c, sides=48, **white)
    for k in range(24):
        a = k * np.pi / 12
        b.beam(ray(a, r - 1.25, 120.0), ray(a, r - 0.45, 123.4), 0.16, 0.2, up=(np.cos(a), 0, np.sin(a)), **white)
        a += np.pi / 24
        fine.beam(ray(a, r - 1.3, 120.0), ray(a, r - 0.5, 123.4), 0.07, 0.1, up=(np.cos(a), 0, np.sin(a)), **white)
    fine.tube([ray(a, r - 0.78, 122.2) for a in np.linspace(0, 2 * np.pi, 49)], 0.05, sides=4, caps=False, **white)
    steel = dict(color=NAVY, mat=CORRUGATED)
    for q, z0, z1, word, cap, gap, down in ((4.8, 126.4, 129.9, "CREW", 1.72, 0.07, 0.3), (3.9, 130.3, 135.1, "109", 2.5, 0.0, 0.0)):
        ring = [(u - q, v - q), (u + q, v - q), (u + q, v + q), (u - q, v + q)]
        for side, w in s.faces(u - q, v - q, u + q, v + q).items():
            w.wall(b, 0, w.length, z0, z1, **steel)
            w.boxes(b, [(-0.1, w.length + 0.1, z1 - 0.22, z1 + 0.05, 0, 0.1)], color=(70, 78, 102), mat=PAINT)
            if side == "W":  # as photographed in February 2026; the lower word is hard to read
                w.text(b, word, q, (z0 + z1) / 2 - cap / 2 - down, cap, d=0.03, font="archivo-black", spacing=gap, depth=0.02, color=(222, 224, 226), mat=PAINT)
            else:  # elsewhere the paint has come off in patches and shows grey steel
                rng = np.random.default_rng(int(q * 10) + ord(side))
                n = 12
                x, z = rng.uniform(0.1, w.length - 1.5, n), rng.uniform(z0 + 0.1, z1 - 1.3, n)
                w.boxes(fine, np.stack([x, x + rng.uniform(0.2, 1.4, n), z, z + rng.uniform(0.25, 1.1, n), 0 * x, 0 * x + 0.015], 1), skip="BLRT", color=(122, 126, 134), mat=CORRUGATED)
        parapet(b, s, ring, z1 - 1.8, 1.8, thick=0.25, color=(120, 124, 132))
        deck(b, s, ring, z1 - 1.8, color=(96, 98, 100))
    for q in (-3.0, 3.0):
        p = s.at(u - 3.6, v + q, 135.0)
        fine.tube([p, (p[0], p[1] + 1.3, p[2])], 0.05, sides=5, color=(90, 92, 94), mat=PAINT)
    stone, house = dict(color=(190, 186, 176), mat=CONCRETE), [(19.4, 0.4), (33.2, 0.4), (33.2, 10.0), (19.4, 10.0)]
    for w in s.faces(19.4, 0.4, 33.2, 10.0).values():
        w.wall(b, 0, w.length, 116.9, 124.4, **stone)
    deck(b, s, house, 123.7, color=(208, 205, 198))
    parapet(b, s, house, 123.7, 0.7, thick=0.35, coping=(212, 209, 200), **stone)
    s.box(b, 33.2, 2.9, 37.4, 7.1, 116.9, 121.2, **stone)
    s.box(b, 33.4, -9.2, 35.6, -6.6, 116.9, 119.0, color=(172, 174, 172), mat=PAINT)
    s.box(b, -10.0, -4.0, -4.2, 10.0, 116.9, 119.0, color=(206, 203, 196), mat=PAINT)
    s.box(b, -9.2, -9.2, -3.9, -4.1, 116.9, 117.05, color=(150, 134, 122), mat=MATTE)   # bare patch in the membrane, June 2025
    # Red lamps at the corners of the roof, the only light on the building; the screens above stay black (dusk photograph of 2022).
    for p in ((-16.1, 16.2), (-16.1, -9.5), (38.3, -9.5), (38.3, 16.2)):
        beacon(b, s, *p, 118.0)


def slotted(b, fine, w, piers, first, last, clad=0.0, inset=(0.0, 0.0)):
    """The white base: rough panels between thin smooth fins, open slots in the strips between them, black granite piers in front.

    Panels every 0.81 m and slots 2 m high every 2.85 m, measured in a photograph from Second Street and Adams Avenue,
    25 July 2023. `piers` are the middles of the piers, from lidar returns on their tops; `first` and `last` the ends of the
    white wall. Up to `clad` metres from the left end the ground floor is closed with panels, beyond it is glass, which
    stops short of the ends by `inset` where it meets the glass of the next street.
    """
    half, side, gap, fin = 0.3, 0.17, 0.25, 0.07
    white = dict(color=FIN, mat=CONCRETE)
    w.wall(b, first, last, FOOT, EDGE, d=0.15, ao=0.75, **white)
    w.boxes(b, [(first, last, DECKS[0] - 0.05, EDGE, -0.15, 0.15)], skip="BFLR", back=True, ao=0.8, **white)
    w.boxes(b, [(first, last, FOOT, EDGE, -0.15, 0.15)], skip="BFT", ao=0.8, **white)  # its ends
    w.boxes(b, [(x - half, x + half, -2.2, EDGE + 0.65, 0.16, 0.51) for x in piers], back=True, color=GRANITE, mat=STONE)
    w.boxes(fine, [(x - half, x + half, EDGE + 0.53, EDGE + 0.65, -0.15, 0.16) for x in piers], skip="F", color=GRANITE, mat=STONE)
    joints = np.arange(-0.2, EDGE, 1.21)
    w.boxes(fine, [(x - half - 0.004, x + half + 0.004, z - 0.012, z + 0.012, 0.2, 0.514) for x in piers for z in joints], skip="BT", color=(66, 61, 55), mat=STONE)
    panels, strips = [], []
    ends = [first - side] + [q for x in sorted(piers) for q in (x - half, x + half)] + [last + side]
    for a, c in zip(ends[::2], ends[1::2]):
        if c - a < 1:
            continue
        n = max(1, round((c - a - 2 * side + gap) / 0.83))
        pitch = (c - a - 2 * side + gap) / n
        panels += [(a + side + k * pitch, a + side + (k + 1) * pitch - gap) for k in range(n)]
        strips += [a + side + k * pitch - gap / 2 for k in range(1, n)]
        strips += [q for q, corner in ((a + side / 2, a < first), (c - side / 2, c > last)) if not corner]
    w.boxes(b, [(p + fin, q - fin, FOOT, EDGE, 0.15, 0.23) for p, q in panels], skip="", color=(207, 205, 195), mat=CONCRETE)
    w.boxes(fine, [(p, p + fin, FOOT - 0.01, EDGE + 0.01, 0.15, 0.27) for pq in panels for p in (pq[0], pq[1] - fin)], skip="", **white)
    tops = 17.66 + 2.85 * np.arange(1, -5, -1)
    w.boxes(fine, [(x - 0.075, x + 0.075, max(z - 2.0, FOOT), min(z, EDGE - 0.12), 0.15, 0.153) for x in strips for z in tops], skip="BLRT", color=(22, 21, 21))
    w.boxes(fine, [(first, last, z - 0.01, z + 0.01, 0.15, 0.234) for z in (15.15, 12.37, 9.55)], skip="BLRT", color=(150, 147, 138))
    glass = b.glazing(bay=1.3, storey=FOOT + 0.2, w=1.24, h=FOOT + 0.2, recess=0.04, mull=(0, 5.29), bar=0.05, frame=GOLD, glass=(26, 28, 30), blinds=0.0, level=0.0, use=SHOP, seed=0.7)
    a0, a1 = clad + inset[0], w.length - inset[1]
    w.wall(b, a0, a1, -2.2, -0.2, d=-0.9, color=(70, 68, 66), mat=STONE)
    w.wall(b, a0, a1, -0.2, FOOT, d=-0.9, part=glass, rows=1, color=(96, 84, 58))
    w.boxes(fine, [(a0, a1, z, z + 0.05, -0.9, -0.84) for z in (1.35, 2.75)], color=GOLD, mat=METAL)
    w.boxes(b, [(max(clad, first), last, FOOT - 0.02, FOOT, -0.9, 0.26)], skip="FLRT", color=(120, 118, 112), ao=0.4)
    if clad:  # where the garage lies behind, two rows of panels with a gap that was painted navy by 2023
        w.wall(b, 0, clad, -2.2, FOOT, color=(58, 56, 54))
        w.boxes(b, [(0.3, clad, 3.14, 3.86, 0, 0.05)], skip="", color=(30, 38, 82), mat=PAINT)
        for a, c in zip(ends[1::2], ends[2::2]):
            if c <= clad + 1:
                w.boxes(b, [(max(a, 0.3) + 0.1, c - 0.1, z0, z1, 0, 0.1) for z0, z1 in ((3.86, 5.47), (1.9, 3.14))], skip="", color=(212, 209, 200), mat=CONCRETE)
        w.boxes(b, [(clad - 0.1, clad, -2.2, FOOT, -0.9, 0.0)], skip="FTB", color=(58, 56, 54))


def wires(fine, w, s0, s1, decks, d):
    """Sagging cables that keep the cars on the decks."""
    for z in decks:
        for k in range(6):
            fine.beam(w.pts(s0, z + 0.16 + 0.18 * k, d), w.pts(s1, z + 0.16 + 0.18 * k, d), 0.03, 0.03, color=(176, 176, 172), mat=METAL)


def garage(b, fine, s):
    """The south side was never dressed: open parking decks on white posts, with whatever was hung in front of them since.

    Read off a photograph from Second Street and Jefferson Avenue, 25 July 2023, whose camera was solved to 3 pixels.
    """
    white, rough = dict(color=(222, 220, 214), mat=CONCRETE), dict(color=(166, 158, 142), mat=CONCRETE)
    w = s.face((-46.5, -22.6), (26.0, -22.6))
    at = lambda u: u + 46.5
    end = w.length
    posts = [q for q in 25.6 - 5.92 * np.arange(13) if q > -46.3]
    # Below the ribbed wall everything ends where the glass on Main Street stands, 0.9 m behind the piers.
    w.wall(b, 0.92, end, -1.5, FOOT, d=-6.0, color=(46, 44, 41), ao=0.5)
    w.wall(b, 0.1, end, FOOT, DECKS[0], d=-6.0, color=(46, 44, 41), ao=0.5)
    w.boxes(b, [(0, end, z - 0.28, z - 0.02, -6.0, -0.25) for z in DECKS], skip="FLRT", color=(118, 109, 96), mat=CONCRETE, ao=0.5)
    w.boxes(b, [(0, end, z - 0.28, z - 0.02, -6.0, -0.25) for z in DECKS[1:]], skip="FLRB", color=(118, 109, 96), mat=CONCRETE, ao=0.5)
    w.boxes(b, [(0, end, z - 0.3, z, -0.25, 0.0) for z in DECKS], skip="LR", **white)
    w.boxes(b, [(at(q) - 0.17, at(q) + 0.17, -1.5, EDGE + 0.5, -0.4, 0.06) for q in posts], skip="B", **white)
    w.boxes(b, [(at(q) - 0.2, at(q) + 0.2, -1.5, DECKS[0] - 0.3, -5.2, -4.8) for q in posts], skip="BT", color=(150, 147, 140), mat=CONCRETE, ao=0.6)
    wires(fine, w, 0, end, DECKS, -0.12)
    # A white box over two decks, a storey with louvers under a stained beam, a corrugated band, a blank wall.
    w.boxes(b, [(at(13.8), at(26.1), 15.3, 18.1, -4, 0.25), (at(13.8), at(26.1), DECKS[2] - 0.05, 15.28, -4, 0.25)], skip="", color=(222, 222, 220), mat=PAINT)
    w.boxes(b, [(at(20.8), at(26.1), 18.1, 18.45, -0.35, 0.25), (at(13.8), at(20.8), 18.1, 18.3, 0.2, 0.25)], skip="", back=True, color=(222, 222, 220), mat=PAINT)
    w.boxes(b, [(at(1.8), at(20.2), DECKS[0], 19.45, -0.35, 0.2)], skip="", back=True, color=(207, 204, 196), mat=CONCRETE)
    w.boxes(b, [(at(p), at(q), DECKS[1] + 0.1, DECKS[0] - 0.3, -1.6, -1.4) for p, q in ((5.2, 7.8), (9.5, 12.5), (14.5, 16.0), (17.0, 19.8))], color=(134, 127, 108), mat=CORRUGATED)
    w.boxes(b, [(at(-15.3), at(12.2), 6.2, 10.2, 0.0, 0.35)], skip="", color=(212, 212, 209), mat=CORRUGATED)
    w.boxes(b, [(at(-9.8), at(-3.5), DECKS[3], DECKS[2] - 0.3, -0.6, -0.1)], color=(216, 216, 213), mat=PAINT)
    # Ground floor: rough panels, a navy wall under an open strip, bent pipes that once held an awning.
    w.boxes(b, [(0.92, at(-2.0), -1.5, 5.9, -1.6, -1.4), (at(16.4), end, 3.85, 5.5, -0.6, -0.5)], **rough)
    w.boxes(b, [(at(16.4), end, -1.5, 3.85, -0.6, -0.45)], **white)
    w.boxes(b, [(at(-2.0), at(16.4), -1.5, 5.0, -1.2, -0.9)], color=(27, 34, 84), mat=PAINT)
    for q in np.arange(-1.2, 12.5, 1.55):
        fine.tube([w.pts(at(q), 4.6, -0.85), w.pts(at(q) + 0.15, 5.75, -0.2), w.pts(at(q) + 0.85, 5.8, -0.2)], 0.04, sides=5, color=(60, 58, 56), mat=METAL)
    # The end wall of these decks, seen from Second Street past the ramp.
    k = s.face((26.0, -22.6), (26.0, -20.2))
    k.boxes(b, [(0, k.length, z - 0.3, z, -0.25, 0.0) for z in DECKS], skip="LR", **white)
    wires(fine, k, 0, k.length, DECKS, -0.12)

    # The ramp block at the corner: level edges between tall posts, the climbing ramp behind them, a rounded roof on thin legs.
    e = s.face((26.0, -20.2), (50.4, -20.2))
    e.wall(b, 0, e.length, -2.2, DECKS[0], d=-7.0, color=(46, 45, 44), ao=0.5)
    s.face((26.0, -16.7), (26.0, -13.1)).wall(b, 0, 3.6, -2.2, DECKS[0], color=(46, 45, 44), ao=0.5)
    e.boxes(b, [(0, e.length, z - 0.6, z - 0.02, -7.0, -0.3) for z in DECKS], skip="FLRT", color=(112, 104, 92), mat=CONCRETE, ao=0.5)
    e.boxes(b, [(0, e.length, z - 0.6, z - 0.02, -7.0, -0.3) for z in DECKS[1:]], skip="FLRB", color=(112, 104, 92), mat=CONCRETE, ao=0.5)
    e.boxes(b, [(0, e.length, z - 0.62, z, -0.3, 0.0) for z in DECKS], skip="LR", **white)
    x = np.arange(4) * 6.15 + 0.2
    e.boxes(b, [(q - 0.31, q + 0.31, -2.2, 19.84, -0.35, 0.3) for q in x], **white)
    e.boxes(fine, [(q - 0.06, q + 0.06, 19.84, 20.5, -0.1, 0.02) for q in x[1:]], color=(206, 206, 202), mat=PAINT)
    wires(fine, e, 0, e.length, DECKS, -0.1)
    slope = lambda s0, z0, s1, z1, h, d, **kw: b.flat([e.pts(s0, z0, d), e.pts(s1, z1, d), e.pts(s1, z1 + h, d), e.pts(s0, z0 + h, d)], [(0, 1, 2, 3)], **kw)
    for z in DECKS[1:]:
        slope(0.5, z - 0.2, 12.2, z + 0.75, 1.05, -1.6, **rough)
        slope(12.8, z + 0.95, 18.2, z + 1.15, 0.85, -2.4, **rough)
    slope(12.8, DECKS[0] + 0.55, 23.0, DECKS[0] + 0.05, 0.75, -1.6, **rough)
    for z0, z1, h in ((3.8, 4.8, 1.65), (0.9, 2.4, 1.45)):
        slope(0.5, z0, 12.2, z1, h, 0.0, color=(204, 200, 189), mat=CONCRETE)
    e.boxes(b, [(12.5, e.length, 3.86, 5.45, -0.3, 0.02), (12.5, e.length, 1.6, 3.14, -0.3, 0.02), (18.6, e.length, -2.2, 1.6, -0.3, 0.0)], skip="", color=(206, 202, 191), mat=CONCRETE)
    e.boxes(b, [(12.5, e.length, 3.14, 3.86, -0.3, 0.0)], color=(30, 38, 82), mat=PAINT)
    arc = [(35.4 + 16.57 * np.cos(t), -5.8 + 16.57 * np.sin(t)) for t in np.radians(np.linspace(-61, 1, 13))]
    cover = s.polygon((33.0, -11.4), (33.0, -20.9), (41.5, -20.9), *arc, (51.9, -2.8), (42.6, -2.8), (42.6, -5.5), (42.2, -7.6), (41.2, -9.3), (39.5, -10.5), (36.8, -11.2))
    b.prism(cover, s.y(20.5), s.y(20.8), bottom=True, color=(188, 197, 204), mat=PAINT)
    b.prism(cover.buffer(-0.18), s.y(20.8), s.y(20.83), color=(160, 169, 178), mat=PAINT)
    # Seams between its sheets and two vents, from the aerial image of 2025.
    for p, q in (((38.7, -11.4), (39.4, -20.6)), ((41.0, -9.8), (45.3, -18.4)), ((42.1, -8.6), (48.8, -14.6)), ((42.7, -7.6), (51.4, -8.7))):
        fine.beam(s.at(*p, 20.85), s.at(*q, 20.85), 0.2, 0.05, color=(180, 190, 198), mat=PAINT)
    for u, v in ((35.0, -14.9), (43.7, -5.9)):
        fine.lathe([(0.3, 0), (0.3, 0.4), (0.0, 0.45)], center=s.at(u, v, 20.83), sides=10, color=(92, 98, 98), mat=PAINT)


def base(b, fine, s):
    s.start(b, fine)
    # Both northern corners are white. Piers: every 6.12 m on Adams Avenue, 5.67 m on Second Street, 5.8 m on Main Street.
    slotted(b, fine, s.face((50.4, 22.0), (-46.5, 22.0)), 2.4 + 6.12 * np.arange(16), -0.26, 97.16, inset=(0.9, 0.9))
    slotted(b, fine, s.face((50.4, -20.2), (50.4, 22.0)), 39.64 - 5.67 * np.arange(8), 0.0, 42.46, clad=28.3, inset=(0.0, 0.9))
    main = s.face((-46.5, 22.0), (-46.5, -22.6))
    slotted(b, fine, main, 2.4 + 5.8 * np.arange(8), -0.26, 44.6, inset=(0.9, 0.0))
    # Inner sides of the end walls, seen across the open decks; the ground floor on Main Street stands further back.
    for u, v0, v1, z0, z1 in ((-46.35, -22.6, -16.6, FOOT, EDGE), (-45.55, -22.4, -16.6, -2.2, FOOT), (50.25, -13.2, -20.2, -2.2, EDGE)):
        s.face((u, v0), (u, v1)).wall(b, 0, abs(v1 - v0), z0, z1, color=(126, 118, 105), mat=CONCRETE, ao=0.5)
    garage(b, fine, s)
    # The roof of the podium after the survey of 2017: a raised slab, a box, and an open pit with cooling units behind the stained beam.
    pit, stone = (2.3, -22.7, 20.7, -14.2), dict(color=(178, 175, 167), mat=CONCRETE)
    whole = s.polygon((-46.5, -22.6), (26.0, -22.6), (26.0, -20.2), (50.4, -20.2), (50.4, 22.0), (-46.5, 22.0))
    s.prism(b, whole.difference(s.polygon((pit[0], pit[1]), (pit[2], pit[1]), (pit[2], pit[3]), (pit[0], pit[3]))), 18.1, 18.15, color=(140, 145, 150), mat=MATTE)
    s.box(b, *pit, 17.0, 17.05, color=(78, 76, 72), mat=CONCRETE, ao=0.6)
    for u0, v0, u1, v1 in ((2.2, -22.4, 2.55, -14.1), (20.35, -22.4, 20.7, -14.1), (2.55, -14.45, 20.35, -14.1), (8.2, -22.4, 8.55, -14.45)):
        s.box(b, u0, v0, u1, v1, 17.0, 19.35, **stone)
    for u0, u1, top in ((4.0, 7.1, 18.55), (9.3, 15.4, 18.6), (16.4, 19.3, 18.5)):
        s.box(b, u0, -21.3, u1, -15.3, 17.0, top, color=(168, 162, 152), mat=PAINT)
        for u in np.arange(u0 + 1.55, u1 - 1.0, 3.05):
            for v in (-19.8, -16.8):
                fine.lathe([(1.05, 0), (1.05, 0.12), (0.95, 0.12), (0.95, 0.03), (0, 0.03)], center=s.at(u, v, top), sides=14, color=(98, 98, 96), mat=PAINT)
    s.box(b, -34.6, 2.3, -16.7, 9.5, 18.1, 19.5, **stone)
    for u in (-27.7, -23.4):
        fine.lathe([(0.2, 0), (0.2, 0.95), (0.32, 1.0), (0.0, 1.2)], center=s.at(u, 5.7, 19.5), sides=8, color=(150, 150, 146), mat=PAINT)
    s.box(b, -34.7, -7.0, -28.3, -3.8, 18.1, 20.75, color=(168, 166, 160), mat=PAINT)
    s.box(b, -16.15, 16.4, -15.75, 21.4, 18.1, 18.3, color=(192, 200, 204), mat=PAINT)  # joint between two roof sheets
    # The canopy over the entrance on Main Street.
    main.boxes(b, [(16.2, 29.4, 4.8, 5.25, 0.27, 4.4)], skip="", back=False, color=(214, 212, 205), mat=PAINT)
    main.boxes(b, [(16.2, 29.4, 4.78, 4.8, 0.27, 4.4)], skip="FLRT", color=(150, 147, 140), ao=0.6)


def build(b, fine, origin):
    s = Site("n100main", origin)
    tower(b, fine, s)
    roof(b, fine, s)
    base(b, fine, s)
    detail = "1965, Robert Lee Hall. The tallest building in Memphis, 430 feet to its roof. Empty since 2014; the Downtown Memphis Commission bought it in 2021 and its renovation has not begun."
    places = [s.place("100 North Main", detail, [(-46.5, -22.6), (50.4, -22.6), (50.4, 22.0), (-46.5, 22.0)], 19.3, key="n100main_base"),
              s.place("100 North Main", detail, [(-16.6, -10.1), (38.8, -10.1), (38.8, 16.8), (-16.6, 16.8)], 135.0)]
    return places, [s.world.ring((-46.5, -22.6), (50.4, -22.6), (50.4, 22.0), (-46.5, 22.0))]
