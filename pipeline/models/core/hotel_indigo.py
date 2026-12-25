"""Hotel Indigo, built in 1963 as the Sterick North Garage and Hotel: six parking decks under three floors of rooms round a pool.

The west front is measured in a street photograph of May 2026, whose camera follows from the surveyed Dermon Building behind
it. The other sides and the plan come from the photographs and floor plans of the National Register nomination of 2017.
"""
import numpy as np
import shapely

from .kit import *  # noqa: F403
from .site import rect

U0, V0, U1, V1 = -22.6, -22.95, 23.6, 23.0
DECK, RISE, EDGE, DECKS = 5.45, 3.34, 0.3, 6  # underside of the first deck, one level, thickness of its edge
FLOOR, STOREY, TOP = 26.2, 2.66, 34.2  # first floor of rooms, one storey, roof
LOW, HIGH = (4.5, 9.8), (20.1, 25.4)  # the two bands of concrete fins, all cast to one length
COLUMNS = np.array([1.0, 7.15, 13.35, 19.6, 25.8, 32.0, 38.2])  # north and south sides, counted from the west

WHITE, SHADE, FIN = matte(207, 209, 208), matte(140, 141, 141), paint(221, 223, 222)
PANEL, PIPE, GLAZED = paint(204, 213, 218), paint(214, 216, 214), (62, 64, 66)
ROOM = dict(w=1.07, h=1.5, lift=0.08, recess=0.06, bar=0.045, frame=(214, 215, 213), use=HOTEL, blinds=0.62)
GLOBE = Stamp(lambda b: b.lathe([(0.0, -0.17), (0.12, -0.12), (0.17, 0.0), (0.12, 0.12), (0.0, 0.17)], sides=8, color=(255, 226, 180), mat=LAMP, light=0.9, prog=WITH_POWER))


def _level(k):
    """Underside of a deck's edge."""
    return DECK + RISE * k


def _deck(f, s0, s1, k, beam=1.1, deep=0.95, gap=0.5, rail=True, ends=(0.0, 0.0)):
    """One parking level: the edge of its floor, the beam set back below it, and the dark gap up to the next one.

    ends: how far the back stays away from a corner where the decks run on round the building.
    """
    y = _level(k)
    ceiling = (FLOOR - 0.2 if k == DECKS - 1 else y + RISE) - beam
    f.blocks([(s0, s1, y, y + EDGE)], 0.0, -deep - gap, faces="fbti", soft=0.4, **WHITE)
    if beam:
        f.blocks([(s0, s1, ceiling, ceiling + beam)], -deep, -deep - gap, faces="fbi", soft=0.35, ao=0.6, **WHITE)
    n, a, c = max(1, round((s1 - s0) / 7.6)), s0 + ends[0], s1 - ends[1]
    f.win(a, c, y + EDGE, ceiling, 1, n, dict(w=(c - a) / n - 0.02, h=ceiling - y - EDGE - 0.02, recess=0.9, bar=0.002, frame=SHADE["color"], deck=True, use=PARKING),
          out=-deep - gap, **SHADE)
    if rail:
        _rail(f, s0, s1, y + EDGE)


def _rail(f, s0, s1, y, out=-0.08):
    """Guard rail of steel pipe with a panel pressed into a flat pyramid in every field."""
    n = max(1, round((s1 - s0) / 1.83))
    w = (s1 - s0) / n
    for k in range(n):
        a, c = s0 + w * k + 0.1, s0 + w * (k + 1) - 0.1
        v = [f.at(a, y + 0.13, out), f.at(c, y + 0.13, out), f.at(c, y + 0.86, out), f.at(a, y + 0.86, out), f.at((a + c) / 2, y + 0.495, out + 0.07)]
        f.b.flat(v, [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4)], **PANEL)
    f.blocks([(s0, s1, y + 0.92, y + 0.97)], out + 0.025, out - 0.025, faces="ftb", fine=True, **PIPE)
    f.studs(s0 + w * np.arange(n + 1), 0.05, y, y + 0.94, out + 0.02, out - 0.03, "flr", True, **PIPE)


def _fins(f, s0, s1, *bands, at=()):
    """Thin upright slabs of concrete on brackets in front of the decks. at: where brackets reach them."""
    n = round((s1 - s0) / 0.572)
    S = s0 + (s1 - s0) / n * (np.arange(n) + 0.5)
    short = (np.arange(n) * 5) % 7 < 3
    for h0, h1 in bands:
        f.studs(S[~short], 0.1, h0, h1, 0.64, 0.12, "flrtb", False, **FIN)
        f.studs(S[short], 0.1, h0, h1, 0.55, 0.12, "flrtb", False, **FIN)
    for h in at:
        f.studs(S, 0.13, h, h + 0.11, 0.13, 0.0, "lrtb", True, **WHITE)


