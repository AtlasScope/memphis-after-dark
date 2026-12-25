"""The walk down Main Street: Kress, Porter, SpringHill, Number 10, William Len and the bank hall behind them."""
import numpy as np
import shapely

from .kit import *  # noqa: F403
from .site import rect


def kress(p):
    """S. H. Kress & Co., 1927: three bays of steel windows in coloured terracotta, and a copper pyramid over the middle."""
    b, d = p.b, p.d
    cream = dict(color=from_photo(212, 196, 164), mat=STONE)
    gold, teal = dict(color=from_photo(198, 134, 56), mat=PAINT), dict(color=from_photo(54, 104, 102), mat=PAINT)
    brick = dict(color=from_photo(128, 74, 58), mat=BRICK)
    plan = (-23, -10, 23, 12.5)
    S, E, N, W = p.faces(plan)
    top, eave = 20.3, 18.0
    # Brick behind the front: two plain party walls and a back with plain sashes.
    for f in (S, N):
        f.wall(0, f.L, -1.5, top - 0.6, **brick)
    N.win(14, 40, 6.5, 18.5, 3, 7, dict(w=1.3, h=2.2, recess=0.12, mull=(0, 1.1), frame=(120, 116, 108), use=HOTEL), out=0.02, **brick)
    W.wall(0, W.L, -1.5, 5, **brick)
    W.win(0, W.L, 5, top - 0.6, 3, 6, dict(w=1.7, h=2.4, recess=0.14, mull=(0.57, 0.8), frame=(110, 108, 102), use=HOTEL), **brick)

    # The front: corner piers, a middle bay as wide as the tower above it, slim shafts between the windows.
    mid = (6.7, 15.8)
    bays = [(1.1, mid[0] - 0.6), (mid[0] + 0.6, mid[1] - 0.6), (mid[1] + 0.6, E.L - 1.1)]
    posts = [(0, 1.1), (mid[0] - 0.6, mid[0] + 0.6), (mid[1] - 0.6, mid[1] + 0.6), (E.L - 1.1, E.L)]
    foot, sill = 5.0, 6.1
    step = (eave - 0.35 - sill) / 3
    E.blocks([(q, r, -1.5, eave) for q, r in posts], 0.0, -0.5, faces="flr", **cream)
    E.blocks([(q + 0.28, r - 0.28, sill + 0.5, eave - 0.7) for q, r in posts], 0.09, 0.0, faces="flrtb", **(cream | {"color": (222, 208, 178)}))
    E.blocks([(q, r, -1.5, 0.9) for q, r in posts], 0.1, 0.0, faces="flrt", color=(58, 62, 60), mat=STONE)
    for k, (q, r) in enumerate(bays):
        n = 4 if k == 1 else 3
        w = (r - q) / n
        E.win(q, r, sill, eave - 0.35, 3, n, dict(w=w - 0.44, h=step - 1.25, lift=0.32, recess=0.16, mull=((w - 0.44) / 4, (step - 1.25) / 5), bar=0.03, frame=(60, 66, 62), glass=(30, 34, 36), use=HOTEL, level=0.012, blinds=0.15), out=-0.5, **teal)
        E.blocks([(q + w * i - 0.17, q + w * i + 0.17, sill, eave - 0.35) for i in range(1, n)], -0.22, -0.5, faces="flr", **cream)
        # Spandrels: a gilt frame round a shield and garlands.
        for row in range(3):
            y = sill + row * step
            E.blocks([(q + w * i + 0.17, q + w * (i + 1) - 0.17, y + h0, y + h1) for i in range(n) for h0, h1 in ((0.0, 0.09), (0.86, 0.98))], -0.38, -0.5, faces="ftb", **gold)
            SHIELD.press(d, E, [q + w * (i + 0.5) for i in range(n)], y + 0.12, -0.49, 0.72)
        E.blocks([(q, r, eave - 0.35, eave), (q, r, eave - 0.02, eave + 0.01)], [-0.1, 0.0], [-0.5, -0.1], faces="fb", **cream)
        E.shop(q, r, foot, depth=0.7, bulk=0.55, transom=1.1, lights=3 if k != 1 else 4, door=((q + r) / 2, 2.3) if k == 1 else None, frame=(120, 92, 54), stall=dict(color=(58, 62, 60), mat=STONE), reveal=cream, use=HOTEL + ONE_ROOM, number="9")
    # Sign band and the two gilt lines that run round it.
    E.blocks([(0, E.L, foot, sill)], 0.05, -0.5, faces="ftb", **cream)
    E.run([(0, 0), (0.12, 0.02), (0.2, 0.1), (0.2, 0.2), (0.06, 0.26), (0, 0.26)], foot - 0.02, out=0.05, **gold)
    E.run([(0, 0), (0.16, 0.06), (0.16, 0.16), (0, 0.2)], sill - 0.18, out=0.05, **gold)
    ROSE.press(d, E, E.row(0.62), (foot + sill) / 2 + 0.02, 0.05, 0.2)
    # Cornice with its row of small lamps.
    E.run([(0, 0), (0.1, 0.0), (0.1, 0.35), (0.28, 0.5), (0.42, 0.55), (0.42, 0.75), (0.5, 0.82), (0.5, 0.95), (0, 1.0)], eave, **cream)
    E.run([(0, 0), (0.09, 0.03), (0.09, 0.15), (0, 0.18)], eave + 0.1, out=0.1, **gold)
    BULB.press(d, E, E.row(0.75), eave + 0.5, 0.36, 1.0)
    ROSE.press(d, E, E.row(1.5), eave - 0.22, 0.0, 0.17)
    # Parapet: panels pierced like a balustrade between the piers that run through.
    for q, r in ((0.9, mid[0] + 0.02), (mid[1] - 0.02, E.L - 0.9)):
        E.blocks([(q, r, eave + 0.9, top + 0.15)], -0.05, -0.4, faces="fti", **cream)
        crest(E, eave + 1.2, "arch", -0.045, tall=0.8, step=0.42, wide=0.17, s0=q + 0.15, s1=r - 0.15, look=cream)
        E.run([(0, 0), (0.12, 0.05), (0.12, 0.2), (-0.35, 0.2)], top - 0.05, q, r, out=-0.05, **cream)
    E.blocks([(q, r, eave + 0.9, top + 0.55) for q, r in (posts[0], posts[3])], 0.06, -0.8, faces="flrti", **cream)
    ANTEFIX.press(d, E, [0.55, E.L - 0.55], top + 0.55, -0.3, 1.0)
    # The low tower: an ornamented attic with the name, a cornice and the copper pyramid with its flagpole.
    t0, t1 = 23.4, 27.2
    a = [(14.0, -3.3), (23.05, -3.3), (23.05, 5.8), (14.0, 5.8)]
    for i, f in enumerate(p.faces(a)):
        if i == 1:
            f.blocks([(0, f.L, eave + 0.9, t0)], 0.0, -0.4, faces="flr", **cream)
        else:
            f.wall(0, f.L, 19.3, t0, **cream)
        f.blocks([(s - 0.3, s + 0.3, eave + 1.2 if i == 1 else 20, t0 - 0.3) for s in (0.45, f.L - 0.45)], 0.14, 0.0, faces="flrtb", **cream)
    F = p.faces(a)[1]
    crest(F, eave + 3.35, "arch", 0.02, tall=1.5, step=0.75, wide=0.25, s0=1.0, s1=F.L - 1.0, look=teal, deep=0.2)
    F.blocks([(1.0, F.L - 1.0, eave + 1.35, eave + 3.0)], 0.06, 0.0, faces="flrtb", **teal)
    F.blocks([(1.0, F.L - 1.0, y, y + 0.1) for y in (eave + 1.35, eave + 2.9)], 0.13, 0.0, faces="flrtb", **gold)
    F.text("KRESS", F.L / 2, eave + 1.78, 0.8, 0.07, "cinzel", weight=900, spacing=0.28, depth=0.07, side=(120, 78, 30), **gold)
    sweep(b, a, [(0, 0), (0.12, 0.02), (0.3, 0.22), (0.3, 0.42), (0.0, 0.5)], t0 - 0.3, **cream)
    copper = dict(color=from_photo(104, 146, 124), mat=PAINT)
    slopes(b, grow(a, 0.18), t0 + 0.2, t0 + 0.75, 0.55, cap=False, **copper)
    spire(b, grow(a, -0.37), t0 + 0.75, t1, **copper)
    c = np.mean(a, 0)
    for q, r in zip(ccw(a), np.roll(ccw(a), -1, 0)):  # standing seams
        for k in np.linspace(0.12, 0.88, 7):
            e = q + (r - q) * k
            top_k = 1 - 2 * abs(k - 0.5)
            m = e + (c - e) * 0.045
            d.beam(up(m, t0 + 0.72), up(m + (c - m) * top_k * 0.98, t0 + 0.78 + (t1 - t0 - 0.75) * top_k * 0.98), 0.05, 0.07, color=from_photo(84, 124, 104), mat=PAINT)
    mast(b, c, t1 - 0.1, t1 + 5.2, 0.06, (214, 212, 204))
    # Roof.
    roof(b, rect(-23, -10, 22.7, 12.5), 19.3, top - 0.6, 0.35, (142, 144, 144), brick, dict(color=(150, 146, 138), mat=STONE))
    house(b, rect(-22.8, -9.8, -13.5, -5), 19.2, 22, brick, lip=0.3)
    house(b, rect(8, -7, 13.6, 0), 19.2, 21, dict(color=(150, 148, 142)), lip=0.2)
    equipment(d, rect(-12, -9, 7, 11.5), 19.3, seed=5, density=1.2, big=False)
    p.place(plan, 27.2)


