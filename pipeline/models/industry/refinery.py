"""Valero's Memphis refinery on McKellar Lake, built from refinery_plan.py.

What the plan names stands where it was measured. Between the named things a refinery is full of drums, exchangers, pumps
and pipework; `refinery_fill.json` holds what the laser saw there, as boxes, and `fill` turns every box into the kind of
machine that has its size. So the mass and the outline are right everywhere, the single machine in the thick of it is not.
"""
import json

import numpy as np
import shapely

import refinery_plan as plan
from kit import ALU, CONC, CONCRETE, DARK, GALV, GRATE, HERE, MATTE, OLD_ALU, PAINT, RUST, SILVER, STEEL, WHITE, Works, bars, boxes, capsules, level, pipe, quads, shell, tubes


def works():
    return Works("industry.refinery", -2170, -6560, 1900, 420), Works("industry.refinery.west", -2490, -6600, 1700, 380), Works("industry.refinery.east", -1700, -6640, 1700, 380)


def build():
    mid, west, east = all_ = works()
    side = lambda e: west if e < -2363 else mid if e < -1945 else east
    for w, s, e, n in plan.PLOTS:
        mid.slab([(w, s), (e, s), (e, n), (w, n)], top=0.1, color=(150, 147, 139))
    for e, n, r, top in plan.COLUMNS:
        g = mid.rng
        mid.column(e, n, r, top, color=[ALU, OLD_ALU, SILVER, (170, 172, 168)][int(g.integers(4))])
    for e, n, r, r1, top, foot in plan.STACKS:
        mid.stack(e, n, r, top, r1=r1, foot=foot, color=(158, 158, 152))
    for w, s, e, n, h, tops in plan.HEATERS:
        mid.heater(w, s, e, n, h, color=[(142, 138, 130), (128, 126, 120), (150, 144, 132)][int(mid.rng.integers(3))])
        for a, c, r, top in tops:
            mid.stack(a, c, r, top, foot=h * 0.62, color=(150, 150, 144))
    for w, s, e, n, deck, across, forced in plan.COOLERS:
        mid.coolers(w, s, e, n, deck, across, forced=forced)
    for w, s, e, n, floors in plan.FRAMES:
        mid.frame(w, s, e, n, floors)
    for line, width, floors in plan.RACKS:
        side(np.mean([q[0] for q in line])).rack(line, width, floors, step=6.5, drops=0.35 if width > 5.5 else 0.1)
    for e, n, L, W, deck, cells, fan, rim, gap, heading in plan.TOWERS:
        mid.cooling(e, n, L, W, deck, cells, fan, rim, gap, heading)
    for e, n, r, wall, roof, k, top in plan.TANKS:
        side(e).tank(e, n, r, wall, roof, rise=k if roof != "open" else None, float_=k if roof == "open" else None, top_color=top)
    for e, n, r, top in plan.SPHERES:
        east.sphere(e, n, r, top)
    for (e0, n0), (e1, n1), k, L, r, heading, up_ in plan.BULLETS:
        w = side(e0)
        w.drums(np.linspace(e0, e1, k), np.linspace(n0, n1, k), L, r, heading, up_, color=WHITE if r > 1.6 else SILVER)
        w.lamp((e0 + e1) / 2, n0 + L / 2 + 2, float(level(e0, n0)) + 7, "led", 420)
    east.frame(-1817, -6702, -1810.5, -6683, (7, 14, 21, 27))
    west.frame(-2545.5, -6568.5, -2486, -6556, (9.6,), fill=0.15, bay=6.0)
    for w, s, e, n, h, wall, roof, kind in plan.BUILDINGS:
        t = side((w + e) / 2)
        t.hall([(w, s), (e, s), (e, n), (w, n)], h, wall=wall, roof=roof, doors=2 if kind == "s" else 0, windows=(3.0, h / max(1, round(h / 3.4)), 1.5, 1.3) if kind == "o" else None,
               pitch=1.0 if kind == "s" and h > 7 else 0.0, mat=PAINT if kind != "s" else 12, vents=2 if kind == "s" else 0)
        t.plans.append([(w, s), (e, s), (e, n), (w, n)])
    cracker(mid)
    fill(mid)
    for f in plan.FLARES:
        flare(west, *f)
    seal_drums(west)
    trains(east)
    docks(west)
    lagoon(east)
    places(mid, west, east)
    return all_