def _rooms(f, s0, s1, piers, out=0.0, singles=()):
    """Three floors of rooms: two wide windows of three lights in every bay with a blank panel between them."""
    for k in range(3):
        y = FLOOR + STOREY * k
        f.blocks([(s0, s1, y - 0.22, y + 0.1)], out + 0.1, out - 0.35, faces="ftb", **WHITE)
    f.blocks([(s0, s1, TOP - 0.32, TOP + 0.12)], out + 0.14, out - 0.35, faces="ftbi", **WHITE)
    places = [x for a, c in zip(piers, piers[1:]) for x in (a + 0.55, c - 3.8)] + list(singles)
    for x in places:
        f.win(x, x + 3.25, FLOOR, TOP, 3, 3, ROOM, out=out - 0.35, **WHITE)
    stops = [s0] + [x for a in sorted(places) for x in (a, a + 3.25)] + [s1]
    for a, c in zip(stops[::2], stops[1::2]):
        if c - a > 1.2:  # the blank panels stand in the plane of the wall
            f.blocks([(a, c, FLOOR, TOP - 0.3)], out, out - 0.35, faces="flr", **WHITE)
        elif c > a:
            f.wall(a, c, FLOOR, TOP - 0.3, out - 0.35, **WHITE)
    f.blocks([(q - 0.25, q + 0.25, FLOOR - 0.3, TOP + 0.12) for q in piers], out + 0.24, out - 0.35, faces="flrtb", **WHITE)


def _haunch(f, c, y, half, out, back):
    """The column widens under the beam it carries."""
    f.sheet(shapely.Polygon([(c - half, y - 0.95), (c + half, y - 0.95), (c + half + 0.32, y), (c - half - 0.32, y)]), out, back, **WHITE)


def _west(p, W):
    L, b, d = W.L, W.b, W.d
    g = W.lowest(0, L)
    middle = 22.85
    for k in range(DECKS):
        _deck(W, 0, L, k, ends=(2.1, 0.0))
        for c in (0.62, middle, L - 0.62):
            _haunch(W, c, _level(k + 1) - 1.1 if k < DECKS - 1 else FLOOR - 1.3, 0.48, -0.72, -1.3)
    W.blocks([(c - 0.48, c + 0.48, g - 1, FLOOR) for c in (0.62, middle, L - 0.62)], -0.72, -1.45, faces="flri", **WHITE)
    W.blocks([(0, L, 4.45, DECK)], 0.0, -1.2, faces="fb", **WHITE)
    W.blocks([(0, L, FLOOR - 0.2, FLOOR - 0.2)], 0.0, -1.45, faces="b", **WHITE)
    _fins(W, 0.05, L - 0.4, LOW, at=(DECK + 0.1, _level(1) + 0.1))
    _fins(W, 0.05, 37.2, HIGH, at=(_level(5) + 0.1, HIGH[1] - 0.25))
    _fins(W, 37.4, L - 0.4, (HIGH[0], TOP + 0.35), at=(_level(5) + 0.1, FLOOR, FLOOR + STOREY, FLOOR + 2 * STOREY))
    W.blocks([(L - 0.42, L + 0.05, LOW[0] - 0.05, LOW[1] + 0.1), (L - 0.42, L + 0.05, HIGH[0] - 0.25, TOP + 0.4)], 0.72, 0.0, faces="flrtbi", **WHITE)
    # The blind corner of the hotel: cast panels, four of them swung out along one edge.
    W.wall(0, 8.7, FLOOR - 0.2, TOP, **WHITE)
    W.blocks([(0, 8.7, TOP - 0.02, TOP + 0.12)], 0.1, 0.0, faces="ftbi", **WHITE)
    W.blocks([(s - 0.012, s + 0.012, FLOOR, TOP - 0.05) for s in (2.17, 4.35, 6.52)] + [(0, 8.7, y - 0.012, y + 0.012) for y in (29.25, 31.85)], 0.004, 0.0, faces="f", **SHADE)
    for a in (0.06, 2.24, 4.42, 6.6):
        q = [W.at(a, 29.28, 0.3), W.at(a + 2.03, 29.28, 0.01), W.at(a + 2.03, 31.82, 0.01), W.at(a, 31.82, 0.3), W.at(a, 29.28, 0.0), W.at(a, 31.82, 0.0)]
        b.flat(q, [(0, 1, 2, 3), (4, 0, 3, 5), (4, 1, 0), (5, 3, 2)], **tone(WHITE, 0.985))
    _rooms(W, 8.7, 37.4, [8.95, 18.35, 27.8, 37.2])
    # Open landings of stair and lifts behind the tall fins.
    for k in range(3):
        y = FLOOR + STOREY * k
        W.blocks([(37.4, L, y - 0.2, y + 0.1)], 0.0, -2.2, faces="ftb", **WHITE)
        _rail(W, 37.5, L - 0.4, y + 0.1)
    W.wall(37.4, L, FLOOR, TOP, -2.2, **tone(WHITE, 0.92))
    W.hollow(37.4, L, FLOOR, TOP - 0.05, 2.2, "lrt", **WHITE)
    W.blocks([(q, q + 0.95, FLOOR + STOREY * k + 0.1, FLOOR + STOREY * k + 2.15) for q in (39.1, 42.0) for k in range(3)], -2.17, -2.2, faces="f", **paint(88, 92, 96))
    W.blocks([(37.4, L, TOP - 0.02, TOP + 0.12)], 0.1, 0.0, faces="ftbi", **WHITE)
    # White pipe that runs under the second deck.
    d.beam(W.at(24.6, 7.85, -0.3), W.at(44.2, 7.85, -0.3), 0.2, 0.2, caps=True, **PIPE)
    d.beam(W.at(44.2, 7.9, -0.3), W.at(44.2, 6.9, -0.3), 0.2, 0.2, **PIPE)
    _street(p, W)


