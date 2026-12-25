"""100 North Main, 1965: white piers that run unbroken from base to sky, a glazed disc on the roof, and no light at all.

Storeys and courses were read off the west wall in a photograph of 23 February 2026, bays counted on the south wall.
"""
import numpy as np

from arch import equipment, up
from mesh_format import CONCRETE, CORRUGATED, GLASS, MATTE, METAL, OFFICE, PAINT, PARKING, SHOP, STONE

from .parts import Site, bays, beacon, deck, middles, parapet

WALL, FIN, SLAT, NICHE = (212, 210, 203), (226, 224, 217), (218, 213, 201), (150, 145, 133)
NAVY, GRANITE, GOLD = (38, 48, 86), (38, 37, 36), (150, 120, 70)
TOP = 117.8
TOWER = (-16.3, -9.75, 38.5, 16.45)
STOREY = 3.365
OPEN = 1.5       # width of the window columns
PANEL, OUT = 0.30, 0.56  # how far the pier panels and their fins stand out from the glass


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
        w.wall(b, 0, w.length, 115.94, TOP, d=0.12, color=WALL, mat=CONCRETE)
        # Piers: a rough flat panel between two smooth fins, which end as small spikes against the sky.
        half = (bay - OPEN) / 2
        w.boxes(b, [(x - half + 0.12, x + half - 0.12, 16.5, TOP, 0, PANEL) for x in e[1:-1]], skip="BLR", color=WALL, mat=CONCRETE)
        for a, c in ((-PANEL, margin + half - 0.12), (w.length - margin - half + 0.12, w.length + PANEL)):
            w.boxes(b, [(a, c, 16.5, TOP, 0, PANEL)], skip="BLR", color=WALL, mat=CONCRETE)
        fins = np.concatenate([e[1:] - half, e[:-1] + half])
        w.boxes(b, [(x - 0.08, x + 0.08, 16.5, TOP + 0.62, 0, OUT) for x in fins], color=FIN, mat=PAINT)
        # Courses: two of glass with a rail, two of panels that jut out at their foot and give the wall its saw-tooth edge.
        mid = middles(e)
        rows = [low + k * STOREY for k in range(25)]
        a, z = [q.ravel() for q in np.meshgrid(mid - OPEN / 2, rows, indexing="ij")]
        wedge = [(0.0, 0.0), (0.24, 0.0), (0.24, 0.07), (0.05, 0.80)]
        rail = [(0.0, 0.0), (0.2, 0.0), (0.2, 0.09), (0.0, 0.12)]
        for off in (0.0, 0.84):
            w.moulds(fine, a, a + OPEN, z + off, wedge, ends=False, color=SLAT)
        w.moulds(fine, a, a + OPEN, z + 1.66, rail, ends=False, color=FIN)
        w.moulds(fine, a, a + OPEN, z + 2.48, rail, ends=False, color=FIN)
        a = mid - OPEN / 2
        for z in (108.5, 109.4, 112.25, 113.15):
            w.moulds(fine, a, a + OPEN, z, wedge, ends=False, color=SLAT)
        w.moulds(fine, a, a + OPEN, 104.34, wedge, ends=False, color=SLAT)
        for z in (105.22, 106.2, 110.35, 111.25, 114.1, 114.98):
            w.moulds(fine, a, a + OPEN, z, rail, ends=False, color=FIN)
        if side == "S":  # two columns beside the lifts are blind in the lower half
            for k in (7, 10):
                w.wall(b, mid[k] - OPEN / 2, mid[k] + OPEN / 2, low, low + 13 * STOREY, d=0.03, color=SLAT, ao=0.7)
                for off in (1.68, 2.52):
                    w.moulds(fine, np.full(13, mid[k] - OPEN / 2), np.full(13, mid[k] + OPEN / 2), np.array(rows[:13]) + off, wedge, ends=False, color=SLAT)
    ring = [(-16.6, -10.05), (38.8, -10.05), (38.8, 16.75), (-16.6, 16.75)]
    deck(b, s, ring, 116.9, color=(176, 173, 164))
    parapet(b, s, ring, 116.9, TOP - 116.9, thick=0.45, color=WALL, coping=FIN)