def cracker(w):
    """The catalytic cracker in the north: regenerator, reactor and fractionator in one tall frame, and the scrubber with the
    plume. Heights by laser; how the vessels are joined is the usual arrangement, not surveyed."""
    y0 = float(level(-2185, -6420))
    grey = (166, 166, 160)
    shell(w.b, w.p(-2194.6, -6407, 0), [(1.6, y0 + 7), (4.9, y0 + 13), (4.9, y0 + 20), (4.9, y0 + 28), (4.9, y0 + 36), (4.4, y0 + 39.4), (3.0, y0 + 41.4), (0.02, y0 + 42.3)], 26, color=grey, stain=0.07, mat=PAINT)
    a = np.linspace(0, 2 * np.pi, 9)[:-1]
    x, z = -2194.6 + 4.6 * np.cos(a), -6407 + 4.6 * np.sin(a)
    tubes(w.b, w.p(x, z, y0), w.p(x, z, y0 + 14), 0.45, sides=6, color=CONC, mat=CONCRETE)
    w.block(shapely.Point(-2194.6, -6407).buffer(4.9), y0 + 42)
    for h, t in ((13.5, 4), (23, 3), (33, 3), (40, 3)):
        w.deck(-2194.6, -6407, y0 + h, 4.95 if h < 36 else 4.1, 6.4, lamps=t, tint="sodium" if h > 30 else "led", cd=420)
    # Reactor with its stripper below, and the two inclined pipes the catalyst runs through.
    shell(w.b, w.p(-2181.5, -6416.5, 0), [(1.5, y0 + 11), (1.5, y0 + 17), (1.5, y0 + 23), (3.1, y0 + 26.5), (3.1, y0 + 33), (3.1, y0 + 40), (3.1, y0 + 46), (2.4, y0 + 48.4), (0.02, y0 + 50)], 22, color=ALU, stain=0.05)
    w.block(shapely.Point(-2181.5, -6416.5).buffer(3), y0 + 50)
    pipe(w.b, [w.p(-2181.5, -6416.5, y0 + 12), w.p(-2184, -6414.5, y0 + 8.5), w.p(-2191.5, -6409.5, y0 + 15)], 0.75, color=grey, mat=PAINT, sides=10)
    pipe(w.b, [w.p(-2194.6, -6407, y0 + 8.5), w.p(-2192, -6413, y0 + 5), w.p(-2184.6, -6418.5, y0 + 9), w.p(-2184.6, -6418.5, y0 + 30), w.p(-2182.5, -6417.2, y0 + 31)], 0.7, color=grey, mat=PAINT, sides=10)
    pipe(w.b, [w.p(-2181.5, -6416.5, y0 + 49.6), w.p(-2181.5, -6416.5, y0 + 53), w.p(-2179.6, -6424, y0 + 53), w.p(-2179.6, -6436, y0 + 47), w.p(-2179.6, -6436, y0 + 20)], 0.6, color=SILVER, sides=10)
    w.frame(-2191, -6426.5, -2174.5, -6411, (6, 12, 18, 24, 30, 36, 42.5), bay=5.5, fill=0.25)
    w.frame(-2174, -6427, -2169, -6413.5, (6, 12, 18, 24, 30, 35.5), bay=5.0, fill=0.3)
    w.column(-2179.6, -6438.8, 2.1, 50.4, to=(-2179.6, -6428))
    w.column(-2182.4, -6431.6, 1.4, 45.1, to=(-2190, -6431))
    w.frame(-2205, -6400.5, -2170.5, -6393.2, (6.5, 13, 19.5), fill=0.45)
    w.stairs(-2198.5, -6416.5, (0, 1), y0, y0 + 41)
    # Flue gas: a wide line from the top of the regenerator down to the scrubber, whose stack carries one platform.
    pipe(w.b, [w.p(-2194.6, -6407, y0 + 42), w.p(-2194.6, -6407, y0 + 45), w.p(-2190.4, -6401.4, y0 + 45), w.p(-2187, -6401.4, y0 + 22), w.p(-2184.4, -6404, y0 + 16)], 0.95, color=(172, 172, 166), mat=PAINT, sides=12)
    shell(w.b, w.p(-2184.2, -6406, 0), [(3.4, y0 - 0.4), (3.4, y0 + 7), (3.4, y0 + 14), (3.4, y0 + 21), (1.9, y0 + 26), (1.9, y0 + 34), (1.9, y0 + 44), (1.9, y0 + 48), (1.5, y0 + 49.6), (1.5, y0 + 52)], 24, color=(150, 154, 154), mat=PAINT, stain=0.05)
    shell(w.b, w.p(-2184.2, -6406, 0), [(1.5, y0 + 52), (1.35, y0 + 52), (1.35, y0 + 49.5), (0.02, y0 + 49.5)], 24, color=DARK, mat=PAINT)
    for h in np.arange(27.5, 48, 2.2):
        shell(w.m, w.p(-2184.2, -6406, 0), [(1.9, y0 + h - 0.08), (2.06, y0 + h - 0.08), (2.06, y0 + h + 0.08), (1.9, y0 + h + 0.08)], 20, color=(150, 154, 154), mat=PAINT, smooth=False)
    w.deck(-2184.2, -6406, y0 + 43, 1.95, 3.6, lamps=5, tint="sodium", cd=520)
    w.block(shapely.Point(-2184.2, -6406).buffer(3.4), y0 + 21)
    for e, n, r, lo, hi in ((-2194.6, -6407, 4.5, 10, 41), (-2181.5, -6416.5, 2.8, 24, 49), (-2184.2, -6406, 3.1, 0, 22), (-2184.2, -6406, 1.6, 22, 51)):
        shell(w.f, w.p(e, n, 0), [(r, y0 + lo), (r, y0 + hi)], 8, color=grey, mat=PAINT)
    w.ladder(-2182.2, -6406.8, (0.9, -0.3), y0 + 22, y0 + 43)