def _street(p, W):
    """The walk along B.B. King Boulevard: restaurant, the drive with its lamps, the tiled bar window."""
    b, d, L = W.b, W.d, W.L
    g, in_ = W.low(12), -1.1
    head, sill, trans = 4.45, 1.32, 3.05
    frame = (206, 208, 207)
    glass = dict(shop=True, use=SHOP + ONE_ROOM, seed=TABLES, level=0.028, blinds=0.0, frame=frame, glass=(20, 23, 25))
    lobby = glass | dict(use=HOTEL + ONE_ROOM, seed=LOBBY)
    # Restaurant: wide lights at the corner, narrow ones farther on, all under one row of transoms.
    W.blocks([(1.1, 22.37, W.lowest(0, 23) - 1, sill)], in_ + 0.06, in_, faces="ft", **WHITE)
    W.pane(1.1, 10.3, sill, trans, in_, (5, 1), bar=0.09, **glass)
    W.pane(10.3, 22.37, sill, trans, in_, (24, 1), bar=0.08, **glass)
    W.pane(1.1, 22.37, trans, head, in_, (11, 1), bar=0.09, **glass)
    W.blocks([(1.1, 22.37, trans - 0.05, trans + 0.05)], in_ + 0.05, in_, faces="ftb", **paint(*frame))
    W.blocks([(23.33, 23.42, g, head), (25.9, 26.05, g - 1, head)], in_ + 0.08, in_ - 0.05, faces="flr", **WHITE)
    W.pane(23.42, 24.55, g + 0.05, trans, in_, (1, 1), bar=0.09, **lobby)
    W.pane(24.55, 25.9, g + 0.05, trans, in_, (1, 1), bar=0.12, **lobby)
    W.pane(23.42, 25.9, trans, head, in_, (2, 1), bar=0.09, **lobby)
    W.text("24", 25.25, 3.42, 0.2, in_ + 0.01, "montserrat", True, weight=600, depth=0.004, color=(238, 238, 234), mat=PAINT)
    W.blocks([(23.0, 23.32, 2.5, 3.0)], -0.7, -0.74, faces="flrtb", fine=True, **paint(28, 28, 30))
    W.blocks([(23.03, 23.29, 2.53, 2.97)], -0.695, -0.7, faces="f", fine=True, **matte(224, 222, 214))
    # The drive into the garage. Its left side is the glass flank of the restaurant.
    a, c = 26.05, 36.2
    ground = W.lowest(a, c)
    W.blocks([(a, c, head, head + 0.02)], in_, -12.9, faces="b", **WHITE)
    b.flat([W.at(a, ground + 0.02, 0.0), W.at(c, ground + 0.02, 0.0), W.at(c, ground + 0.02, -12.9), W.at(a, ground + 0.02, -12.9)], [(0, 1, 2, 3)], color=(74, 73, 71), ao=0.7)
    W.win(a, c, ground, head, 1, 1, dict(w=c - a - 0.02, h=head - ground - 0.02, recess=1.2, bar=0.002, frame=SHADE["color"], deck=True, use=PARKING), out=-12.9, **SHADE)
    side = p.face(W.plan(a, in_), W.plan(a, -12.9))
    side.blocks([(0, side.L, ground - 0.2, sill)], 0.04, 0.0, faces="ft", **WHITE)
    side.pane(0, side.L, sill, trans, 0.0, (6, 1), bar=0.09, **lobby)
    side.pane(0, side.L, trans, head, 0.0, (6, 1), bar=0.09, **lobby)
    back = p.face(W.plan(c, -12.9), W.plan(c, in_))
    back.wall(0, back.L, ground - 0.2, head, **tone(WHITE, 0.94))
    # Raised way in along the glass, with a guard of glass.
    W.blocks([(27.5, 33.6, ground - 0.5, g + 0.42)], in_ + 0.05, in_ - 1.6, faces="frt", **WHITE)
    W.blocks([(27.5, 33.6, g + 0.45, g + 1.38)], in_, in_ - 0.02, faces="f", color=(54, 60, 64), mat=GLASS)
    W.studs(np.linspace(27.55, 33.55, 5), 0.06, g + 0.42, g + 1.42, in_ + 0.03, in_ - 0.04, "flr", True, **PIPE)
    W.blocks([(27.5, 33.6, g + 1.4, g + 1.45)], in_ + 0.03, in_ - 0.04, faces="ftb", fine=True, **PIPE)
    for o in (in_ - 0.4, in_ - 1.9):
        railing(d, [(*W.plan(34.3, o), ground + 0.03), (*W.plan(35.9, o), ground + 0.03)], h=0.95, kind="rails", color=(66, 68, 70))
    k = np.arange(26)
    for s, h, o in zip(26.6 + 9.2 * ((k * 0.618) % 1), 3.95 + 0.26 * np.sin(k * 2.1), in_ - 0.5 - 6.5 * ((k * 0.414) % 1)):
        GLOBE.press(d, W, [s], h, o)
    # Tiles round a wide window, then plain wall up to the corner pier.
    tile = tone(WHITE, 0.97)
    W.blocks([(c, 40.95, g - 1, 1.88), (c, 40.95, 3.85, head), (40.15, 40.95, 1.88, 3.85)], in_ + 0.02, in_ - 0.2, faces="flrtb", **tile)
    for s in np.arange(c + 0.32, 40.9, 0.32):
        for y0, y1 in ((g, 1.88), (3.85, head)) if s < 40.15 else ((g, head),):
            W.blocks([(s - 0.008, s + 0.008, y0, y1)], in_ + 0.024, in_ + 0.02, faces="f", fine=True, **SHADE)
    W.pane(c, 40.15, 1.88, 3.85, in_ - 0.08, (4, 1), bar=0.06, shop=True, use=SHOP + ONE_ROOM, seed=TABLES, level=0.024, blinds=0.0, frame=(48, 50, 52), glass=(18, 20, 22))
    W.blocks([(40.95, L - 0.8, g - 1, head)], in_ + 0.05, in_ - 0.4, faces="fl", **WHITE)
    W.blocks([(L - 0.8, L, g - 1, head + 0.1)], 0.0, -1.4, faces="flr", **WHITE)
    W.blocks([(L - 0.62, L - 0.2, 2.28, 2.56)], 0.012, 0.0, faces="f", fine=True, **paint(150, 34, 34))
    W.text("F.D.C.", L - 0.41, 2.38, 0.08, 0.016, "archivo-black", True, depth=0.002, color=(240, 238, 232), mat=PAINT)
    for s in (12.9, 18.2, 31.3):  # planters at the kerb side of the walk
        y = W.low(s, 1.7)
        W.blocks([(s - 0.85, s + 0.85, y - 0.1, y + 0.85)], 2.1, 1.35, faces="flrtbi", **paint(58, 64, 70))
        W.blocks([(s - 0.8, s + 0.8, y + 0.6, y + 0.78)], 2.05, 1.4, faces="t", fine=True, **matte(58, 46, 36))
        for k in range(3):
            bush(d, W.at(s - 0.5 + 0.5 * k, y + 0.74, 1.72), 0.27, 0.42 + 0.14 * (k % 2), 60 + k + int(s), (78, 90, 54), 7, 22)