def porter(p):
    """D. T. Porter Building, 1895: brown brick and tan terracotta over a limestone base, a taller north end, a painted south wall."""
    b, d = p.b, p.d
    lime, tan = stone(206, 200, 188), stone(196, 152, 112)
    red = brick(142, 90, 76)
    low, high = (-6.5, -12.1, 6.5, 4.0), (-6.5, 4.0, 6.5, 12.1)
    W, N, S, E = p.face((-6.5, 12.1), (-6.5, -12.1)), p.face((6.5, 12.1), (-6.5, 12.1)), p.face((-6.5, -12.1), (6.5, -12.1)), p.face((6.5, -12.1), (6.5, 12.1))
    base, step, eave = 8.5, 3.55, 40.45
    opening = dict(w=2.7, h=2.3, mull=(1.35, 1.15), bar=0.06, recess=0.12, frame=(70, 52, 44), use=FLATS, blinds=0.45)
    fl = lambda k: base + (k - 3) * step  # foot of storey k
    for f, n, arched, tall in ((W, 6, (2, 3, 4), (2, 3, 4)), (N, 3, (1,), (1,))):
        bay = f.L / n
        mid = [bay * (k + 0.5) for k in range(n)]
        half = 1.5
        # Limestone base: one tall window to a bay above a plinth, a crowning cornice.
        door = 4 if f is W else None
        g = f.lowest(0, f.L)
        posts = [(0, mid[0] - half), *[(mid[k] + half, mid[k + 1] - half) for k in range(n - 1)], (mid[-1] + half, f.L)]
        f.blocks([(q, r, g - 1.0, base - 0.9) for q, r in posts], 0.0, -0.6, faces="flr", **lime)
        f.blocks([(0, f.L, base - 1.5, base)], 0.0, -0.6, faces="fb", **lime)
        f.blocks([(q + 0.12, r - 0.12, base - 1.9, base - 1.5) for q, r in posts], 0.1, 0.0, **lime)
        for k, c in enumerate(mid):
            if k != door:
                f.blocks([(c - half, c + half, g - 1.0, 1.5)], -0.12, -0.6, faces="ft", **tone(lime, 0.9))
                f.pane(c - half, c + half, 1.5, 5.2, -0.6, (2, 1), bar=0.07, frame=(58, 46, 40), shop=True, use=SHOP, level=0.016, blinds=0.35)
                f.pane(c - half, c + half, 5.2, base - 1.5, -0.6, (2, 1), bar=0.07, frame=(58, 46, 40), use=FLATS, blinds=0.5)
                f.blocks([(c - half, c + half, 5.05, 5.3)], -0.45, -0.6, faces="ftb", color=from_photo(58, 46, 40), mat=PAINT)
                f.awning(c - half + 0.05, c + half - 0.05, 4.3, 1.1, 0.6, (92, 40, 38), 0.2) if f is W and k == 5 else None
        f.run([(0, 0), (0.14, 0.0), (0.14, 0.2), (0.3, 0.34), (0.34, 0.5), (0.5, 0.6), (0.5, 0.75), (0, 0.85)], base - 0.45, caps=(f is N, f is W), **lime)
        # Brick shaft. Storeys 5, 8, 10 and 11 end in arches, not all in the same bays.
        pier = [(0, mid[0] - 1.45), *[(mid[k] + 1.45, mid[k + 1] - 1.45) for k in range(n - 1)], (mid[-1] + 1.45, f.L)]
        f.blocks([(q, r, base, fl(11)) for q, r in pier], 0.0, -0.35, faces="flr", **red)
        for k, c in enumerate(mid):
            rows = {q: "a" for q in ((5,) if k in arched else ()) + ((10,) if k in tall else (8,))}
            run_from = 3
            for q in (*range(3, 11), 11):
                if q == 11 or q in rows:
                    if q > run_from:
                        f.win(c - 1.45, c + 1.45, fl(run_from), fl(q), q - run_from, 1, opening | dict(lift=0.1), out=-0.35, **tan)
                        f.blocks([(c - 1.45, c + 1.45, fl(q), fl(q))], 0.0, -0.35, faces="b", **red)
                    if q in rows:
                        f.blocks([(c - 1.45, c + 1.45, fl(q), fl(q + 1))], 0.0, -0.35, faces="tb", **red)
                        arches(f, [c], 2.5, fl(q) + 2.0, fl(q), fl(q + 1), fl(q) + 0.55, 0.35, red, dict(mull=(2, 3), bar=0.06, frame=(70, 52, 44), use=FLATS, color=tan["color"], blinds=0.4), (0.24, 0.1, tan), 1.2, c - 1.45, c + 1.45, 8, tan)
                    run_from = q + 1
        plain = [(k, q) for k in range(n) for q in range(3, 11) if not (q == 5 and k in arched or q == (10 if k in tall else 8))]
        f.blocks([(mid[k] - 1.45, mid[k] + 1.45, fl(q) + h0, fl(q) + h1) for k, q in plain for h0, h1 in ((0.42, 0.62), (3.0, 3.22))], -0.22, -0.35, faces="ftb", fine=True, **tone(tan, 1.12))
        PANEL.press(d, f, [mid[k] for k, q in plain], [fl(q) + 0.02 for k, q in plain], -0.34)
        CAPITAL.press(d, f, sorted({round(mid[k] + e * 1.72, 2) for k in arched for e in (-1, 1)}), fl(5) + 1.55, 0.0)
        f.run([(0, 0), (0.16, 0.05), (0.16, 0.2), (0.4, 0.34), (0.4, 0.46), (0, 0.55)], fl(6) - 0.3, caps=(f is N, f is W), **tone(tan, 0.95))
        f.run([(0, 0), (0.12, 0.04), (0.12, 0.16), (0.3, 0.26), (0.3, 0.36), (0, 0.42)], fl(9) - 0.22, 0, 2 * bay if n == 6 else bay, **tone(tan, 0.95))
        # The arcade of the eleventh storey and the heavy cornice.
        small = [c + e * 0.75 for c in mid for e in (-1, 1)]
        arches(f, small, 0.95, fl(11) + 2.35, fl(11), eave, fl(11) + 0.75, 0.3, red, dict(mull=(1, 2), bar=0.06, frame=(70, 52, 44), use=FLATS, color=tan["color"]), (0.17, 0.08, tan), steps=8, reveal=tan)
        f.run([(0, 0), (0.12, 0.02), (0.12, 0.12), (0, 0.16)], fl(11) + 0.45, caps=(f is N, f is W), **tan)
    crown = [(0, 0), (0.1, 0.0), (0.1, 0.3), (0.25, 0.42), (0.75, 0.62), (0.78, 0.95), (0.9, 1.1), (0.9, 1.25), (0, 1.3)]
    lead = tone(tan, 0.9)
    run(b, [(6.5, 4.0), (6.5, 12.1), (-6.5, 12.1), (-6.5, -12.1), (-5.0, -12.1)], crown, eave, **lead)
    for f in (W, N):
        f.studs(f.row(0.62), 0.22, eave + 0.32, eave + 0.62, 0.66, 0.1, **lead)
    # One more low storey over the north end, then a balustrade with ball finials.
    lift = 43.9
    for f in p.faces(high):
        f.wall(0, f.L, eave + 1.2, lift, **red)
        n = max(2, int(round(f.L / 2.1)))
        if f.o @ E.o < 0.5:
            crest(f, eave + 1.45, "arch", 0.01, tall=1.45, step=1.05, wide=0.45, s0=0.5, s1=f.L - 0.5, look=red, deep=0.2)
    sweep(b, rect(*high), [(0, 0), (0.12, 0.02), (0.2, 0.2), (0.7, 0.35), (0.75, 0.6), (0, 0.65)], lift - 0.2, **lead)
    for ring, y in ((high, lift + 0.4), (low, eave + 1.25)):
        r = rect(*ring)
        for f in (p.face(r[3], r[0]), p.face(r[2], r[3])):
            if ring is low and f.o @ N.o > 0.9:
                continue
            f.blocks([(0, f.L, y, y + 0.16), (0, f.L, y + 0.8, y + 0.95)], 0.12, -0.24, faces="ftb", **tan)
            f.blocks([(0, f.L, y - 0.85, y + 0.95)], -0.05, -0.24, faces="lri", **red)
            crest(f, y + 0.16, "baluster", 0.0, tall=0.64, step=0.26, wide=0.12, look=tan, deep=0.16)
            f.sub(0, f.L, -0.2).wall(0, f.L, y, y + 0.9, **red)
            at = f.row(4.0, size=0.6, ends=True)
            f.studs(at, 0.5, y, y + 1.05, 0.2, -0.2, "flrt", False, **tan)
            BALL.press(d, f, at, y + 1.05, 0.0)
    # East side: blank but for one tall slot of glass; south side: the mural.
    g = E.lowest(0, E.L)
    E.wall(0, E.L, g - 1, 3.0, **tone(lime, 0.95))
    E.blocks([(0, 14.2, 3.0, eave + 1.9), (15.6, E.L, 3.0, eave + 1.9)], 0.0, -0.25, faces="flr", **red)
    E.pane(14.2, 15.6, 3.0, eave + 1.9, -0.25, (3, 12), bar=0.05, frame=(60, 60, 60), use=FLATS, color=red["color"], blinds=0.1)
    S.wall(0, S.L, S.lowest(0, S.L) - 1, eave + 1.9, **red)
    _high_cotton(S, 0.95, 18.3, 11.2, 21.0)
    S.sheet(shapely.box(0.95, 39.75, 12.5, 41.35), 0.014, color=(62, 54, 48))
    S.text("BUILDING", 12.2, 40.12, 0.86, 0.02, "oswald", weight=600, spacing=0.12, align="right", depth=0.01, color=(198, 190, 172))
    S.text("PORTER", 6.4, 40.12, 0.86, 0.02, "oswald", weight=600, spacing=0.12, align="right", depth=0.01, color=(92, 82, 74))
    # Entrance: a shallow portico of granite columns up its steps, in the fifth bay from Court Square.
    c = W.L / 6 * 4.5
    g = W.low(c)
    W.blocks([(c - 1.5, c + 1.5, 5.6, base - 1.5)], -0.3, -0.6, faces="fb", **lime)
    W.pane(c - 1.5, c + 1.5, 1.22, 5.6, -0.6, (2, 2), bar=0.09, frame=(64, 48, 40), use=HOTEL, level=0.012, blinds=0.0)
    W.blocks([(c - 1.95, c + 1.95, 5.0, 5.35), (c - 1.95, c + 1.95, 5.35, 5.95), (c - 2.05, c + 2.05, 5.95, 6.15), (c - 2.2, c + 2.2, 6.15, 6.35)], [0.85, 0.78, 0.92, 1.1], 0.0, **lime)
    W.text("DR. D. T. PORTER", c, 5.5, 0.26, 0.79, "cinzel", weight=700, depth=0.015, color=(96, 90, 80))
    W.number("10", c, 4.62, -0.58, 0.22)
    COLUMN_RED.press(b, W, [c - 1.55, c + 1.55], 1.2, 0.48)
    W.blocks([(c - 2.0, c - 1.1, g - 1, 1.2), (c + 1.1, c + 2.0, g - 1, 1.2)], 0.95, 0.0, faces="flrt", **stone(150, 144, 138))
    n = max(3, int(round((1.2 - g) / 0.17)))
    W.blocks([(c - 1.1, c + 1.1, g - 0.5, g + (1.2 - g) * (k + 1) / n) for k in range(n)], [1.25 - 0.27 * k for k in range(n)], -0.6, faces="ft", **stone(160, 154, 146))
    N.text("DR. D. T. PORTER", N.L / 2, base - 1.2, 0.34, 0.01, "cinzel", weight=700, depth=0.015, color=(110, 104, 94))
    # Roof: two levels, a plant room, a tall flue.
    roof(b, rect(*low), 41.4, eave + 1.9, 0.3, (146, 142, 134), red)
    roof(b, rect(*high), lift + 0.05, lift + 0.45, 0.3, (146, 142, 134), red)
    house(b, rect(1.0, -11.0, 6.3, -3.2), 41.3, 45.2, red)
    house(b, rect(-1.0, -4.8, 1.0, -0.9), 41.3, 44.6, red)
    house(b, rect(1.0, -3.2, 3.4, 0.6), 41.3, 43.6, red)
    b.box(up((1.9, -5.4), 46.4), (1.1, 3.2, 1.1), **brick(120, 72, 60))
    p.place((-6.5, -12.1, 6.5, 12.1), 45)