def roof(b, fine, s):
    """The disc, once a revolving restaurant, under two navy screens that somebody painted white letters on."""
    u, v, r = 7.75, 3.2, 12.35
    c = s.at(u, v, 0)
    white = dict(color=(226, 225, 220), mat=PAINT)
    b.lathe([(9.6, 116.9), (9.6, 118.2)], center=c, sides=40, color=(70, 72, 74))
    b.lathe([(9.6, 118.2), (r - 1.2, 118.2), (r - 1.2, 120.0), (r - 1.5, 120.05)], center=c, sides=48, **white)
    b.lathe([(r - 1.4, 120.0), (r - 0.6, 123.4)], center=c, sides=48, color=(120, 140, 150), mat=GLASS)
    b.lathe([(r - 0.8, 123.35), (r, 123.35), (r, 123.85), (r - 0.4, 123.95), (5.6, 126.5), (0.0, 126.7)], center=c, sides=48, **white)
    ray = lambda a, q, z: (c[0] + q * np.cos(a), c[1] + z, c[2] + q * np.sin(a))
    for k in range(24):
        a = k * np.pi / 12
        b.beam(ray(a, r - 1.25, 120.0), ray(a, r - 0.45, 123.4), 0.16, 0.2, up=(np.cos(a), 0, np.sin(a)), **white)
        a += np.pi / 24
        fine.beam(ray(a, r - 1.3, 120.0), ray(a, r - 0.5, 123.4), 0.07, 0.1, up=(np.cos(a), 0, np.sin(a)), **white)
    fine.tube([ray(a, r - 0.78, 122.2) for a in np.linspace(0, 2 * np.pi, 49)], 0.05, sides=4, caps=False, **white)
    steel = dict(color=NAVY, mat=CORRUGATED)
    for q, z0, z1, word, cap in ((4.8, 126.4, 129.9, "CREW", 2.1), (3.9, 130.3, 135.1, "109", 3.1)):
        ring = [(u - q, v - q), (u + q, v - q), (u + q, v + q), (u - q, v + q)]
        for side, w in s.faces(u - q, v - q, u + q, v + q).items():
            w.wall(b, 0, w.length, z0, z1, **steel)
            w.boxes(b, [(-0.1, w.length + 0.1, z1 - 0.22, z1 + 0.05, 0, 0.1)], color=(70, 78, 102), mat=PAINT)
            if side == "W":  # as photographed in February 2026; the lower word is hard to read
                w.text(b, word, q, (z0 + z1) / 2 - cap / 2, cap, d=0.03, font="archivo-black", spacing=-0.01, depth=0.02, color=(222, 224, 226), mat=PAINT)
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
    s.box(b, 19.4, 0.4, 33.2, 10.0, 116.9, 123.6, color=(190, 186, 176), mat=CONCRETE)
    s.box(b, 19.1, 0.1, 33.5, 10.3, 123.5, 123.9, color=(212, 209, 200))
    s.box(b, -10.0, -4.0, -4.2, 10.0, 116.9, 119.0, color=(170, 167, 158), mat=CONCRETE)
    equipment(fine, s.rect(22, -9, 38, -1), s.y(116.9), seed=5, density=2.2, big=False)
    # Red lamps at three corners and on the screens: the only light on the building.
    for p in ((-16.1, 16.2), (-16.1, -9.5), (38.3, -9.5)):
        beacon(b, s.at(*p, 0), s.y(118.0))
    beacon(b, s.at(u - 3.7, v - 3.7, 0), s.y(135.1))
    beacon(b, s.at(u + 3.7, v + 3.7, 0), s.y(135.1))