def fill(w):
    """The thick of the process units, from boxes the laser saw: east, north, length east, length north, height."""
    path = HERE / "refinery_fill.json"
    if not path.exists():
        return
    g = np.random.default_rng(1941)
    shades = np.array([SILVER, OLD_ALU, ALU, WHITE, (168, 158, 138), (140, 142, 140), (128, 96, 76)], float)
    odds = [0.26, 0.2, 0.18, 0.1, 0.1, 0.1, 0.06]
    caps, legs, beams, floors, plinths, pipes = [], [], [], [], [], []
    rows = np.array(json.loads(path.read_text()))
    ground = level(rows[:, 0], rows[:, 1])
    for (e, n, a, c, h), y in zip(rows, ground):
        col = shades[g.choice(7, p=odds)]
        east, L, W = a >= c, max(a, c), min(a, c)
        u, v = (np.array([1.0, 0, 0]), np.array([0, 1.0, 0])) if east else (np.array([0, 1.0, 0]), np.array([1.0, 0, 0]))
        m, z = np.array([e, n, y]), np.array([0, 0, 1.0])
        lie = lambda q, r, length: caps.append((q - u * (length / 2 - r * 0.36), q + u * (length / 2 - r * 0.36), r, col))
        w.block(shapely.box(e - a / 2, n - c / 2, e + a / 2, n + c / 2), y + h, 0.6)
        if h < 2.2:  # pumps on their plinths, valve stations
            k = min(3, max(1, int(L / 2.6)))
            for i in range(k):
                q = m + u * ((i - (k - 1) / 2) * L / k)
                caps.append((q - v * 0.6 + z * 0.95, q + v * 0.6 + z * 0.95, 0.33, col))
                plinths.append((q + z * 0.3, (1.0, 0.6, 1.8) if east else (1.8, 0.6, 1.0)))
        elif h < 6.2:  # exchangers, one above the other, or a drum
            r = float(np.clip(min(W * 0.3, h * 0.24), 0.35, 1.3))
            k = min(3, max(1, int(W / (2.8 * r))))
            for i in range(k):
                q = m + v * ((i - (k - 1) / 2) * W / k)
                lie(q + z * (h - r), r, L * 0.9)
                if h > 3.6 * r + 0.8:
                    lie(q + z * (h - 3.2 * r), r, L * 0.9)
                plinths.append((q + z * (h - 2 * r) / 2, (L * 0.5, h - 2 * r, r) if east else (r, h - 2 * r, L * 0.5)))
            if g.random() < 0.4:
                pipes.append(([m + v * W * 0.6 - u * L * 0.4 + z * 0.6, m + v * W * 0.6 - u * L * 0.4 + z * h, m + v * W * 0.6 + u * L * 0.6 + z * h, m + v * W * 0.6 + u * L * 0.6 + z * 0.6], 0.14))
        elif L < 3.4 or (h > 14 and L < 5):  # upright drums with a gangway round the head
            r = float(np.clip(W * 0.34, 0.4, 1.3))
            caps.append((m + z * 0.4, m + z * (h - r * 0.36), r, col))
            w.deck(e, n, y + h - 2.0, r, r + 1.0, g.uniform(0, 3), g.uniform(5, 8), rail=False, lamps=int(g.random() < 0.6), tint="sodium" if g.random() < 0.3 else "led")
            if h > 13:
                pipes.append(([m + z * h, m + z * (h + 0.8), m + u * (r + 0.4) + z * (h + 0.8), m + u * (r + 0.4) + z * 5], 0.16))
        else:
            s = max(W * 0.42, 0.7)
            open_ = h < 13 and (L > 2 * W or g.random() < 0.45)
            k = max(1, int(round(L / 8)))
            tiers = ([h - 0.6] if h < 7.5 else [h * 0.6, h - 0.6]) if open_ else list(np.arange(4.8, h - 2.2, 5.2)) or [h - 2.6]
            for i in range(k + 1):
                q = m + u * L * 0.96 * (i / k - 0.5)
                for o in (-s, s):
                    legs.append((q + v * o - z * 0.3, q + v * o + z * tiers[-1]))
                for t in tiers[-1:] if open_ else tiers:
                    beams.append((q - v * s + z * t, q + v * s + z * t))
            for t in tiers:
                for o in (-s, s):
                    beams.append((m - u * L * 0.48 + v * o + z * t, m + u * L * 0.48 + v * o + z * t))
                if open_:  # a short run of pipes on its own legs
                    for o in np.arange(-s + 0.3, s - 0.1, g.uniform(0.6, 0.9)):
                        r = float(g.choice([0.09, 0.13, 0.18, 0.26], p=[0.3, 0.3, 0.25, 0.15]))
                        pipes.append(([m - u * L * 0.5 + v * o + z * (t + r + 0.1), m + u * L * 0.5 + v * o + z * (t + r + 0.1)], r))
                else:  # floors with a drum each
                    floors.append((m + z * t, (L * 0.96, 0.08, 2 * s) if east else (2 * s, 0.08, L * 0.96)))
                    r = float(g.uniform(0.45, 0.95))
                    if W > 2.6 * r and g.random() < 0.75:
                        lie(m + v * g.uniform(-0.4, 0.4) + z * (t + r + 0.4), r, L * 0.75)
            if g.random() < 0.6:
                w.lamp(*(m + v * s)[:2], y + tiers[-1] + 2.4, "sodium" if g.random() < 0.34 else "led", float(g.choice([260, 380])))
    P = lambda q: w.p(q[:, 0], q[:, 1], q[:, 2])
    for lo, hi, sides in ((0, 0.45, 5), (0.45, 1.0, 6), (1.0, 9, 8)):  # small ones need fewer sides
        q = [k for k in caps if lo <= k[2] < hi]
        capsules(w.b, P(np.array([k[0] for k in q])), P(np.array([k[1] for k in q])), np.array([k[2] for k in q]), sides=sides, color=np.array([k[3] for k in q]))
    tubes(w.b, P(np.array([k[0] for k in legs])), P(np.array([k[1] for k in legs])), 0.15, sides=4, color=STEEL, mat=PAINT)
    bars(w.b, P(np.array([k[0] for k in beams])), P(np.array([k[1] for k in beams])), 0.18, 0.3, color=STEEL)
    boxes(w.b, P(np.array([k[0] for k in floors])), np.array([k[1] for k in floors]), color=GRATE, floor=True)
    boxes(w.b, P(np.array([k[0] for k in plinths])), np.array([k[1] for k in plinths]), color=CONC, mat=CONCRETE)
    for pts, r in pipes:
        c = shades[g.choice(7, p=odds)]
        if len(pts) == 2:
            tubes(w.b, P(np.array(pts[:1])), P(np.array(pts[1:])), r, sides=4 if r < 0.15 else 5, color=c, mat=PAINT)
        else:
            w.m.tube(P(np.array(pts)), r, sides=5, caps=False, color=c, mat=PAINT)