def _high_cotton(f, s0, h0, W, H):
    """The mural on the south wall, redrawn from the photograph of 1977 and the colours it had in 2015."""
    gold, white, flame, brown = paint(238, 194, 92), paint(236, 230, 214), paint(188, 78, 46), paint(112, 58, 42)
    box, disc = shapely.box, lambda x, y, r: shapely.Point(x, y).buffer(r, quad_segs=10)
    both = lambda g: shapely.union_all([g, shapely.affinity.scale(g, -1, 1, origin=(W / 2, 0))])

    def hook(x, y, r0, r1, tops):
        """A band that comes down, turns round a half circle about (x, y) and goes up again."""
        half = disc(x, y, r1).difference(disc(x, y, r0)).intersection(box(0, 0, W, y))
        return shapely.union_all([half, box(x - r1, y, x - r0, tops[0]), box(x + r0, y, x + r1, tops[1])])

    def gate(x, r0, r1, foot, spring):
        """An upright arch band: two legs and a round head."""
        half = disc(x, spring, r1).difference(disc(x, spring, r0)).intersection(box(0, spring, W, H))
        return shapely.union_all([half, box(x - r1, foot, x - r0, spring), box(x + r0, foot, x + r1, spring)])

    x, y = 3.02, 2.6
    flames = shapely.Polygon([(0.95, 9.8), (0.95, 13.0), (1.2, 12.75), (1.55, 13.1), (1.9, 12.75), (2.25, 13.15), (2.7, 12.6), (3.1, 12.35), (3.5, 12.5), (4.0, 12.7), (4.0, 11.5), (3.55, 11.1), (3.55, 9.8)])
    slots = [box(1.62, 9.8, 1.98, 11.9), box(2.62, 9.8, 2.95, 12.0)]
    arch = 17.6
    drop = shapely.Polygon([(4.9, 16.2), (5.6, 14.6), (5.6, 17.4), (4.9, 17.6)])
    boll = shapely.union_all([disc(5.6, 13.9, 1.05), disc(4.75, 13.3, 0.85), disc(6.45, 13.3, 0.85), disc(4.75, 12.55, 0.75), disc(6.45, 12.55, 0.75), disc(5.6, 12.6, 1.1)])
    leaf = lambda a: shapely.affinity.rotate(shapely.affinity.scale(disc(0, 0.42, 0.42), 0.42, 1.0, origin=(0, 0)), a, origin=(0, 0))
    leaves = shapely.affinity.translate(shapely.union_all([shapely.affinity.scale(leaf(0), 1.3, 1.5, origin=(0, 0)), leaf(75), leaf(-75), box(-0.09, -2.6, 0.09, 0.3)]), 5.6, 12.3)
    layers = [
        (box(0, 0, W, H), white),
        (box(0.92, 2.6, W - 0.92, 17.4), gold),
        (both(hook(x, y, 1.5, 2.1, (9.8, 9.8))), gold),
        (both(box(x + 1.22, y, x + 1.62, 12.2)), white),
        (both(hook(x, y, 1.22, 1.5, (9.8, 9.6))), white),
        (both(box(x - 1.12, 6.4, x - 0.3, 9.8)), white),
        (both(hook(x, y, 0.62, 1.22, (5.7, y))), brown),
        (both(hook(x, y, 0.42, 0.62, (6.4, 9.8))), white),
        (both(box(x + 0.5, y + 0.4, x + 0.58, 5.4)), brown),
        (both(flames), flame),
        (both(shapely.union_all(slots)), gold),
        (both(gate(3.02, 1.5, 2.1, 16.4, arch + 0.9)), flame),
        (both(gate(3.02, 1.0, 1.5, 15.9, arch + 0.9)), gold),
        (both(gate(3.02, 0.72, 1.0, 15.6, arch + 0.9)), white),
        (both(gate(3.02, 0.0, 0.72, 16.6, arch + 0.9)), brown),
        (both(box(3.0, 16.7, 3.25, 19.0)), white),
        (both(drop), white),
        (boll, white),
        (leaves, brown),
    ]
    painted(f, [(shapely.affinity.translate(g.intersection(box(0, 0, W, H)), s0, h0), c) for g, c in layers])