def slotted(b, fine, w, n, seed, z0=4.6, z1=18.2):
    """The white base: tall ribbed panels with dark slots, held between black granite piers that rise above them."""
    e = bays(n, w.length)
    w.wall(b, 0, w.length, z0, z1, color=(196, 193, 182), mat=CONCRETE)
    w.boxes(b, [(x - 0.45, x + 0.45, -1.5, z1 + 1.3, 0, 1.0) for x in np.clip(e, 0.45, w.length - 0.45)], color=GRANITE, mat=STONE)
    rng = np.random.default_rng(seed)
    ribs, slots = [], []
    for a, c in zip(e, e[1:]):
        x = a + 0.6
        while x < c - 0.7:
            wide = rng.choice([0.42, 0.62, 0.8])
            ribs.append((x, min(x + wide, c - 0.5), z0, z1, 0, rng.choice([0.22, 0.34])))
            x += wide + 0.13
            for tier in range(3):
                lo = z0 + tier * (z1 - z0) / 3
                if rng.random() < 0.62:
                    h = rng.uniform(1.6, 4.2)
                    q = lo + rng.uniform(0.1, (z1 - z0) / 3 - h - 0.05)
                    slots.append((x - 0.12, x - 0.01, q, q + h, 0, 0.03))
    w.boxes(b, ribs, skip="", color=(206, 203, 193), mat=CONCRETE)
    w.boxes(fine, slots, skip="BLRT", color=(34, 33, 32))
    glass = b.glazing(bay=1.45, storey=4.4, w=1.38, h=4.2, recess=0.05, mull=(0, 1.4), bar=0.05, frame=GOLD, glass=(26, 28, 30), blinds=0.0, level=0.0, use=SHOP, seed=0.7)
    w.wall(b, 0, w.length, -1.5, 0.2, d=-1.2, color=(70, 68, 66), mat=STONE)
    w.wall(b, 0, w.length, 0.2, z0, d=-1.2, part=glass, rows=1, color=(90, 80, 60))
    w.boxes(b, [(0, w.length, z0 - 0.02, z0, -1.2, 0.3)], skip="FLRT", color=(120, 118, 112), ao=0.4)


def garage(b, fine, s):
    """The south side was never dressed: open white parking decks, sloping at the corner of Second Street."""
    deckc = dict(color=(206, 203, 195), mat=CONCRETE)
    w = s.face((-46.5, -22.6), (26.0, -22.6))
    dark = b.glazing(bay=6.0, storey=4.2, w=5.4, h=2.3, lift=0.35, recess=0.6, bar=0.01, frame=(120, 118, 112), deck=True, level=0.0, use=PARKING, seed=0.5)
    w.wall(b, 0, w.length, -1.5, 1.0, **deckc)
    w.wall(b, 0, w.length, 1.0, 17.8, part=dark, cols=12, rows=4, **deckc)
    w.boxes(b, [(x - 0.3, x + 0.3, -1.5, 18.4, 0, 0.35) for x in bays(12, w.length)], **deckc)
    w.boxes(b, [(0, w.length, z, z + 0.75, 0, 0.18) for z in (4.9, 9.1, 13.3, 17.5)], skip="", **deckc)
    w.boxes(b, [(0, 27.0, 7.2, 11.6, 0.2, 0.55)], skip="", color=(196, 196, 194), mat=CORRUGATED)
    w.boxes(b, [(48.0, 64.0, 13.0, 19.6, 0.0, 0.5)], skip="", color=(214, 213, 208), mat=PAINT)
    # The ramp block at the corner: decks that climb, wires for rails, a white roof on tall posts.
    e = s.face((26.0, -20.2), (50.4, -20.2))
    n = 4
    x = bays(n, e.length)
    e.wall(b, 0, e.length, -3.0, 18.0, d=-3.0, color=(46, 45, 44), ao=0.5)
    for k in range(5):
        z = 0.6 + k * 4.05
        tilt = 1.5
        for i in range(n):
            h0, h1 = z + tilt * i / n, z + tilt * (i + 1) / n
            p = [e.pts(x[i], h0, 0), e.pts(x[i + 1], h1, 0), e.pts(x[i + 1], h1 + 1.15, 0), e.pts(x[i], h0 + 1.15, 0)]
            b.flat(p, [(0, 1, 2, 3)], **deckc)
            q = [e.pts(x[i], h0 + 1.15, 0), e.pts(x[i + 1], h1 + 1.15, 0), e.pts(x[i + 1], h1 + 1.15, -3.0), e.pts(x[i], h0 + 1.15, -3.0)]
            b.flat(q, [(0, 1, 2, 3)], color=(150, 147, 140), ao=0.5)
            for r in range(5):
                fine.beam(e.pts(x[i], h0 + 1.4 + r * 0.24, 0.02), e.pts(x[i + 1], h1 + 1.4 + r * 0.24, 0.02), 0.035, 0.035, color=(150, 150, 148), mat=METAL)
    e.boxes(b, [(q - 0.28, q + 0.28, -3.0, 20.8, 0, 0.4) for q in np.clip(x, 0.28, e.length - 0.28)], **deckc)
    b.prism(s.polygon((31.5, -21.4), (51.6, -21.4), (51.6, -1.6), (40.5, -1.6), (40.5, -9.4), (31.5, -9.4)), s.y(20.4), s.y(20.8), bottom=True, color=(222, 220, 213), mat=PAINT)