def flare(w, name, e, n, top):
    """Flare stack: a slim riser that carries itself, with the seal and the burner at its tip. The flame is in Industry.ts."""
    y0 = float(level(e, n))
    at = w.p(e, n, 0)
    grey = (140, 142, 140)
    shell(w.b, at, [(1.5, y0 - 0.4), (1.5, y0 + 1), (1.15, y0 + 12), (0.95, y0 + 26), (0.8, y0 + 42), (0.72, y0 + top - 13)], 14, color=grey, mat=PAINT, stain=0.06)
    shell(w.b, at, [(0.72, y0 + top - 13), (1.25, y0 + top - 12.2), (1.25, y0 + top - 7.2), (0.6, y0 + top - 6.4), (0.58, y0 + top - 3.2)], 14, color=(120, 118, 114), mat=PAINT, stain=0.08)
    shell(w.b, at, [(0.62, y0 + top - 3.2), (0.7, y0 + top - 1.2), (0.86, y0 + top), (0.74, y0 + top), (0.6, y0 + top - 1.4), (0.02, y0 + top - 1.4)], 14, color=(72, 60, 52), mat=PAINT)
    shell(w.b, at, [(0.95, y0 + top - 0.5), (1.12, y0 + top - 0.5), (1.12, y0 + top - 0.26), (0.95, y0 + top - 0.26)], 14, color=(96, 84, 74), mat=PAINT, smooth=False)
    a = np.linspace(0, 2 * np.pi, 5)[:-1] + 0.4
    x, z = e + 1.05 * np.cos(a), n + 1.05 * np.sin(a)
    tubes(w.b, w.p(x, z, y0 + 1), w.p(x, z, y0 + top - 0.2), 0.09, sides=5, color=SILVER, mat=PAINT)
    shell(w.f, at, [(1.2, y0), (0.6, y0 + top - 1)], 5, color=grey, mat=PAINT)
    for h, k in ((top - 5.0, 3), (top - 15.0, 1), (top * 0.42, 1)):
        w.deck(e, n, y0 + h, 0.75, 2.5, lamps=k, tint="led", cd=320)
    w.ladder(e + 1.5, n, (1, 0), y0, y0 + top - 5)
    boxes(w.b, w.p(e, n, y0 + 0.2), (5, 1.0, 5), color=CONC, mat=CONCRETE)