def springhill(p):
    """Hotel of 2002: white pilasters, navy strips between them, and a curved gable in the middle of each long side."""
    b, d = p.b, p.d
    white, navy, trim = matte(224, 222, 214), matte(74, 96, 134), paint(240, 239, 234)
    base = stone(186, 172, 150)
    u0, u1, v0, v1, top = -10.5, 9.0, -22.5, 22.5, 21.7
    glass = dict(w=1.55, h=1.5, recess=0.1, mull=(0.775, 0), bar=0.04, frame=(222, 220, 214), glass=(26, 32, 38), use=HOTEL, lift=0.05)
    first = 4.6
    S, E, N, W = p.faces((u0, v0, u1, v1))
    for f, groups in ((E, [1] * 5), (W, [1] * 5)):  # wings on both sides of the gabled middle
        cut = (17.5, 33.5) if f is E else (12.5, 26.5)
        for q, r in ((0, cut[0]), (cut[1], f.L)):
            n = max(3, int(round((r - q) / 3.6)))
            f.bays(first, top - 0.9, 6, [1] * n, 2.3, glass, 0.16, None, white, navy, s0=q, s1=r)
    for f in (S, N):
        f.bays(first, top - 0.9, 6, [1] * 4, 2.3, glass, 0.16, 1.6, white, navy)
    # The gabled middles stand forward and rise past the parapet in a segment of a circle.
    for f, (q, r), out in ((E, (17.5, 33.5), 3.0), (W, (12.5, 26.5), 2.0)):
        g = f.sub(q, r, out)
        n = 5 if f is E else 4
        g.bays(first, top - 0.4, 6, [1] * n, 2.3, glass, 0.2, 0.9, white, navy)
        L = g.L
        x = np.linspace(0, L, 13)
        rise = lambda s, k=0.0: 24.6 + 1.9 * np.sin(np.pi * np.clip((s - 1.6) / (L - 3.2), 0, 1)) ** 0.85 + k  # flat shoulders, an arc between them
        head = shapely.Polygon([(0, top - 0.4), (L, top - 0.4), *[(s, rise(s)) for s in x[::-1]]])
        g.sheet(head, 0.0, **white)
        band = shapely.Polygon([*[(s, rise(s, 0.45)) for s in x], *[(s, rise(s, -0.35)) for s in x[::-1]]])
        g.sheet(band, 0.35, 0.0, **trim)
        quads(b, [[g.at(s0, rise(s0, 0.45), 0.35), g.at(s1, rise(s1, 0.45), 0.35), g.at(s1, rise(s1, 0.45), -out - 3), g.at(s0, rise(s0, 0.45), -out - 3)] for s0, s1 in zip(x, x[1:])], **matte(112, 116, 122))
        r = p.face(g.plan(L, -out - 3), g.plan(0, -out - 3))  # the back of the gable, seen across the roof
        r.sheet(shapely.Polygon([(0, top - 0.4), (L, top - 0.4), *[(s, rise(s, 0.45)) for s in x[::-1]]]), 0.0, **white)
        g.sheet(shapely.box(L / 2 - 4.9, top + 0.5, L / 2 + 4.9, top + 2.4), 0.12, 0.0, **paint(40, 58, 104))
        letters(g, "SPRINGHILL SUITES", L / 2, top + 1.52, 0.52, paint(240, 240, 238), "montserrat", 0.12, weight=700, spacing=0.06, out=0.13, depth=0.05)
        letters(g, "MARRIOTT", L / 2, top + 0.8, 0.34, paint(240, 240, 238), "montserrat", 0.12, weight=600, spacing=0.12, out=0.13, depth=0.05)
        for k in (0, 1):  # cheeks
            a, c = (g.plan(0, -out), g.plan(0)) if k == 0 else (g.plan(L), g.plan(L, -out))
            h = p.face(a, c)
            h.win(0, h.L, first, top - 0.4, 6, 1, glass | dict(w=0.9, mull=(0, 0)), **white)
            far = p.face(g.plan(0, -out - 3), g.plan(0)) if k == 0 else p.face(g.plan(L), g.plan(L, -out - 3))
            far.wall(0, far.L, top - 0.4, rise(0, 0.45), **white)
            h.wall(0, h.L, h.lowest(0, h.L) - 1, first, **base)
        gd = g.lowest(0, L)
        n = 4
        w = L / n
        g.blocks([(w * k - (0.45 if k else 0), w * k + (0.45 if k < n else 0), gd - 1, first) for k in range(n + 1)], 0.0, -0.4, faces="flr", **base)
        for k in range(n):
            g.shop(w * k + 0.45, w * (k + 1) - 0.45, first - 0.7, 0.4, 0.4, 0.7, 3, ((k + 0.5) * w, 1.9) if k == 1 else None, (228, 226, 220), base, base, use=HOTEL + ONE_ROOM)
        g.blocks([(0, L, first - 0.7, first)], 0.0, -0.4, faces="fb", **base)
        g.run([(0, 0), (0.12, 0), (0.12, 0.28), (0, 0.32)], first - 0.1, **trim)
    for f in (S, E, N, W):
        parts = [(0, f.L)] if f in (S, N) else [(0, 17.5), (33.5, f.L)] if f is E else [(0, 12.5), (26.5, f.L)]
        for q, r in parts:
            n = max(2, int(round((r - q) / 4.2)))
            w = (r - q) / n
            g = f.lowest(q, r)
            f.blocks([(q, r, g - 1, 1.0), (q, r, 3.4, first), *[(q + w * k - (0.5 if k else 0), q + w * k + (0.5 if k < n else 0), 1.0, 3.4) for k in range(n + 1)]], 0.0, -0.3, faces="flrtb", **base)
            for k in range(n):
                f.pane(q + w * k + 0.5, q + w * (k + 1) - 0.5, 1.0, 3.4, -0.3, (3, 1), frame=(228, 226, 220), use=HOTEL, blinds=0.5)
            f.run([(0, 0), (0.12, 0), (0.12, 0.28), (0, 0.32)], first - 0.1, q, r, caps=False, **trim)
            f.wall(q, r, top - 0.9, top, **white)
            f.run([(0, 0), (0.1, 0.05), (0.35, 0.3), (0.35, 0.55), (-0.3, 0.6)], top - 0.1, q, r, caps=False, **trim)
    roof(b, rect(u0, v0, u1, v1), 21.05, top + 0.45, 0.3, (72, 74, 80), white)
    house(b, rect(-8.6, -21.9, -1.2, -16.2), 20.9, 24.2, white, (96, 98, 102))
    equipment(d, rect(u0, -16, u1, 20), 21.05, 3, 2.0, big=False)
    # Drive-up canopy at the corner of Court Avenue.
    for q in ((9.1, 12.5), (9.1, 21.5)):
        b.box(up((q[0] + 2.6, q[1]), 1.6), (0.6, 4.2, 0.6), **base)
    slab_ = rect(8.9, 11.6, 12.4, 22.4)
    b.prism(shapely.Polygon(slab_), 3.6, 4.35, bottom=True, **trim)
    p.place((-12.5, -22.5, 12, 22.5), 26)