def _signs(p, W):
    b, d = W.b, W.d
    ink, pale = paint(26, 27, 30), dict(color=(240, 240, 238), mat=PAINT)
    # Blade with the name set to be read downward, hung on a pipe from the deck above.
    s, h0, h1, near, far, thick = 33.95, 4.3, 9.4, 0.78, 2.04, 0.3
    t = W.t * thick / 2
    q, r = np.array(W.plan(s, near)), np.array(W.plan(s, far))
    for a, c in ((q + t, r + t), (r - t, q - t)):
        f = p.face(tuple(c), tuple(a)) if a is q + t else p.face(tuple(a), tuple(c))
        if (np.array(f.o) @ (a - (q + r) / 2)) < 0:
            f = p.face(tuple(c), tuple(a))
        f.wall(0, f.L, h0, h1, **ink)
        for words, h in (("hotel", h1 - 1.07), ("INDIGO", h1 - 3.59)):
            b.text(words, f.at(f.L / 2 - 0.22, h, 0.03), right=(0, -1, 0), up=f.right, cap=0.44, font="josefin-sans", weight=700, depth=0.06, side=(150, 152, 152), light=0.12, prog=WITH_POWER, **pale)
        for k in range(6):  # the flower between the two words
            e = np.radians(60 * k + 20)
            b.flat([f.at(f.L / 2 + r * np.cos(e + x), h1 - 2.09 + r * np.sin(e + x), 0.05) for r, x in ((0.05, 0), (0.25, -0.32), (0.25, 0.32))], [(0, 1, 2)], light=0.12, prog=WITH_POWER, **pale)
    front = p.face(tuple(r - t), tuple(r + t))
    front = front if np.array(front.o) @ np.array(W.o) > 0 else p.face(tuple(r + t), tuple(r - t))
    front.blocks([(0, front.L, h0, h1)], 0.0, far - near, faces="ftb", **ink)
    d.beam(W.at(s, h1 - 0.1, 1.3), W.at(s, _level(2), 1.3), 0.12, 0.12, **PIPE)
    d.beam(W.at(s, _level(2) - 0.05, -0.2), W.at(s, _level(2) - 0.05, 1.36), 0.12, 0.12, **PIPE)
    for h in (5.6, 8.2):
        d.beam(W.at(s, h, 0.5), W.at(s, h, near + 0.05), 0.09, 0.09, **ink)
    # Oval sign of the restaurant.
    s, h, o, rx, ry = 18.5, 4.75, 1.85, 0.74, 0.62
    a = np.linspace(0, 2 * np.pi, 25)[:-1]
    for e in (-1, 1):
        q, r = W.plan(s + 0.1 * e, o - 1), W.plan(s + 0.1 * e, o + 1)
        f = p.face(q, r) if np.array(p.face(q, r).o) @ np.array(W.t) * e > 0 else p.face(r, q)
        m = f.L / 2
        ring = lambda k: shapely.Polygon(np.column_stack([m + rx * k * np.cos(a), h + ry * k * np.sin(a)]))
        f.sheet(ring(1.0), 0.0, -0.2, **ink)
        f.sheet(ring(0.92), 0.012, **matte(240, 240, 234))
        f.sheet(ring(0.76).difference(ring(0.73)), 0.016, **matte(122, 150, 128))
        f.text("Biscuits", m, h - 0.06, 0.24, 0.018, "leckerli-one", True, depth=0.004, color=(176, 84, 52), mat=PAINT)
        f.text("& JAMS", m, h - 0.34, 0.17, 0.018, "alfa-slab-one", True, depth=0.004, color=(176, 84, 52), mat=PAINT)
    d.beam(W.at(s, h, 0.1), W.at(s, h, o - rx + 0.03), 0.16, 0.2, **ink)
    # The name on the edge of the roof.
    look = dict(font="josefin-sans", weight=700, side=(40, 42, 46), depth=0.16, light=0.2, prog=WITH_POWER, mat=PAINT, color=(236, 237, 236))
    n = len(b.p)
    W.text("hotel", 2.5, TOP + 0.35, 1.42, -0.12, **look)
    W.text("INDIGO", 11.1, TOP + 0.35, 1.47, -0.12, **look)
    for k in range(6):
        e = np.radians(60 * k + 20)
        b.flat([W.at(5.95 + r * np.cos(e + x), TOP + 1.15 + r * np.sin(e + x), 0.04) for r, x in ((0.12, 0), (0.72, -0.32), (0.72, 0.32))], [(0, 1, 2)], light=0.2, prog=WITH_POWER, mat=PAINT, color=(236, 237, 236))
    backs(b, n, W.away, 0.16, **ink)
    W.blocks([(0.2, 15.2, TOP + 0.2, TOP + 0.28)], -0.1, -0.2, faces="ftbi", fine=True, **ink)