def seal_drums(w):
    """Upright drums at the foot of both flares, where the gas passes through water."""
    for e, n, r, h in ((-2614.5, -6668.5, 2.0, 16.5), (-2560, -6521, 1.9, 15.0), (-2553.5, -6518, 1.3, 9.0), (-2652, -6702.5, 1.7, 6.5)):
        w.column(e, n, r, h, foot=1.6, color=WHITE, decks=[h * 0.7], over=False)
    y = float(level(-2560, -6515))
    pipe(w.b, [w.p(-2560, -6519, y + 14.5), w.p(-2560, -6519, y + 17), w.p(-2560, -6508.6, y + 17), w.p(-2581.8, -6508.6, y + 17)], 0.55, color=WHITE, mat=PAINT, sides=10)
    pipe(w.b, [w.p(-2614.5, -6668.5, y + 16), w.p(-2614.5, -6668.5, y + 18.4), w.p(-2612, -6665, y + 18.4), w.p(-2612, -6665, y + 7.4)], 0.6, color=WHITE, mat=PAINT, sides=10)
    pipe(w.b, [w.p(-2676, -6722, y + 6.8), w.p(-2680.4, -6726, y + 6.8)], 0.5, color=WHITE, mat=PAINT, sides=10)


def trains(w):
    """Black tank cars on the sidings, and the loading rack over two of the tracks."""
    g = np.random.default_rng(7)
    M = []
    for n, e0, e1 in plan.TRACKS:
        e = e0 + 9 + g.uniform(0, 4)
        while e < e1 - 9:
            if g.random() < 0.8:
                M.append((e, n))
            e += 17.4 if g.random() < 0.93 else 32
    M = np.array(M)
    y = level(M[:, 0], M[:, 1]) + 0.2
    dark = np.where(g.random(len(M))[:, None] < 0.86, np.array([[34, 35, 37]]), np.array([[176, 178, 176]])) * g.uniform(0.9, 1.25, len(M))[:, None]
    A, C = M - (6.9, 0), M + (6.9, 0)
    tubes(w.b, w.p(*A.T, y + 2.75), w.p(*C.T, y + 2.75), 1.5, sides=12, color=dark, mat=PAINT)
    for q, s in ((A, -1), (C, 1)):
        last, r = q, 1.5
        for k, f in ((0.32, 0.8), (0.55, 0.02)):
            nxt = q + (s * k, 0)
            tubes(w.b, w.p(*last.T, y + 2.75), w.p(*nxt.T, y + 2.75), r, sides=12, color=dark, mat=PAINT, r1=1.5 * f)
            last, r = nxt, 1.5 * f
        t = M + (s * 5.6, 0)
        boxes(w.b, w.p(*t.T, y + 0.62), (3.0, 0.7, 2.2), color=(44, 42, 40))
    boxes(w.b, w.p(*M.T, y + 1.12), (15.4, 0.3, 0.9), color=(40, 40, 42), floor=True)
    shell_at = w.p(*M.T, y + 4.2)
    boxes(w.b, shell_at, (1.5, 0.5, 1.2), color=GALV)
    tubes(w.d, w.p(*(M - (1.8, 1.0)).T, y + 5.1), w.p(*(M + (1.8, -1.0)).T, y + 5.1), 0.04, sides=3, color=GALV, mat=PAINT)
    # Rails, for the other trains stay on the main line.
    for n, e0, e1 in plan.TRACKS:
        x = np.linspace(e0, e1, 9)
        z = level(x, np.full(9, n))
        for o in (-0.72, 0.72):
            bars(w.b, w.p(x[:-1], n + o, z[:-1] + 0.16), w.p(x[1:], n + o, z[1:] + 0.16), 0.08, 0.16, color=(112, 96, 84))
    w.frame(-1740, -6637, -1729, -6602, (5.2, 10.5), fill=0.1, stair=(-1742, -6620, (0, 1)))
    for e in np.arange(-1840, -1500, 34):
        w.lamp(e, -6560.5, float(level(e, -6560)) + 9, "led", 700)