def main10(p):
    """Number 10 Main: two equal halves of 1904 and 1914 under one cornice, with a bank's columns at the street."""
    b, d = p.b, p.d
    granite, buff, tc = stone(196, 190, 180), stone(192, 178, 155), stone(205, 193, 170)
    pale, dull = brick(184, 169, 144), brick(158, 134, 112)
    u, v = 23.1, 11.75
    ring = [(-u, -v), (u, -v), (u, v), (7, v), (7, 8), (-6, 8), (-6, v), (-u, v)]
    F = p.faces(ring)
    S, E, W = F[0], F[1], F[7]
    step, shaft = 3.66, 14.9
    fl = lambda k: shaft + (k - 4) * step  # foot of storey k, from the fourth up
    crown, eave = 48.6, 58.9
    dark = (58, 52, 47)
    m0, bay = (W.L - 6 * step) / 2, step
    line = [m0 + bay * k for k in range(7)]
    mid = [m0 + bay * (k + 0.5) for k in range(6)]
    # Street front: piers and fluted Ionic columns two storeys high.
    g = W.lowest(0, W.L)
    W.blocks([(0, m0 + 0.75, g - 1, 8.4), (line[3] - 0.85, line[3] + 0.85, g - 1, 8.4), (line[6] - 0.75, W.L, g - 1, 8.4)], 0.0, -1.0, faces="flr", **granite)
    W.blocks([(q - 0.1, r + 0.1, 7.6, 8.4) for q, r in ((0, m0 + 0.75), (line[3] - 0.85, line[3] + 0.85), (line[6] - 0.75, W.L))], 0.12, -0.2, **granite)
    IONIC.press(b, W, [line[k] for k in (1, 2, 4, 5)], 0.75, -0.62)
    W.blocks([(line[k] - 0.72, line[k] + 0.72, g - 1, 0.75) for k in (1, 2, 4, 5)], 0.12, -1.0, faces="flrt", **granite)
    W.blocks([(line[k] - 0.42, line[k] + 0.42, 0.7, 8.4) for k in (1, 2, 4, 5)], -1.0, faces="f", **granite)  # the wall behind them
    for k, c in enumerate(mid):
        q, r = line[k] + (0.75 if k == 0 else 0.85 if k == 3 else 0.42), line[k + 1] - (0.75 if k == 5 else 0.85 if k == 2 else 0.42)
        door = (c, 2.0) if k in (2, 3) else None
        W.sub(0, W.L, -1.0).shop(q, r, 4.3, 0.12, 0.5, 0.9, 2, door, (62, 56, 50), stone(70, 68, 66), granite, use=SHOP if k not in (2, 3) else FLATS + ONE_ROOM, level=0.018, number="12" if k == 2 else "10")
        W.blocks([(q, r, 4.3, 4.95)], -0.85, -1.0, faces="fbt", **tone(granite, 0.93))
        W.pane(q, r, 4.95, 8.4, -1.0, (2, 2), bar=0.07, frame=dark, use=FLATS, blinds=0.5)
    W.blocks([(0, W.L, 8.4, 8.4)], 0.0, -1.0, faces="b", **granite)
    side = [(-u, v), (-u, -v), (-u + 1.7, -v)]
    run(b, side, [(0, 0), (0.06, 0), (0.06, 0.45), (0.12, 0.5), (0.02, 0.55), (0.02, 1.1), (0.1, 1.15), (0.55, 1.35), (0.85, 1.42), (0.85, 1.7), (1.0, 1.9), (0, 2.0)], 8.4, **granite)
    W.text("BANK OF COMMERCE AND TRUST COMPANY", W.L / 2, 9.02, 0.36, 0.022, "cinzel", weight=700, spacing=0.12, depth=0.015, color=(120, 112, 100))
    # Third storey between panelled pilasters, then a cornice on heavy blocks.
    W.blocks([(line[k] - 0.62, line[k] + 0.62, 10.4, 13.7) for k in range(7)], 0.0, -0.4, faces="flr", **granite)
    W.blocks([(line[k] - 0.36, line[k] + 0.36, 10.9, 13.2) for k in range(7)], 0.06, 0.0, **tone(granite, 1.05))
    for k in range(6):
        W.blocks([(line[k] + 0.62, line[k + 1] - 0.62, 10.4, 11.0), (line[k] + 0.62, line[k + 1] - 0.62, 13.05, 13.7)], -0.06, -0.4, faces="ftb", **granite)
        W.pane(line[k] + 0.62, line[k + 1] - 0.62, 11.0, 13.05, -0.4, (1, 2), bar=0.08, frame=dark, use=FLATS, blinds=0.6)
    run(b, side, [(0, 0), (0.12, 0.05), (0.12, 0.3), (0.2, 0.34), (0.2, 0.62), (0.72, 0.66), (0.72, 0.9), (0.82, 1.05), (0, 1.2)], 13.7, **granite)
    W.studs(W.row(0.75), 0.36, 14.02, 14.34, 0.64, 0.18, fine=False, **granite)
    # Banded shaft: one broad double window to a bay, arched in the eleventh storey, paired in the twelfth.
    W.win(m0, W.L - m0, fl(4), fl(11), 7, 6, pair(2.13, 2.29, frame=dark, use=FLATS, lift=-0.1), **buff)
    for q, r in ((0, m0), (W.L - m0, W.L)):
        W.wall(q, r, fl(4), crown - 0.9, **buff)
    arches(W, mid, 2.13, fl(11) + 1.75, fl(11), fl(12), fl(11) + 0.55, 0.25, buff, dict(mull=(2, 3), bar=0.06, frame=dark, use=FLATS, color=buff["color"]), (0.42, 0.06, tone(buff, 1.05)), s0=m0, s1=W.L - m0, reveal=buff)
    W.win(m0, W.L - m0, fl(12), crown - 0.9, 1, 12, sash(0.94, 2.13, frame=dark, use=FLATS), **buff)
    run(b, [(-u, v), (-u, -v), (-u + 1.7, -v)], [(0, 0), (0.14, 0.03), (0.14, 0.16), (0, 0.22)], fl(12) - 0.1, **tc)
    run(b, [(-u, v), (-u, -v), (-u + 3.2, -v)], [(0, 0), (0.1, 0), (0.1, 0.3), (0.2, 0.34), (0.2, 0.55), (0.7, 0.62), (0.75, 0.85), (0, 0.98)], crown - 0.9, **tc)
    crest(W, crown - 0.6, "dentil", 0.205, 0.22, 0.27, 0.14, look=tc)
    # Sunk courses run round the piers, six to a storey, and a little way on along the south side.
    piers = [(0, m0 + bay / 2 - 1.07), *[(line[k] - bay / 2 + 1.07, line[k] + bay / 2 - 1.07) for k in range(1, 6)], (W.L - m0 - bay / 2 + 1.07, W.L)]
    levels = [y for y in np.arange(fl(4) + 0.3, crown - 1.0, 0.61) if not fl(12) - 0.14 < y < fl(12) + 0.16]
    W.blocks([(q, r, y, y + 0.035) for q, r in piers for y in levels], 0.004, faces="f", fine=True, **tone(buff, 0.45))
    S.blocks([(0, 1.2, y, y + 0.035) for y in levels], 0.004, faces="f", fine=True, **tone(pale, 0.45))
    W.blocks([(c - 1.15, c + 1.15, fl(k) + step / 2 - 1.36, fl(k) + step / 2 - 1.24) for c in mid for k in range(4, 11)], 0.05, 0.0, faces="ftb", fine=True, **tc)
    # The colonnade at the top: Corinthian columns between brick piers, windows of two storeys behind them.
    h0, h1 = crown + 0.08, 55.7
    posts = [(0, m0 + 0.55), (line[2] - 0.62, line[2] + 0.62), (line[4] - 0.62, line[4] + 0.62), (W.L - m0 - 0.55, W.L)]
    W.blocks([(q, r, h0, h1) for q, r in posts], 0.0, -0.9, faces="flr", **buff)
    W.blocks([(q - 0.06, r + 0.06, h1 - 0.85, h1) for q, r in posts], 0.1, -0.2, **tc)
    CORINTH.press(b, W, [line[1], line[3], line[5]], h0, -0.45)
    W.win(m0, W.L - m0, h0, h1, 2, 6, pair(2.2, 2.35, frame=dark, use=FLATS, lift=0.25), out=-0.9, **tone(buff, 0.95))
    W.blocks([(0, W.L, h1, h1)], 0.0, -0.9, faces="b", **tc)
    W.blocks([(0, W.L, h0, h0)], 0.0, -0.9, faces="t", **tc)
    run(b, side, [(0, 0), (0.1, 0), (0.1, 0.35), (0.22, 0.45), (0, 0.55)], h1, **tc)
    W.win(m0, W.L - m0, h1 + 0.55, eave - 1.0, 1, 12, dict(w=1.35, h=0.95, recess=0.2, mull=(0.67, 0), frame=dark, use=FLATS), **tc)
    for q, r in ((0, m0), (W.L - m0, W.L)):
        W.wall(q, r, h1 + 0.55, eave - 1.0, **tc)
    big = [(0, 0), (0.12, 0), (0.12, 0.25), (0.3, 0.42), (0.3, 0.7), (1.35, 0.78), (1.35, 1.05), (1.55, 1.3), (1.55, 1.45), (0, 1.5)]
    run(b, [(-u + 1.9, v), (-u, v), (-u, -v), (-u + 1.9, -v)], big, eave - 1.0, **tc)
    W.studs(W.row(0.92), 0.34, eave - 0.6, eave - 0.24, 1.25, 0.25, fine=False, **tc)
    CONSOLE.press(d, W, [line[k] for k in range(7)], eave - 1.75, 0.1)
    LEAF.press(d, W, W.row(0.98), eave + 0.45, 1.3)
    # South side, glazed brick: windows in six groups of three, measured in a street view of about 1910, and four stacks of bays.
    att, trio = 62.7, 7.035
    single = sash(1.45, 2.2, frame=dark, use=FLATS, lift=-0.05)
    G = 0.842 + 7.496 * np.arange(6)
    bands = ((4.0, 9.0, 1, dict(h=3.4)), (9.0, fl(4), 1, dict(lift=0.42)), (fl(4), fl(12), 8, {}), (fl(12), fl(13), 1, {}), (crown, h1, 2, {}), (h1, eave, 1, dict(h=1.3)))
    S.wall(0, S.L, S.lowest(0, S.L) - 1, 4.0, **tone(pale, 0.85))
    S.wall(0, S.L, fl(13), crown, **pale)
    for y0, y1, rows, own in bands:
        for k, q in enumerate(G):
            S.wall(0 if k == 0 else G[k - 1] + trio, q, y0, y1, **pale)
            if rows == 8 and 0 < k < 5:
                for a in (q, q + trio - 2.02):
                    S.win(a, a + 2.02, y0, y1, rows, 1, single | dict(w=1.1), **pale)
                bow = oriel(p, S, q + trio / 2, 3.1, 0.95, y0, y1, rows, sash(1.15, 2.2, frame=dark, use=FLATS), tone(pale, 1.03), 0.78, sash(0.66, 2.2, frame=dark, use=FLATS))
                run(b, bow, [(0, 0), (0.1, 0.04), (0.1, 0.24), (0, 0.3)], y1 - 0.26, caps=False, **tone(pale, 0.95))
            else:
                S.win(q, q + trio, y0, y1, rows, 3, single | own, **pale)
        S.wall(G[-1] + trio, S.L, y0, y1, **pale)
    a, c = G[0] + trio / 2 - 3.748, G[-1] + trio / 2 + 3.748
    S.win(a, c, eave, att, 1, 6, dict(w=0.8, h=0.8, arch=1.0, recess=0.2, bar=0.05, frame=dark, use=FLATS, lift=0.1), **pale)
    S.wall(0, a, eave, att, **pale).wall(c, S.L, eave, att, **pale)
    sills = [(q + (trio - 2.02 if j == 2 else 0) + 1.01 if 0 < k < 5 else q + trio / 3 * (j + 0.5), 0.65 if 0 < k < 5 else 0.82) for k, q in enumerate(G) for j in ((0, 2) if 0 < k < 5 else (0, 1, 2))]
    S.blocks([(c - w, c + w, fl(k) + step / 2 - 1.28, fl(k) + step / 2 - 1.15) for c, w in sills for k in range(4, 12)], 0.05, 0.0, faces="ftb", fine=True, **tc)
    for y in (crown - 0.1, h1 + 0.1, eave - 0.1):
        S.run([(0, 0), (0.1, 0.03), (0.1, 0.2), (0, 0.25)], y, 3.2, **tone(pale, 0.92))
    g = E.lowest(0, E.L)
    E.wall(0, E.L, g - 1, 4.0, **dull)
    E.win(0, E.L, 4.0, att, 16, 6, pair(1.9, 2.0, frame=dark, use=FLATS), **dull)
    for i, cols in ((2, 5), (3, 1), (4, 4), (5, 1), (6, 6)):
        f = F[i]
        f.wall(0, f.L, f.lowest(0, f.L) - 1, 12.0, **dull)
        f.win(0, f.L, 12.0, att, 14, cols, sash(1.2, 1.95, frame=dark, use=FLATS), **dull)
    W.wall(0, W.L, eave + 0.45, att, **pale)
    # Roof.
    roof(b, ring, 62.0, att, 0.35, (168, 166, 160), dull, tc)
    sheds = tone(pale, 0.95)
    for r, h, look in (((-6.9, -9.2, 9.4, -5), 65.8, sheds), ((-7, -5, 10.9, -0.9), 69.8, dull), ((-6.9, -0.9, 3.2, 1.1), 67.5, dull), ((3.2, -0.9, 11.8, 1.1), 65.6, sheds), ((-5, 1.1, 4.2, 3.0), 64.9, sheds),
                       ((-14.6, -3, -7, 0.8), 64.9, sheds), ((11.8, -3, 15.2, 0.8), 64.9, sheds), ((12.4, 2.4, 18.6, 8.4), 66.7, dull), ((9.4, -11.4, 16.6, -6.8), 64.4, paint(168, 170, 170))):
        house(b, rect(*r), 61.9, h, look, (190, 188, 182))
    house(b, rect(14.8, 4.0, 18.4, 7.4), 66.5, 68.5, dull)
    equipment(d, rect(-22, -11, -9, 11), 62.0, 11, 1.2, big=False)
    mast(b, (-20.5, 0), 62.0, 71.0, 0.09)
    p.place((-u, -v, u, v), 70)


