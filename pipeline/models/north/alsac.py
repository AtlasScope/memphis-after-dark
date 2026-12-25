"""Tamer-Rashid Building, home of the hospital's fundraisers: two blocks with curved fronts and a message on the roof."""
import numpy as np
import shapely

from kit import *  # noqa: F403
from research import bands, ribbon

ROSE = (218, 190, 168)
STOREY = 4.3
BASE = 7.9


def build(S):
    F = S.frame(1628, 1106, -6.9)
    g = level(69.8)
    b, f = S.on(g)
    y = lambda k: g + k
    pat = ribbon(b, OFFICE, STOREY, seed=0.83, glass=(30, 48, 56), frame=(70, 84, 88))
    east(S, F, g, y, pat)
    west(S, F, g, y, pat)
    entrance(S, F, g, y)


def east(S, F, g, y, pat):
    """Four ribbon floors over a tall colonnade, the top one drawn in at both ends for terraces."""
    b, f = S.main, S.fine
    south = [F(*p) for p in smooth([(-7.0, -24.6), (2, -26.6), (11, -26.8), (20, -25.6), (28, -23.2), (36, -20.0), (44, -16.0), (52, -10.6), (58, -5.4), (62.8, 0.2)], 3.2)]
    rest = [F(*p) for p in ((62.8, 0.2), (57.2, 4.8), (53.2, 9.6), (47.2, 23.0), (44.8, 27.2), (33, 22.6), (20, 17.2), (10, 12.7), (-2, 7.7), (-5.6, 4.6))]
    top3 = BASE + 3 * STOREY - STOREY
    bands(b, south, y(BASE), 2, pat, storey=STOREY, sill=1.0, head=3.2, color=ROSE, last=0.0)
    ledge(b, south, y(top3 - 0.02), y(top3 + 1.0), 0.22, color=ROSE, mat=CONCRETE)
    # The third ribbon runs on, the terraces lie on top of it.
    front(b, south, y(top3), y(top3 + STOREY), part=pat, rows=1, color=(70, 84, 82), mat=PAINT)
    ledge(b, south, y(top3 + 3.2), y(top3 + STOREY + 0.9), 0.22, back=0.1, rear=True, color=ROSE, mat=CONCRETE)
    # Top floor and its high parapet, the front that carries the name.
    crown = [F(*p) for p in smooth([(10.8, -24.9), (20, -24.0), (28, -21.7), (36, -18.5), (44, -14.4), (51.0, -9.6)], 3.2)]
    t4 = top3 + STOREY
    front(b, crown, y(t4), y(t4 + STOREY), part=pat, rows=1, color=(70, 84, 82), mat=PAINT)
    ledge(b, crown, y(t4), y(t4 + 1.0), 0.2, color=ROSE, mat=CONCRETE)
    ledge(b, crown, y(t4 + 3.2), y(27.3), 0.2, color=ROSE, mat=CONCRETE)
    side = [crown[-1], F(53.6, -6.2), F(50.6, 7.6)]
    front(b, side, y(t4), y(27.3), color=ROSE, mat=CONCRETE)
    front(b, [F(10.0, -13.6), F(10.8, -24.9)], y(t4), y(27.3), color=ROSE, mat=CONCRETE)
    bands(b, rest, y(-0.7), 5, pat, storey=STOREY, sill=1.0, head=3.2, color=ROSE, last=0.0)
    front(b, [F(50.6, 7.6), *rest[3:]], y(t4), y(27.3), color=ROSE, mat=CONCRETE)
    front(b, rest, g - 1.5, y(0.6), color=ROSE, mat=CONCRETE)
    front(b, [F(-5.6, 4.6), F(-6.0, -15.0), F(10.0, -13.6)], y(BASE), y(27.3), color=ROSE, mat=CONCRETE)
    front(b, [F(-6.0, -15.0), south[0]], g - 1.5, y(t4 + 0.9), color=ROSE, mat=CONCRETE)
    lid(b, south + rest, y(t4), color=(186, 182, 176), ao=0.85)
    high = crown + [F(53.6, -6.2), F(50.6, 7.6)] + rest[3:] + [F(-6.0, -15.0), F(10.0, -13.6)]
    roof(b, high, y(25.8), parapet=1.5, wall=ROSE, color=(196, 194, 190))
    for r in (south[:7], south[-6:] + [F(57.2, 4.8)]):
        railing(f, [(*q, y(t4 + 0.9)) for q in r], h=0.75, post=2.2, kind="glass", color=(176, 182, 182))
    colonnade(S, south, g, y)
    # The name in red on the high parapet.
    red = {"color": (206, 34, 40), "mat": LAMP, "light": 0.12, "prog": WITH_LAMPS, "side": (110, 22, 28)}
    for s, cap, k in (("ALSAC", 1.25, 25.55), ("TAMER-RASHID BUILDING", 0.86, 24.2)):
        w = text_length(s, cap, weight=800, spacing=0.14)
        bent_text(b, s, crown, 15.0 - w / 2 + 3.0, y(k), cap, weight=800, spacing=0.14, depth=0.2, off=0.2, **red)
    roof_garden(S, F, y)
    hull = south + rest
    S.place("sj-tamer-east", "Tamer-Rashid Building, east block", "Home of ALSAC, which Danny Thomas founded in 1957 to raise the money for St. Jude. The roof carries a message for helicopters and planes.", hull, g, y(31))