def _north(p, N):
    """Court Avenue: columns stand in front of the decks; the blind end holds a stair."""
    L = N.L
    g = N.lowest(0, L)
    C = L - COLUMNS[::-1]  # from the east
    stops = [4.7, *C, L]
    N.wall(0, 4.7, 4.45, TOP + 2.5, **WHITE)
    N.wall(4.7, 9.1, TOP, TOP + 2.5, **WHITE)
    N.blocks([(4.7, 4.7, 4.45, TOP)], 0.0, -2.0, faces="r", **WHITE)
    for k in range(DECKS):
        _deck(N, 4.7, L, k, beam=0.0, deep=1.6, rail=False, ends=(0.0, 1.45))
        for a, c in zip(stops, stops[1:]):
            if c - a > 1.5:
                _rail(N, a + 0.3, c - 0.3, _level(k) + EDGE)
        y = _level(k + 1) if k < DECKS - 1 else FLOOR - 0.2
        N.blocks([(c - 0.28, c + 0.28, y - 0.85, y) for c in C], -0.2, -2.1, faces="lrb", **WHITE)  # stems of the floor's beams
    N.blocks([(4.7, L, FLOOR - 0.2, FLOOR)], 0.0, -2.1, faces="fb", **WHITE)
    N.blocks([(c - 0.28, c + 0.28, g - 1, FLOOR - 0.2) for c in C], 0.3, -0.35, faces="flri", **WHITE)
    N.blocks([(0, L, 4.45, DECK)], 0.0, -1.0, faces="fb", **WHITE)
    for a, c in zip(stops, stops[1:]):
        if c - a > 1.5:
            _fins(N, a + 0.32, c - 0.32, LOW, HIGH, at=(DECK + 0.1, _level(5) + 0.1))
    _rooms(N, 4.7, L, sorted(L - np.array([0.25, 9.6, 19.0, 28.4, 37.8])), singles=(L - 41.6,))
    # Street floor: restaurant at the west corner, four openings of the garage, a shop under the stair.
    glass = dict(shop=True, use=SHOP + ONE_ROOM, seed=TABLES, level=0.028, blinds=0.0, frame=(206, 208, 207), glass=(20, 23, 25))
    for a, c in ((L - 7.15 + 0.28, L - 1.28), (L - 13.35 + 0.28, L - 7.43)):
        low = N.lowest(a, c)
        N.blocks([(a, c, low - 1, 1.3)], -0.5, -0.6, faces="ft", **WHITE)
        N.hollow(a, c, low - 1, 4.45, 0.6, "lr", **WHITE)
        N.pane(a, c, 1.3, 3.05, -0.6, (4, 1), bar=0.09, **glass)
        N.pane(a, c, 3.05, 4.45, -0.6, (4, 1), bar=0.09, **glass)
    q, r = L - 38.2 + 0.28, L - 13.35 - 0.28
    N.win(q, r, g, 4.45, 1, 4, dict(w=(r - q) / 4 - 0.02, h=4.4 - g, recess=1.2, bar=0.002, frame=SHADE["color"], deck=True, use=PARKING), out=-3.2, **SHADE)
    N.blocks([(q, r, 4.45, 4.5)], -1.0, -3.2, faces="b", **SHADE)
    N.blocks([(r, r, g - 1, 4.45)], 0.0, -3.2, faces="l", **WHITE).blocks([(q, q, g - 1, 4.45)], 0.0, -3.2, faces="r", **WHITE)
    N.wall(0, q - 0.56, g - 1, 4.45, -0.1, **tone(WHITE, 0.96))
    y = N.low(5)
    N.pane(2.1, 4.9, y + 0.3, 3.0, -0.08, (3, 1), bar=0.08, **glass)
    N.pane(5.1, 6.2, y + 0.04, 3.0, -0.08, (1, 1), bar=0.1, **glass)