def williamlen(p):
    """The William Len, a hotel of the late 1920s: golden brick, a white crown with pinnacles, a tall sign on the corner."""
    b, d = p.b, p.d
    gold, white = brick(184, 158, 130), stone(214, 206, 192)
    u, v = 22.9, 7.85
    ring = [(-u, -v), (u, -v), (u, v), (8.5, v), (8.5, 4), (4, 4), (4, 2), (-8, 2), (-8, 4), (-9.5, 4), (-9.5, v), (-u, v)]
    F = p.faces(ring)
    S, E, W = F[0], F[1], F[-1]
    base, step, top = 8.4, 3.36, 42.4
    win = sash(1.12, 1.95, frame=(206, 200, 188), use=HOTEL, blinds=0.6, recess=0.14)
    crown = base + 8 * step  # foot of the white storeys at the top
    for f, n in ((W, 4), (S, 14)):
        g = f.lowest(0, f.L)
        w = f.L / n
        # Two storeys of limestone with shops and fluted piers.
        f.blocks([(w * k - (0.42 if k else 0), w * k + (0.42 if k < n else 0), g - 1, base - 1.1) for k in range(n + 1)], 0.0, -0.45, faces="flr", **white)
        f.blocks([(w * k - (0.2 if k else 0), w * k + (0.2 if k < n else 0), 1.0, base - 1.4) for k in range(n + 1)], 0.09, 0.0, faces="flrtb", **tone(white, 0.94))
        for k in range(n):
            q, r = w * k + 0.42, w * (k + 1) - 0.42
            door = ((q + r) / 2, 1.9) if (f is S and k in (4, 10)) or (f is W and k == 1) else None
            f.shop(q, r, 3.9, 0.4, 0.45, 0.6, 2, door, (44, 44, 46), stone(66, 62, 60), white, use=HOTEL + ONE_ROOM if f is S else SHOP, number="110" if f is S and k == 4 else None)
            f.blocks([(q, r, 3.9, 4.75)], -0.12, -0.45, faces="ftb", **tone(white, 0.95)).blocks([(q, r, 3.9, 3.9)], 0.0, -0.12, faces="t", **white)
            f.pane(q, r, 4.75, base - 1.1, -0.45, (3, 1), bar=0.06, frame=(44, 44, 46), use=HOTEL, blinds=0.4)
        f.blocks([(0, f.L, base - 1.1, base)], 0.0, -0.45, faces="fb", **white)
        ZIG.press(d, f, f.row(0.82), base - 1.0, 0.0)
        f.run([(0, 0), (0.1, 0.02), (0.1, 0.14), (0.28, 0.24), (0.28, 0.36), (0, 0.42)], base - 0.2, caps=(f is W, f is S), **white)
        # Brick shaft of slim piers, one window to a bay, dark patterned spandrels.
        strips, piers = f.bays(base, crown, 8, [1] * n, 1.55, win, 0.28, None, gold, tone(gold, 0.7), sill=(0.12, 0.34, white))
        inner = piers[1:-1]
        f.blocks([((q + r) / 2 - 0.28, (q + r) / 2 + 0.28, base, crown) for q, r in inner], 0.14, 0.0, faces="flrt", **gold)
        # The white crown: two storeys of windows between shafts that end in pinnacles.
        f.bays(crown, crown + 2 * step, 2, [1] * n, 1.55, win | dict(h=2.1), 0.3, None, white, tone(white, 0.88))
        f.run([(0, 0), (0.12, 0.0), (0.2, 0.12), (0.2, 0.3), (0, 0.4)], crown - 0.2, caps=(f is W, f is S), **white)
        CROWN.press(d, f, [(q + r) / 2 for q, r in strips], crown + 2 * step - 0.75, -0.28)
        f.wall(0, f.L, crown + 2 * step, top - 0.7, **white)
        f.blocks([((q + r) / 2 - 0.3, (q + r) / 2 + 0.3, crown + 0.2, top + 0.45) for q, r in inner], 0.22, -0.3, faces="flrti", **white)
        f.blocks([((q + r) / 2 - 0.55, (q + r) / 2 + 0.55, top - 0.8, top) for q, r in strips], 0.0, -0.3, faces="flrti", **white)
        PINNACLE.press(d, f, [(q + r) / 2 for q, r in inner] + [0.35, f.L - 0.35], top + 0.45, -0.05)
        f.blocks([(0, 0.7, crown, top + 0.45), (f.L - 0.7, f.L, crown, top + 0.45)], 0.1, -0.6, faces="flrti", **white)
    # Back and party sides: plain brick, a few columns of sashes.
    E.wall(0, E.L, E.lowest(0, E.L) - 1, 9.0, **gold)
    E.win(0, E.L, 9.0, top - 0.7, 10, 3, win | dict(w=1.0, h=1.7), **gold)
    for f in F:
        f.wall(0, f.L, top - 0.7, top - 0.3, **(white if f in (S, W) else gold))
    for i, cols in ((2, 4), (3, 1), (4, 1), (5, 0), (6, 3), (7, 0), (8, 0), (9, 1), (10, 4)):
        f = F[i]
        f.wall(0, f.L, f.lowest(0, f.L) - 1, 9.0, **gold)
        if cols:
            f.win(0, f.L, 9.0, top - 0.7, 10, cols, win | dict(w=1.0, h=1.7), **gold)
        else:
            f.wall(0, f.L, 9.0, top - 0.7, **gold)
    roof(b, ring, 41.45, top - 0.3, 0.3, (150, 145, 136), gold, white)
    for r, h in (((14.6, -1.9, 22.6, 7.6), 49.9), ((14.6, -3.1, 22.6, -1.9), 47.3), ((11.4, -5.0, 22.6, -3.1), 44.9), ((-4.4, -1.2, 14.6, 1.9), 44.7), ((-4.4, -3.1, 14.6, -1.2), 43.4), ((8.6, 1.9, 14.6, 7.7), 44.7),
                 ((-10.9, -3.0, -7.2, 1.0), 46.1), ((-15.4, 4.4, -9.6, 7.7), 45.4), ((-20.8, 3.4, -15.6, 5.2), 44.5), ((-20.8, -5.0, -17.2, -3.2), 44.5)):
        house(b, rect(*r), 41.2, h, gold, (176, 172, 164), coping=white)
    equipment(d, rect(-17.5, -7, -5, 3.2), 41.4, 8, 1.6, keep=[rect(-10.9, -3.0, -7.2, 1.0)], big=False)
    # Hotel canopy on Monroe and the blade sign on the corner.
    c = S.L / 14 * 4.5
    g = S.low(c)
    S.blocks([(c - 2.6, c + 2.6, g + 3.15, g + 3.75)], 2.3, 0.0, **paint(38, 38, 42))
    S.sub(c - 2.6, c + 2.6, 2.3).text("RESIDENCE INN", 2.6, g + 3.32, 0.28, 0.02, "montserrat", weight=600, depth=0.02, color=from_photo(240, 238, 230), mat=PAINT, light=0.12, prog=WITH_POWER)
    blade(p, S, 0.9, 16.5, 31.5, 1.5, 0.35, paint(44, 40, 52), "RESIDENCE INN", dict(color=from_photo(238, 236, 232), mat=PAINT), 0.78, "montserrat", 0.16, weight=600)
    p.place((-u, -v, u, v), 50)