def docks(w):
    """The refinery's landings on the lake: steel floats that ride with the river, tied to round cells of sheet pile."""
    rust = (112, 66, 48)
    for (e0, n0), (e1, n1), wide, foot, shore in (((-2718, -6556), (-2662, -6476), 9.5, (-2685, -6522), (-2655, -6542)), ((-2795, -6655), (-2735, -6578), 10.5, (-2755, -6620), (-2722, -6643))):
        y = 3.35
        a, c = np.array([e0, n0]), np.array([e1, n1])
        d = (c - a) / np.linalg.norm(c - a)
        L = float(np.linalg.norm(c - a))
        h = np.arctan2(d[0], d[1])
        m = (a + c) / 2
        boxes(w.b, w.p(*m, y + 0.5), (wide, 2.6, L), heading=h, color=rust)
        boxes(w.b, w.p(*(m + d * 6), y + 3.2), (4.0, 2.8, 9.0), heading=h, color=(196, 196, 188))
        s = np.linspace(-L / 2 + 4, L / 2 - 4, 7)
        o = np.array([d[1], -d[0]])
        q = m + d * s[:, None] - o * (wide / 2 - 0.8)
        tubes(w.b, w.p(*q.T, y + 1.8), w.p(*q.T, y + 3.2), 0.28, sides=8, color=(70, 66, 62), mat=PAINT)
        for k in (0.25, 0.5, 0.75):
            q = a + d * L * k
            tubes(w.b, w.p(*(q + o * 1.2), y + 1.8), w.p(*(q + o * 1.2), y + 9.5), 0.16, sides=6, color=STEEL, mat=PAINT)
            tubes(w.b, w.p(*(q + o * 1.2), y + 9.2), w.p(*(q - o * 4.8), y + 6.0), 0.12, sides=6, color=STEEL, mat=PAINT)
            w.lamp(*(q + o * 1.2), y + 10, "led", 900)
        w.rails([(*(a + o * (wide / 2 - 0.2) * k + d * z), y + 1.8) for k, z in ((-1, 1), (-1, L - 1), (1, L - 1), (1, 1), (-1, 1))], color=(180, 176, 160))
        truss(w, (*foot, y + 2.2), (*shore, float(level(*shore)) + 1.2), 2.4, 2.2)
        for k in (0.12, 0.88):
            q = a + d * L * k + o * (wide / 2 + 6)
            cell(w, *q, 4.6, 15.5)