def colonnade(S, line, g, y):
    """Tall round-the-front porch: precast piers, red panels between their heads, glass well behind."""
    b, f = S.main, S.fine
    back = b.glazing(bay=2.8, storey=7.6, w=2.4, h=6.9, recess=0.1, mull=(1.2, 2.3), bar=0.05, frame=(44, 50, 52), glass=(28, 36, 40), mirror=0.12, blinds=0.0, use=OFFICE, seed=0.33, level=0.03, cool=0.3)
    p = np.asarray(line, float)
    e = np.gradient(p, axis=0)
    n = np.stack([e[:, 1], -e[:, 0]], 1) / np.linalg.norm(e, axis=1, keepdims=True)
    inside = [tuple(q) for q in p - n * 4.4]
    front(b, inside, g - 1.0, y(0.2), color=TAN, mat=CONCRETE)
    front(b, inside, y(0.2), y(7.8), part=back, rows=1, color=(178, 150, 130), mat=CONCRETE, ao=0.7)
    for i in range(len(p) - 1):
        b.flat([up(inside[i], y(7.8)), up(inside[i + 1], y(7.8)), up(p[i + 1], y(7.8)), up(p[i], y(7.8))], [(0, 1, 2, 3)], color=(206, 196, 186), ao=0.5)
    ledge(b, line, y(6.6), y(7.95), 0.0, back=0.5, color=RED, mat=PAINT)
    ledge(b, line, y(7.9), y(BASE + 0.2), 0.22, back=0.1, color=ROSE, mat=CONCRETE)
    ln = length(line)
    count = int(round(ln / 6.2))
    for k in range(count + 1):
        q, t = along(line, np.clip(ln * k / count, 0.75, ln - 0.75))
        post(b, q - t * 0.7, q + t * 0.7, g - 1.0, y(8.0), 0.35, 1.0, color=TAN, mat=CONCRETE)
        f.box(up(q - out_of(t) * 2.6, y(7.74)), (0.4, 0.08, 0.4), color=(255, 228, 192), mat=LAMP, light=0.9, prog=WITH_LAMPS)


def roof_garden(S, F, y):
    """Terrace of red, white and grey slabs, a plant house, and "We love St. Jude" in letters six metres high."""
    b, f = S.main, S.fine
    a = 23.6
    G = S.frame(*np.add(F(30.0, 1.0), S.origin), -6.9 + a)
    top = y(29.6)
    house = [(-17.2, -8.4), (15.6, -5.0), (16.0, 5.0), (-16.6, 5.4)]
    q = [G(*p) for p in house]
    front(b, [*q, q[0]], y(25.7), y(30.3), color=(206, 196, 184), mat=CLADDING)
    roof(b, q, top, parapet=0.7, wall=(206, 196, 184), color=(150, 150, 146), mat=CLADDING)
    fans(b, G, -15.4, -6.2, -7.4, 0.6, top - 1.2, 1, 2, r=1.7, h=2.0)
    rng = np.random.default_rng(1957)
    deck = shapely.Polygon([F(*p) for p in ((-4.8, 4.0), (-1.5, 6.8), (10, 11.8), (20, 16.3), (33, 21.7), (44.3, 26.1), (46.3, 22.7), (52.0, 9.4), (50.0, 7.0), (52.5, -3.0), (44.0, 3.0), (12.0, -12.0), (-5.2, -14.0))]).buffer(-0.4)
    deck = deck.difference(shapely.Polygon(q).buffer(0.5))
    step = 1.45
    for i in range(-30, 31):
        for j in range(-16, 24):
            c = shapely.Point(G(i * step, j * step))
            if not deck.contains(c.buffer(0.8)):
                continue
            r = rng.random()
            red = 0.62 - 0.020 * (i + 24)
            color = (178, 70, 78) if r < max(0.08, red * 0.7) else (232, 230, 224) if r < 0.62 else None
            if color:
                u, v = i * step, j * step
                b.flat([G.at(u, v, y(25.84)), G.at(u + step, v, y(25.84)), G.at(u + step, v + step, y(25.84)), G.at(u, v + step, y(25.84))], [(0, 1, 2, 3)], color=color)
    # White membrane with the message, read from the south.
    white = [F(*p) for p in ((11.5, -23.2), (20, -22.6), (28, -20.3), (36, -17.1), (44, -13.0), (50.2, -8.8), (50.4, -5.6), (44, -4.4), (28.5, -11.6), (13.5, -14.6))]
    lid(b, white, y(25.86), color=(236, 235, 230))
    rose = {"color": (196, 34, 66), "mat": PAINT}
    for what, u, v, turn, size in (("We", 23.2, -19.4, 17, 4.9), ("heart", 34.2, -13.4, 24, 6.4), ("child", 43.8, -12.2, 30, 5.2)):
        r = np.radians(-6.9 + turn)
        right, upward = (np.cos(r), 0, -np.sin(r)), (-np.sin(r), 0, -np.cos(r))
        at = F.at(u, v, y(25.86))
        if what == "We":
            b.text("We", at, right=right, up=upward, cap=size, font="open-sans", weight=700, depth=0.05, **rose)
        else:
            plate(b, child(size) if what == "child" else shapely.affinity.translate(heart(size), 0, size * 0.42), at, right, upward, depth=0.05, **rose)