def cbank(p):
    """Bank of Commerce and Trust, 1929: a limestone hall with fluted Doric columns and two stepped attics edged in copper."""
    b, d = p.b, p.d
    lime, base = stone(198, 191, 178), stone(158, 154, 148)
    bronze = (78, 62, 50)
    u0, v0, u1, v1 = -20.0, -23.0, 26.0, 24.0
    S, E, N, W = p.faces((u0, v0, u1, v1))
    pod, order, frieze, ledge = 1.75, 12.0, 14.0, 15.3
    for f in (E, N):
        L = f.L
        k = (L - 47.0) / 7  # the two fronts are drawn alike, their bays a little narrower on Monroe
        corner, bay, post, broad = 1.8, 4.9 + k, 1.5, 2.0
        g = f.lowest(0, L)
        a = [corner, corner + bay, corner + bay + post, corner + 2 * bay + post]  # left pavilion
        c0, c1 = a[3] + broad, L - a[3] - broad
        spans = [(a[0], a[1]), (a[2], a[3]), (L - a[3], L - a[2]), (L - a[1], L - a[0])]
        posts = [(0, corner), (a[1], a[2]), (a[3], c0), (c1, L - a[3]), (L - a[2], L - a[1]), (L - corner, L)]
        deep = -1.35
        f.blocks([(0, c0, g - 1, pod), (c1, L, g - 1, pod)], 0.16, -0.4, faces="flrt", **base)
        f.blocks([(q, r, pod, order) for q, r in posts], 0.0, deep, faces="flr", **lime)
        f.blocks([(q - 0.12, r + 0.12, pod, pod + 0.4) for q, r in posts] + [(q - 0.1, r + 0.1, order - 0.45, order) for q, r in posts], 0.13, -0.1, **lime)
        for q, r in spans:
            m = (q + r) / 2
            f.blocks([(q, r, 1.75, 2.15), (q, r, 3.95, 5.1), (q, r, 11.0, order), (q, q + 0.45, 5.1, 11.0), (r - 0.45, r, 5.1, 11.0), (q, m - 1.55, 2.15, 3.95), (m - 0.4, m + 0.4, 2.15, 3.95), (m + 1.55, r, 2.15, 3.95)], -0.25, -0.75, faces="flrtb", **lime)
            f.blocks([(q, r, 4.55, 4.8)], -0.12, -0.25, faces="ftb", **lime)
            f.pane(q + 0.45, r - 0.45, 5.1, 11.0, -0.75, (3, 1), bar=0.14, frame=bronze, use=CIVIC, level=0.006, blinds=0.0, glass=(34, 32, 30))
            LIGHTS.press(d, f, [m], 5.1, -0.74, 1.0)
            for x in (m - 0.975, m + 0.975):
                f.pane(x - 0.575, x + 0.575, 2.15, 3.95, -0.6, (1, 1), bar=0.08, frame=bronze, use=CIVIC, level=0.004, blinds=0.0)
        # The recessed middle: four columns, narrow windows, the bronze door under its own window.
        col = 0.78
        S_ = [c0 + col, c0 + col * 3 + 2.1, c1 - col * 3 - 2.1, c1 - col]
        f.blocks([(s - 1.05, s + 1.05, g - 1, g + 0.5) for s in S_], 0.25, -1.3, faces="flrt", **base)
        DORIC.press(b, f, S_, g + 0.5, -0.55, (order - g - 0.5) / 11.0)
        m = (c0 + c1) / 2
        f.blocks([(c0, m - 1.35, g - 1, 5.1), (m + 1.35, c1, g - 1, 5.1), (c0, c0 + 1.9, 5.1, 11.0), (S_[1] - 0.7, S_[1] + 0.9, 5.1, 11.0), (S_[2] - 0.9, S_[2] + 0.7, 5.1, 11.0), (c1 - 1.9, c1, 5.1, 11.0), (c0, c1, 11.0, order), (S_[1] + 0.9, S_[2] - 0.9, 5.1, 6.0)], deep, -1.8, faces="flrtb", **lime)
        for q, r in ((c0 + 1.9, S_[1] - 0.7), (S_[2] + 0.7, c1 - 1.9), (S_[1] + 0.9, S_[2] - 0.9)):
            f.pane(q, r, 6.0 if r - q > 3 else 5.1, 11.0, -1.7, (4 if r - q > 3 else 2, 5), bar=0.07, frame=bronze, use=CIVIC, level=0.006, blinds=0.0)
        dg = f.low(m)
        f.pane(m - 1.35, m + 1.35, dg, 5.1, -1.75, (2, 4), bar=0.12, frame=(96, 74, 48), glass=(52, 42, 32), use=CIVIC, level=0.01, blinds=0.0)
        f.blocks([(m - 1.95, m - 1.35, dg, 5.4), (m + 1.35, m + 1.95, dg, 5.4), (m - 2.15, m + 2.15, 5.4, 5.95), (m - 2.35, m + 2.35, 5.95, 6.15)], [-1.1, -1.1, -1.05, -0.85], deep, **lime)
        LAMPS.press(d, f, [m - 2.6, m + 2.6], 3.4, deep, 1.3)
        f.blocks([(c0, c1, order, order)], 0.0, deep, faces="b", **lime).blocks([(q, r, order, order) for q, r in spans], 0.0, -0.3, faces="b", **lime)
        # Entablature: triglyphs over plain wall, a dark strip where the bank's name was.
        f.wall(0, L, order, frieze + 0.6, **lime)
        TRIGLYPH.press(d, f, [s for s in f.row(1.6) if s < c0 - 0.3 or s > c1 + 0.3], order + 1.05, 0.0)
        f.blocks([(c0, c1, order + 1.05, order + 1.95)], 0.05, 0.0, faces="flrtb", **paint(72, 70, 70))
    front = [(u1, v0), (u1, v1), (u0, v1)]
    run(b, front, [(0, 0), (0.1, 0.0), (0.1, 0.14), (0, 0.18)], order + 0.8, **lime)
    run(b, front, [(0, 0), (0.12, 0.05), (0.12, 0.25), (0.85, 0.36), (0.9, 0.62), (1.05, 0.8), (1.05, 0.92), (0, 1.0)], frieze + 0.45, **lime)
    # Party sides: plain stone and brick.
    for f in (S, W):
        g = f.lowest(0, f.L)
        f.wall(0, f.L, g - 1, ledge + 0.1, **tone(lime, 0.93)).wall(0, f.L - (2.0 if f is S else 0), 21.0, 21.06, **tone(lime, 0.93))
    # Two attics, each set back from the one below, with small windows in twos and threes and a green copper crest.
    a1, a2 = rect(u0, v0, u1 - 0.55, v1 - 0.55), rect(u0, v0, u1 - 2.0, v1 - 2.0)
    lid(b, rect(u0, v0, u1, v1), ledge + 0.1, **tone(lime, 0.9))
    lid(b, a1, 19.0, **tone(lime, 0.9))
    for ring, y0, y1, h, w in ((a1, ledge + 0.1, 19.0, 1.65, 0.95), (a2, 19.0, 21.0, 0.95, 0.95)):
        for f in p.faces(ring):
            street = f.o @ E.o > 0.9 or f.o @ N.o > 0.9
            if not street:
                f.wall(0, f.L, y0, y1, **tone(lime, 0.93))
                continue
            f.bays(y0, y1, 1, [3, 2, 2, 3, 2, 2, 3] if y1 < 20 else [2, 1, 2, 2, 2, 1, 2], 1.5, dict(w=w, h=h, recess=0.22, bar=0.06, frame=bronze, use=CIVIC, level=0.008, lift=0.05), 0.12, 2.0, lime, lime)
        front = [(ring[1][0], ring[1][1]), (ring[2][0], ring[2][1]), (ring[3][0], ring[3][1])]
        run(b, front, [(0, 0), (0.1, 0.02), (0.1, 0.16), (0.32, 0.26), (0.32, 0.4), (0, 0.45)], y1 - 0.4, **lime)
    copper = paint(112, 170, 146)
    front = [(u1 - 2.0, v0), (u1 - 2.0, v1 - 2.0), (u0, v1 - 2.0)]
    run(b, front, [(0.0, 0), (0.12, 0.06), (0.12, 0.4), (-0.25, 0.42), (-0.25, 0.0)], 21.03, **copper)
    for q, r in ((front[0], front[1]), (front[1], front[2])):
        f = p.face(q, r)
        PALM.press(d, f, f.row(1.15), 21.4, -0.05)
    roof(b, a2, 20.6, 21.05, 0.3, (188, 184, 174), lime)
    # Skylight over the hall, copper-edged, and the flagpole.
    b.prism(shapely.Polygon(rect(-5.5, -9.5, 5.5, 11.5)), 20.55, 21.0, **copper)
    k = p.face((-5, 0), (5, 0))
    part = b.glazing(bay=1.0, storey=1.0, w=0.94, h=0.94, recess=0.0, bar=0.04, frame=(70, 90, 84), glass=(30, 36, 38), use=CIVIC, level=0.004, blinds=0)
    b.add([up(q, 21.25) for q in rect(-5, -9, 5, 11)], np.tile([0, 1.0, 0], (4, 1)), [(0, 1, 2), (0, 2, 3)], uv=[(0, 0), (10, 0), (10, 20), (0, 20)], part=part, **copper)
    walls(b, rect(-5, -9, 5, 11), 21.0, 21.25, **copper)
    house(b, rect(-19, -20, -11, -13), 20.5, 24, tone(lime, 0.9))
    mast(b, (u1 - 3.2, 0.6), 20.6, 33.5, 0.09, (150, 148, 142))
    p.place((u0, v0, u1, v1), 24)


def comm_gar(p):
    """Garage of One Commerce Square: ten decks of heavy precast between blank stair towers."""
    b = p.b
    pre, dark = concrete(190, 184, 174), concrete(170, 165, 156)
    u, v = 21.6, 23.6
    step, first = 3.33, 2.2
    S, E, N, W = p.faces((-u, -v, u, v))
    n = 10
    for f in (S, E, N, W):
        g = f.lowest(0, f.L)
        f.wall(0, f.L, g - 1, first - 0.35, **dark)
        decks(f, first, n, step, pre, rail=1.25, s0=0.4, s1=f.L - 0.4, out=0.35, bay=9.0, slab=0.45)
        ends = first - 0.35, first + n * step + 1.25
        f.blocks([(0, 0.4, *ends)], 0.0, -0.4, faces="fr", **pre).blocks([(f.L - 0.4, f.L, *ends)], 0.0, -0.4, faces="fl", **pre)
    top = first + n * step + 1.25
    lid(b, rect(-u, -v, u, v), top - 1.25, **concrete(176, 172, 164))
    for f in (S, E, N, W):  # inside of the topmost parapet
        a = p.face(f.plan(f.L, -0.25), f.plan(0, -0.25))
        a.wall(0, a.L, top - 1.25, top, ao=0.8, **pre)
        f.blocks([(0, f.L, top, top)], 0.1, -0.25, faces="t", **pre)
    for ring, h in ((rect(-22, 17, -12, 24), 39.0), (rect(12, 17, 24, 24), 39.2), (rect(-21, -27, -14, -20), 38.6), (rect(15, -28, 24, -19), 38.8)):
        house(b, ring, -3.0, h, pre, (170, 166, 158), 0.5)
        for f in p.faces(ring):  # tall panels parted by dark joints
            k = f.row(3.2)
            f.studs((k[:-1] + k[1:]) / 2 if len(k) > 1 else [f.L / 2], 0.09, 0.5, h - 0.4, 0.012, 0.0, "f", True, **concrete(96, 92, 86))
    for k in (0.3, 0.7):  # lamps on the open top deck
        for v_ in (-9, 9):
            c = (-u + 2 * u * k, v_)
            b.tube([up(c, top - 1.2), up(c, top + 4.2)], [0.08, 0.06], sides=6, color=(70, 72, 74), mat=PAINT)
            b.box(up(c, top + 4.3), (1.5, 0.12, 0.4), color=(236, 240, 246), mat=LAMP, light=1.6, prog=WITH_LAMPS)
            p.lamp(*c, top + 4.2)
    for f, c, w in ((S, 30, 7.0), (E, 12, 7.0)):  # drive-in openings
        g = f.low(c)
        f.pane(c - w / 2, c + w / 2, g, g + 2.7, 0.36, (1, 1), bar=0.2, frame=(196, 160, 60), deck=True, use=PARKING, color=pre["color"])
    p.place((-22, -28, 24, 24), 39)