def cell(w, e, n, r, top, color=(120, 92, 74)):
    """Mooring cell: a ring of steel sheet piles filled with stone; top in the scene."""
    shell(w.b, w.p(e, n, 0), [(r, -9), (r, 3.0), (r, 7.0), (r, top)], 18, color=color, mat=12, stain=0.12, seed=int(abs(e)))
    shell(w.b, w.p(e, n, 0), [(r, top), (r + 0.15, top), (r + 0.15, top + 0.45), (r - 0.2, top + 0.45), (0.02, top + 0.5)], 18, color=CONC, mat=CONCRETE, smooth=False)
    tubes(w.b, w.p(e, n, top + 0.4), w.p(e, n, top + 1.5), 0.3, sides=8, color=DARK, mat=PAINT)


def truss(w, a, c, wide, tall, color=(136, 140, 140), deck=GRATE, b=None, step=2.6):
    """Walkway or belt bridge: four chords with uprights and diagonals, and a floor; ends as (east, north, height in the scene)."""
    a, c = np.asarray(a, float), np.asarray(c, float)
    d = c - a
    L = float(np.linalg.norm(d))
    k = max(2, int(round(L / step)))
    o = np.array([d[1], -d[0], 0]) / np.linalg.norm(d[:2]) * wide / 2
    s = a + d * np.linspace(0, 1, k + 1)[:, None]
    lift = np.array([0, 0, tall])
    b = b or w.b
    P = lambda q: w.p(q[..., 0], q[..., 1], q[..., 2])
    for g in (o, -o):
        for z in (0 * lift, lift):
            bars(b, P(s[:1] + g + z), P(s[-1:] + g + z), 0.16, color=color)
        bars(b, P(s + g), P(s + g + lift), 0.1, color=color)
        up_ = np.arange(k) % 2 == 0
        lo, hi = np.where(up_[:, None], s[:-1] + g, s[:-1] + g + lift), np.where(up_[:, None], s[1:] + g + lift, s[1:] + g)
        bars(b, P(lo), P(hi), 0.1, color=color)
    quads(b, [[P(s[0] - o), P(s[-1] - o), P(s[-1] + o), P(s[0] + o)]], color=deck, both=True)


def lagoon(w):
    """Waste water works in the south-east: a green basin, round tanks and the walk between them."""
    ring = [(-1560, -6885), (-1500, -6885), (-1500, -6835), (-1552, -6835)]
    y = float(level(-1530, -6860))
    w.b.prism(shapely.Polygon(w.here(ring)), y - 0.2, y + 0.25, color=(62, 78, 48), mat=17)
    for e, n, r in ((-1606, -6812, 9), (-1583, -6802, 7), (-1640, -6828, 6)):
        basin(w, e, n, r, 2.6)