def base(b, fine, s):
    s.start(b, fine)
    slotted(b, fine, s.face((50.4, 22.0), (-46.5, 22.0)), 16, 11)
    slotted(b, fine, s.face((50.4, -20.2), (50.4, 22.0)), 7, 12)
    slotted(b, fine, s.face((-46.5, 22.0), (-46.5, -22.6)), 7, 13)
    garage(b, fine, s)
    plan = [(-46.5, -22.6), (26.0, -22.6), (26.0, -20.2), (50.4, -20.2), (50.4, 22.0), (-46.5, 22.0)]
    deck(b, s, plan, 18.15, color=(150, 147, 139))
    parapet(b, s, plan, 18.15, 0.4, thick=0.3, color=(190, 187, 178))
    s.box(b, -35.0, 2.0, -17.0, 10.0, 18.1, 19.5, color=(176, 173, 165), mat=CONCRETE)
    s.box(b, 1.0, -22.4, 20.0, -13.4, 18.1, 18.75, color=(160, 157, 150), mat=CONCRETE)
    equipment(fine, s.rect(-45, -20, -19, 0), s.y(18.15), seed=9, density=1.6)
    equipment(fine, s.rect(-45, 11, -19, 21), s.y(18.15), seed=10, density=1.6, big=False)
    # A small canopy over the door on Adams Avenue.
    s.box(b, 2.0, 22.0, 14.0, 25.2, 4.6, 5.0, skip=(), color=(214, 212, 205), mat=PAINT)
    for u in (2.4, 13.6):
        s.box(b, u - 0.15, 24.7, u + 0.15, 25.0, -1.0, 4.6, color=GRANITE)


def build(b, fine, origin):
    s = Site("n100main", origin)
    tower(b, fine, s)
    roof(b, fine, s)
    base(b, fine, s)
    detail = "1965, Robert Lee Hall. The tallest building in Memphis, 430 feet to its roof. Empty since 2014; the Downtown Memphis Commission bought it in 2021 and its renovation has not begun."
    places = [s.place("100 North Main", detail, [(-46.5, -22.6), (50.4, -22.6), (50.4, 22.0), (-46.5, 22.0)], 18.0, key="n100main_base"),
              s.place("100 North Main", detail, [(-16.6, -10.1), (38.8, -10.1), (38.8, 16.8), (-16.6, 16.8)], 135.0)]
    return places, [s.world.ring((-46.5, -22.6), (50.4, -22.6), (50.4, 22.0), (-46.5, 22.0))]