def _shield(b):
    """Shield with garlands, about 1.5 m wide and 1 m high, in the four glazes of the front."""
    s = np.array([(-0.24, 0.92), (0.0, 1.0), (0.24, 0.92), (0.27, 0.5), (0.0, 0.1), (-0.27, 0.5)])
    b.flat([(x, y, 0.1) for x, y in s[::-1]], [(0, 1, 2, 3, 4, 5)], color=from_photo(206, 146, 62), mat=PAINT)
    b.flat([(x * 0.7, 0.55 + (y - 0.55) * 0.72, 0.12) for x, y in s[::-1]], [(0, 1, 2, 3, 4, 5)], color=from_photo(150, 58, 44), mat=PAINT)
    for sign in (-1, 1):
        x = np.linspace(0.3, 0.95, 5)
        y = 0.72 - 0.34 * np.sin(np.linspace(0, np.pi, 5))
        for i in range(4):
            v = [(sign * x[i], y[i] - 0.11, 0.05), (sign * x[i + 1], y[i + 1] - 0.11, 0.05), (sign * x[i + 1], y[i + 1] + 0.11, 0.07), (sign * x[i], y[i] + 0.11, 0.07)]
            b.flat(v[:: sign], [(0, 1, 2, 3)], color=((212, 196, 150), (188, 120, 60))[i % 2], mat=PAINT)


def _panel(b):
    """Terracotta spandrel of the Porter Building: a row of dentils over a strip of arabesque."""
    for x in np.linspace(-1.2, 1.2, 9):
        b.box((x, 0.3, 0.05), (0.13, 0.14, 0.1), skip=("-z", "-y"), color=from_photo(214, 172, 132), mat=STONE)
    for x in (-0.86, -0.29, 0.29, 0.86):
        b.flat([(x - 0.24, 0.12, 0.04), (x, 0.02, 0.04), (x + 0.24, 0.12, 0.04), (x, 0.22, 0.04)], [(0, 1, 2, 3)], color=from_photo(220, 180, 140), mat=STONE)


def _capital(b):
    """Leafy capital of a pilaster, 0.55 m wide."""
    lookc = stone(204, 162, 122)
    b.box((0, 0.68, 0.14), (0.86, 0.12, 0.28), skip=("-z",), **lookc)
    for x, y, w in ((-0.24, 0.02, 0.24), (0, 0.02, 0.24), (0.24, 0.02, 0.24), (-0.3, 0.3, 0.26), (0.3, 0.3, 0.26), (0, 0.3, 0.22)):
        b.flat([(x - w / 2, y, 0.03), (x + w / 2, y, 0.03), (x + w / 2, y + 0.24, 0.1), (x - w / 2, y + 0.24, 0.1)], [(0, 1, 2, 3)], **lookc)
        b.flat([(x - w / 2, y + 0.24, 0.1), (x + w / 2, y + 0.24, 0.1), (x + w * 0.3, y + 0.32, 0.2), (x - w * 0.3, y + 0.32, 0.2)], [(0, 1, 2, 3)], **tone(lookc, 1.08))


def _console(b):
    """Scrolled bracket under a cornice, 0.4 m wide and 1.6 m high."""
    console(b, [(0.0, 0.0), (0.16, 0.05), (0.2, 0.55), (0.34, 0.95), (0.8, 1.2), (0.85, 1.6), (0.0, 1.6)], 0.2, **stone(214, 206, 188))


def _zig(b):
    """Chevron relief of the Art Deco base, 0.8 m wide."""
    for y, k in ((0.0, 0.9), (0.28, 1.06)):
        b.flat([(-0.36, y + 0.05, 0.04), (0, y + 0.33, 0.07), (0, y + 0.52, 0.07), (-0.36, y + 0.24, 0.04)], [(0, 1, 2, 3)], **tone(stone(206, 196, 178), k))
        b.flat([(0, y + 0.33, 0.07), (0.36, y + 0.05, 0.04), (0.36, y + 0.24, 0.04), (0, y + 0.52, 0.07)], [(0, 1, 2, 3)], **tone(stone(206, 196, 178), k * 0.92))


def _crown(b):
    """Fan over a window of the white crown."""
    a = np.linspace(0.15, np.pi - 0.15, 6)
    for k in range(5):
        b.flat([(0.1 * np.cos(a[k]), 0.1 * np.sin(a[k]), 0.1), (0.62 * np.cos(a[k]), 0.62 * np.sin(a[k]), 0.05), (0.62 * np.cos(a[k + 1]), 0.62 * np.sin(a[k + 1]), 0.05), (0.1 * np.cos(a[k + 1]), 0.1 * np.sin(a[k + 1]), 0.1)], [(0, 1, 2, 3)], **tone(stone(218, 211, 198), 1.05 if k % 2 else 0.86))


def _pinnacle(b):
    b.box((0, 0.25, 0), (0.42, 0.5, 0.42), skip=("-y",), **stone(218, 211, 198))
    for i, (x0, z0, x1, z1) in enumerate(((-1, 1, 1, 1), (1, 1, 1, -1), (1, -1, -1, -1), (-1, -1, -1, 1))):
        b.flat([(x0 * 0.21, 0.5, z0 * 0.21), (x1 * 0.21, 0.5, z1 * 0.21), (0, 1.25, 0)], [(0, 1, 2)], **stone(218, 211, 198))


def _triglyph(b):
    for x in (-0.24, 0.0, 0.24):
        b.box((x, 0.42, 0.04), (0.15, 0.84, 0.08), skip=("-z", "-y", "+y"), **stone(192, 185, 172))
    b.box((0, 0.88, 0.05), (0.74, 0.1, 0.12), skip=("-z",), **stone(198, 191, 178))


def _lights(b):
    """Thin bars of a great bronze window: three parts of four by six lights."""
    k = paint(78, 62, 50)
    for x in np.linspace(-1.9, 1.9, 13):
        b.flat([(x - 0.025, 0, 0.02), (x + 0.025, 0, 0.02), (x + 0.025, 5.9, 0.02), (x - 0.025, 5.9, 0.02)], [(0, 1, 2, 3)], **k)
    for y in np.linspace(0, 5.9, 8)[1:-1]:
        w = 0.09 if abs(y - 0.84) < 0.02 else 0.025
        b.flat([(-2, y - w, 0.03), (2, y - w, 0.03), (2, y + w, 0.03), (-2, y + w, 0.03)], [(0, 1, 2, 3)], **k)


IONIC = Stamp(column, 7.65, 0.52, "ionic", 0.24, 20, True, True, stone(200, 194, 184))
CORINTH = Stamp(column, 7.0, 0.42, "corinthian", 0.24, 16, True, True, stone(212, 203, 184))
DORIC = Stamp(column, 11.0, 0.78, "doric", 0.2, 24, True, False, stone(198, 191, 178))
CONSOLE, ZIG, CROWN, PINNACLE, TRIGLYPH, LIGHTS = (Stamp(f) for f in (_console, _zig, _crown, _pinnacle, _triglyph, _lights))
LEAF = Stamp(antefix, 0.42, 0.5, (212, 203, 184))
PALM = Stamp(antefix, 0.8, 0.42, (120, 178, 154), PAINT)
LAMPS = Stamp(lantern, 0.75)
PANEL, CAPITAL = Stamp(_panel), Stamp(_capital)
BALL = Stamp(lambda b: b.lathe([(0.14, 0), (0.1, 0.12), (0.22, 0.24), (0.27, 0.42), (0.2, 0.62), (0.0, 0.7)], sides=8, color=from_photo(196, 152, 112), mat=STONE))
COLUMN_RED = Stamp(column, 3.8, 0.26, "corinthian", 0.0, 12, True, True, stone(128, 74, 66), stone(206, 200, 188))
SHIELD = Stamp(_shield)
ROSE = Stamp(rosette, 1.0, 6, 0.18, (204, 142, 60), (150, 58, 44), PAINT)
BULB = Stamp(lambda b: b.lathe([(0.0, -0.09), (0.09, -0.02), (0.07, 0.07), (0.0, 0.1)], sides=6, color=(255, 236, 200), mat=LAMP, light=1.4, prog=WITH_LAMPS))
ANTEFIX = Stamp(antefix, 0.9, 1.0, (212, 196, 164))