def basin(w, e, n, r, h, water=(58, 64, 50), arm=True, drop=0.7, bridge=0.4):
    """Round clarifier: a low concrete wall, water almost to its rim, and the bridge that turns the scraper."""
    y0 = float(level(e, n))
    at = w.p(e, n, 0)
    k = 28 if r < 10 else 44
    shell(w.b, at, [(r + 0.35, y0 - 0.5), (r + 0.35, y0 + h), (r, y0 + h), (r, y0 + h - drop)], k, color=CONC, mat=CONCRETE, smooth=False)
    shell(w.b, at, [(r, y0 + h - drop), (0.02, y0 + h - drop + 0.01)], k, color=water, mat=17)
    shell(w.m, at, [(r - 0.9, y0 + h - drop - 0.05), (r - 0.9, y0 + h - drop + 0.3), (r - 1.05, y0 + h - drop + 0.3), (r - 1.05, y0 + h - drop - 0.05)], k, color=GALV, mat=PAINT, smooth=False)
    if arm:
        q = np.array([np.cos(bridge), np.sin(bridge)])
        a = np.array([e, n])
        o = np.array([-q[1], q[0]]) * 0.6
        Y = y0 + h + 0.35
        quads(w.b, [[w.p(*(a - q * 0.8 - o), Y), w.p(*(a + q * (r + 0.6) - o), Y), w.p(*(a + q * (r + 0.6) + o), Y), w.p(*(a - q * 0.8 + o), Y)]], color=GRATE, both=True)
        for s in (o, -o):
            w.rails([(*(a - q * 0.8 + s), Y), (*(a + q * (r + 0.6) + s), Y)], b=w.m, color=GALV)
        shell(w.b, at, [(min(2.4, r * 0.2), y0 + h - drop - 0.3), (min(2.4, r * 0.2), y0 + h + 0.1)], 14, color=GALV, mat=PAINT)
        boxes(w.b, w.p(e, n, Y + 0.7), (1.4, 1.4, 1.4), color=(96, 116, 124))
        w.lamp(e, n, Y + 3.0, "led", 260)
    w.block(shapely.Point(e, n).buffer(r + 0.35).difference(shapely.Point(e, n).buffer(r)), y0 + h)


def places(mid, west, east):
    y = 14.0
    basis = "reconstructed"
    mid.place("refinery", "Valero Memphis Refinery", "Makes petrol, diesel and jet fuel from up to 195,000 barrels of crude oil a day. The first refinery stood here in 1941; Valero has owned it since 2005.", basis,
              [(-2362, -6700), (-1950, -6700), (-1950, -6392), (-2362, -6392)], y + 22, y - 2)
    mid.place("refinery-cracker", "Catalytic cracker", "Breaks heavy oil into petrol on hot powder. The white plume rises from the scrubber that washes the powder and sulphur out of its flue gas: it is water.", basis,
              [(-2206, -6442), (-2168, -6442), (-2168, -6392), (-2206, -6392)], y + 52, y - 2)
    for name, e, n, top in plan.FLARES:
        west.place(f"refinery-flare-{name}", f"{name.capitalize()} flare", f"{top:.0f} m tall. Compressors have caught most of the waste gas since 2009, so on a normal night only a small flame stands here; when a unit trips it burns off what they cannot hold.", basis,
                   [(e - 4, n - 4), (e + 4, n - 4), (e + 4, n + 4), (e - 4, n + 4)], y + top + 6, y - 2)
    for k, (e, n, r, wall, roof, *_) in enumerate(plan.TANKS):
        if r < 15:
            continue
        kind = {"cone": "with a fixed roof", "dome": "under an aluminium dome", "open": "whose roof floats on the oil"}[roof]
        full = int(round(np.pi * r * r * wall / 0.158987 / 1000)) * 1000
        (west if e < -2363 else mid if e < -1945 else east).place(f"refinery-tank-{k}", "Storage tank", f"{2 * r:.0f} m across and {wall:.0f} m high, {kind}: room for about {full:,} barrels.", "measured",
                                                                 [(e + r * np.cos(a), n + r * np.sin(a)) for a in np.linspace(0, 2 * np.pi, 12, endpoint=False)], y + wall + 1, y - 2)
    for e, n, r, top in plan.SPHERES:
        east.place(f"refinery-sphere-{int(-e)}", "Pressure sphere", "Holds liquefied gas under pressure. A ball needs the least steel for its volume and has no corner to give way.", "measured",
                   [(e + r * np.cos(a), n + r * np.sin(a)) for a in np.linspace(0, 2 * np.pi, 12, endpoint=False)], y + top, y - 2)
    east.place("refinery-rail", "Refinery sidings", "Six tracks of tank cars beside the loading rack.", basis, [(-1850, -6600), (-1500, -6600), (-1500, -6562), (-1850, -6562)], y + 5, y - 2)


__all__ = ["build", "cell", "truss", "basin", "MATTE"]