def _east(p, E):
    """The alley side: open decks from the first floor up, rooms set back between the blind ends of two wings."""
    L = E.L
    g = E.lowest(0, L)
    s0 = L - 5.9
    for k in range(DECKS):
        _deck(E, 0, s0, k, ends=(2.1 if k else 0.0, 0.0))
    E.blocks([(0, 0, g - 1, _level(1))], 0.0, -1.6, faces="r", **WHITE)
    E.wall(s0, L, g - 1, TOP + 2.5, **WHITE)
    E.blocks([(s0, s0, g - 1, TOP)], 0.0, -1.6, faces="l", **WHITE)
    E.wall(L - 6.0, s0, TOP, TOP + 2.5, **WHITE)
    E.blocks([(c - 0.45, c + 0.45, g - 1, FLOOR - 0.2) for c in (0.5, 22.9)], -0.7, -1.45, faces="flri", **WHITE)
    E.blocks([(0, L, 4.45, DECK)], -0.05, -1.62, faces="fb", **WHITE)
    E.win(0, s0, g, 4.45, 1, 5, dict(w=s0 / 5 - 0.02, h=4.4 - g, recess=1.2, bar=0.002, frame=SHADE["color"], deck=True, use=PARKING), out=-1.6, **SHADE)
    E.blocks([(0, s0, FLOOR - 1.0, FLOOR - 0.15)], 0.0, -1.5, faces="ftbl", **WHITE)
    E.studs(np.arange(2.4, s0, 4.7), 0.3, FLOOR - 1.35, FLOOR - 1.0, -0.05, -0.95, "flrb", False, **WHITE)
    E.wall(0, 7.0, FLOOR - 0.15, TOP, **WHITE)
    E.wall(37.0, s0, FLOOR - 0.15, TOP, **WHITE)
    E.blocks([(0, 7.0, TOP - 0.02, TOP + 0.12), (37.0, s0, TOP - 0.02, TOP + 0.12)], 0.1, 0.0, faces="ftbi", **WHITE)
    E.hollow(7.0, 37.0, FLOOR - 0.15, TOP, 1.5, "lr", **WHITE)
    E.blocks([(7.0, 37.0, TOP - 0.24, TOP)], 0.0, -1.5, faces="fb", **WHITE)  # the roof reaches out over the gallery
    E.blocks([(7.0, 37.0, FLOOR - 0.16, FLOOR - 0.15)], 0.0, -1.5, faces="t", **SHADE)
    _rooms(E, 7.0, 37.0, [7.9, 17.3, 26.7, 36.1], out=-1.5)
    # Posts and pipes along the alley.
    S = np.arange(0.4, s0, 3.3)
    for s in S:
        y = E.low(s, 1.2)
        E.blocks([(s - 0.15, s + 0.15, y - 0.4, y + 1.05)], 1.3, 1.0, faces="flrti", fine=True, **WHITE)
    for a, c in zip(S, S[1:]):
        for h in (0.4, 0.85):
            E.d.beam(E.at(a, E.low(a, 1.2) + h, 1.15), E.at(c, E.low(c, 1.2) + h, 1.15), 0.08, 0.08, **PIPE)