def west(S, F, g, y, pat):
    """Taller block of 2018: eight ribbon floors whose south-east corner is one broad curve."""
    b, f = S.main, S.fine
    bend = smooth([(-22.5, -23.2), (-16.5, -24.2), (-12.0, -21.8), (-8.6, -16.8), (-6.0, -9.0), (-4.8, 0.5), (-5.0, 8.0), (-6.0, 15.2)], 2.6)
    line = [F(*p) for p in [(-67.0, -8.2), (-55.0, -12.6), (-40.0, -17.8), *bend]]
    back = [F(*p) for p in ((-6.0, 15.2), (-52.0, 27.3), (-61.6, 27.3), (-67.0, -8.2))]
    n = 8
    top = BASE + n * STOREY
    h = 44.5
    bands(b, line, y(BASE), n, pat, storey=STOREY, sill=1.0, head=3.2, color=ROSE, last=h - top)
    bands(b, back, y(-0.7), n + 2, pat, storey=STOREY, sill=1.0, head=3.2, color=ROSE, last=h - top)
    front(b, back, g - 1.5, y(0.6), color=ROSE, mat=CONCRETE)
    ring = line + back[1:-1]
    roof(b, ring, y(h - 0.9), parapet=0.9, wall=ROSE)
    P = S.frame(*np.add(F(-32.0, 1.5), S.origin), -6.9 - 9.5)
    plant = P.rect(-27, -6.5, 17, 6.5)
    front(b, [*plant, plant[0]], y(h - 0.9), y(h + 2.9), color=(222, 214, 204), mat=CLADDING)
    pit = P.rect(-5, -5, 15.5, 5)
    roof(b, plant, y(h + 2.3), parapet=0.6, wall=(222, 214, 204), mat=CLADDING, holes=[pit])
    lid(b, pit, y(h - 0.6), color=(90, 92, 94), ao=0.6)
    r = ccw(pit)
    for p, c in zip(r, np.roll(r, -1, 0)):
        b.wall((c[0], -c[1]), (p[0], -p[1]), y(h - 0.6), y(h + 2.3), color=(190, 186, 180), mat=CORRUGATED, ao=0.7)
    fans(b, P, -4, -4, 4.5, 4, y(h - 0.5), 1, 2, r=2.0, h=2.0)
    equipment(f, F.rect(-60, -8, -46, 20), y(h - 0.9), seed=21, density=0.6, big=False)
    colonnade(S, line, g, y)
    S.place("sj-tamer-west", "Tamer-Rashid Building, west block", "Ten levels of ALSAC offices behind one broad curve of glass. In the aerial survey of 2017 it was still a bare steel frame.", ring, g, y(h))


def entrance(S, F, g, y):
    """Red canopy between the two blocks, with a domed skylight and the name in white."""
    b, f = S.main, S.fine
    q = F.rect(-9.0, -34.0, 4.5, -25.0)
    b.prism(shapely.Polygon(ccw(q)), y(5.0), y(6.7), bottom=True, color=(176, 32, 40), mat=PAINT)
    lid(b, F.rect(-8.6, -33.6, 4.1, -25.4), y(6.72), color=ROOF)
    for u, v in ((-8.2, -33.2), (3.7, -33.2), (-8.2, -28.5), (3.7, -28.5)):
        b.box(F.at(u, v, y(2.4)), (1.0, 6.4, 1.0), yaw=F.heading, color=TAN, mat=CONCRETE)
    a = np.linspace(0, np.pi / 2, 7)
    turned(b, [(2.5 * np.cos(k), 1.7 * np.sin(k)) for k in a[:-1]] + [(0.0, 1.7)], F.at(-2.0, -29.0, y(6.7)), 20, color=(150, 160, 164), mat=GLASS)
    f.lathe([(2.6, 0.0), (2.6, 0.35), (2.45, 0.35)], center=F.at(-2.0, -29.0, y(6.7)), sides=16, color=(214, 214, 210), mat=PAINT)
    f.text("TAMER-RASHID BUILDING", F.at(-2.25, -34.0, y(5.55)), right=(F.u[0], 0, -F.u[1]), cap=0.55, font="open-sans", weight=700, depth=0.08, color=(244, 240, 232), mat=LAMP, light=0.15, prog=WITH_LAMPS)
    for u in (-6, -2, 2):
        f.box(F.at(u, -30.5, y(4.97)), (0.5, 0.06, 0.5), color=(255, 230, 196), mat=LAMP, light=1.2, prog=WITH_LAMPS)