def _south(p, S):
    """The narrow alley towards the Sterick Building: lift tower, walled first deck, fire windows of wired glass."""
    L = S.L
    g = S.lowest(0, L)
    C = np.array([13.35, 19.6, 25.8, 32.0, 38.2])
    S.blocks([(0, 8.8, g - 1, TOP)], 0.0, -0.25, faces="fil", **WHITE)
    S.blocks([(8.8, 8.8, 8.8, FLOOR)], 0.0, -2.1, faces="r", **WHITE)
    S.win(8.8, L, g - 1, _level(1), 1, 6, dict(w=0.9, h=1.0, lift=2.2, recess=0.12, mull=(0, 0.5), bar=0.05, frame=(120, 122, 122), use=OFFICE, level=0.004), **WHITE)
    stops = [8.8, *C, L]
    for k in range(1, DECKS):
        _deck(S, 8.8, L, k, beam=0.0, deep=1.6, rail=False, ends=(0.0, 1.45))
        for a, c in zip(stops, stops[1:]):
            _rail(S, a + 0.3, c - 0.3, _level(k) + EDGE)
        y = _level(k + 1) if k < DECKS - 1 else FLOOR - 0.2
        S.blocks([(c - 0.28, c + 0.28, y - 0.85, y) for c in C], -0.2, -2.1, faces="lrb", **WHITE)
    S.blocks([(c - 0.28, c + 0.28, g - 1, FLOOR - 0.2) for c in C], 0.3, -0.35, faces="flri", **WHITE)
    S.win(8.8, L, FLOOR - 0.2, TOP, 3, 8, dict(w=2.6, h=1.3, lift=0.1, recess=0.1, mull=(0.65, 0.65), bar=0.05, frame=(96, 98, 98), use=HOTEL, blinds=0.5), **WHITE)
    S.blocks([(0, L, TOP - 0.02, TOP + 0.12)], 0.1, 0.0, faces="ftbi", **WHITE)
    S.blocks([(8.8, L, FLOOR - 0.2, FLOOR - 0.2)], 0.0, -2.1, faces="b", **WHITE)
    # Steel bridge to the garage of the Sterick Building, and the low roof over the way to the lifts.
    for q, r in (((-9.0, V0), (-9.0, V0 - 4.5)), ((-6.4, V0 - 4.5), (-6.4, V0))):
        f = p.face(q, r)
        f.wall(0, f.L, 15.2, 19.0, color=(104, 92, 82), mat=CORRUGATED)
        p.face(r, q).wall(0, f.L, 15.2, 19.0, ao=0.4, color=(104, 92, 82), mat=CORRUGATED)
    lid(p.b, rect(-9.1, V0 - 4.5, -6.3, V0), 19.02, **paint(74, 66, 60))
    S.blocks([(-9.0 - U0, -6.4 - U0, 19.0, 19.0)], 4.5, 0.0, faces="b", **paint(74, 66, 60))
    p.b.box(up((-7.7, V0 - 2.25), 15.05), (2.7, 0.5, 4.5), **paint(44, 38, 34))
    p.b.box(up((-12.6, V0 - 2.1), 5.3), (6.4, 0.25, 4.2), **paint(70, 70, 70))


def _roof(p):
    """Pool court eight floors up, stair heads, boiler house."""
    b, d = p.b, p.d
    court = rect(-6.5, -13.5, 5, 14)
    for i, (q, r) in enumerate(zip(court, np.roll(court, -1, 0))):
        f = p.face(tuple(r), tuple(q))
        long = f.L > 15
        if long:
            f.win(0, f.L, FLOOR, TOP, 3, 6, dict(w=3.0, h=1.7, lift=0.1, recess=0.12, mull=(1.5, 0), bar=0.06, frame=(214, 215, 213), use=HOTEL, blinds=0.62), ao=0.85, **WHITE)
        else:
            f.win(0, f.L, FLOOR, TOP, 3, 8, dict(w=f.L / 8 - 0.04, h=2.25, recess=0.08, bar=0.06, frame=(214, 215, 213), use=HOTEL, blinds=0.1, level=0.014), ao=0.85, **WHITE)
        f.blocks([(0, f.L, TOP - 0.05, TOP + 0.12)], 0.0, -0.3, faces="fti", **WHITE)
    pool = rect(-3.3, -10.5, 2.6, 0.9)
    rim = rect(-3.7, -10.9, 3.0, 1.3)
    lid(b, court, FLOOR + 0.02, [rim], color=(66, 98, 56), mat=TURF)
    lid(b, rim, FLOOR + 0.06, [pool], **stone(196, 192, 182))
    lid(b, pool, FLOOR - 0.06, color=(52, 142, 168), mat=POOL)
    for v in (-7.4, -8.9, -10.4):  # long chairs beside the water
        d.box(up((-5.0, v), FLOOR + 0.32), (1.5, 0.1, 0.62), color=(236, 236, 232), mat=PAINT)
        d.box(up((-5.62, v), FLOOR + 0.55), (0.12, 0.55, 0.62), color=(236, 236, 232), mat=PAINT)
    a = np.linspace(np.radians(60), np.radians(300), 11)
    for r0, r1, h in ((1.0, 1.55, 0.45),):  # round bench
        q = np.array([[(-4.3 + r * np.cos(t), 5.6 + r * np.sin(t)) for t in a] for r in (r0, r1)])
        for i in range(len(a) - 1):
            ring = [q[1, i], q[1, i + 1], q[0, i + 1], q[0, i]]
            d.flat([up(x, FLOOR + h) for x in ring], [(0, 1, 2, 3)], color=(232, 232, 228), mat=PAINT)
            d.flat([up(q[1, i], FLOOR), up(q[1, i + 1], FLOOR), up(q[1, i + 1], FLOOR + h), up(q[1, i], FLOOR + h)], [(0, 1, 2, 3)], color=(222, 222, 218), mat=PAINT)
    # Steel stair at the north end, a flight a floor.
    steel = paint(208, 210, 208)
    for k in range(2):
        y = FLOOR + STOREY * k
        stairs(d, (-1.2 if k % 2 else -4.6, 11.6 - 1.4 * k), (-4.6 if k % 2 else -1.2, 11.6 - 1.4 * k), y, y + STOREY, 1.1, **steel)
        d.box(up((-2.9, 13.1), y + STOREY - 0.05), (4.4, 0.12, 1.7), **steel)
    for u, v in ((-5.1, 13.8), (-0.7, 13.8), (-5.1, 9.5), (-0.7, 9.5)):
        d.box(up((u, v), FLOOR + 3.2), (0.14, 6.4, 0.14), **steel)
    deck = matte(198, 196, 192)
    ring = rect(U0, V0, U1, V1)
    lid(b, ring, TOP, [court], **deck)
    for r, h in ((rect(-20.6, -22.9, -16.0, -16.9), 39.3), (rect(8.6, 7.6, 15.2, 11.6), 37.0)):
        house(b, r, TOP - 0.1, h, tone(WHITE, 0.95))
    x = rect(14.5, 17.0, U1, V1)
    for i, f in enumerate(p.faces((14.5, 17.0, U1, V1))):
        if i in (0, 3):
            f.wall(0, f.L, TOP, TOP + 2.5, **WHITE)
    lid(b, x, TOP + 2.5, **deck)
    for (u, v), w in (((-14.6, -17.2), 2.6), ((14.4, -17.6), 2.8), ((7.0, 17.2), 2.6)):  # roof units on legs, as in the picture of 2025
        b.box(up((u, v), TOP + 1.3), (w, 1.7, 1.9), **paint(172, 176, 174))
        d.box(up((u, v), TOP + 0.25), (w - 0.3, 0.5, 1.5), color=(70, 70, 70), ao=0.5, skip=("+y", "-y"))
        d.box(up((u, v - 2.6), TOP + 0.7), (0.9, 0.7, 3.4), **metal(186, 188, 186))


def indigo_h(p):
    S, E, N, W = p.faces((U0, V0, U1, V1))
    _west(p, W)
    _signs(p, W)
    _north(p, N)
    _east(p, E)
    _south(p, S)
    _roof(p)
    p.place((U0, V0, U1, V1), 38)
