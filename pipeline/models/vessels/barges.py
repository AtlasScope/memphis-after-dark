"""River barges, measured from the keel up: hopper barges with lids or open cargo, tank barges, deck barges, their gear.

Sizes: 195 x 35 x 12 ft for hopper and deck barges, 297.5 x 54 x 13 ft for tank barges, the standards on this river.
Lid pitch, end deck lengths and deck colours were measured in NAIP photographs of tows at Memphis (2021 to 2025).
"""

import numpy as np

from mesh_format import CORRUGATED, METAL, PAINT, RUBBER

from parts import CARGO, COAL, COAMING, DARK, DECK, GREY, HOUSE, HULL, LID, NUMBER, PLATE, RIBS, SOOT, STRIPE, WALKED, WHITE, Vessel, at, bitts, board, door, kevel, plating, post, quad, rail, solid, winch

RUST = (118, 70, 52)
LENGTH, WIDTH, DEPTH = 59.4, 10.67, 3.66
SIDE = 0.95  # width of the side deck
COAM = 1.22  # height of the cargo coaming above the deck


def shell(b, length, width, depth, rake=8.2, lift=2.5, tail=0.0):
    """Hull with a raked bow (or a square one) and vertical sides."""
    H, L = width / 2, length / 2
    prof = [(-L, tail), (-L + (1.6 if tail else 0.01), 0.0), (L - rake if rake else L - 0.01, 0.0)]
    if rake:
        prof += [(L - rake * 0.45, lift * 0.42), (L, lift)] if b.lod < 2 else [(L, lift)]
    else:
        prof += [(L, 0.0)]
    split = depth - 0.42
    for (n0, y0), (n1, y1) in zip(prof, prof[1:]):
        if n1 - n0 < 0.02:
            continue
        for s in (1, -1):
            a, c = (n0, y0), (n1, y1)
            if s < 0:
                a, c = c, a
            quad(b, [(s * H, a[0], a[1]), (s * H, c[0], c[1]), (s * H, c[0], split), (s * H, a[0], split)], color=RUST, mat=PLATE, part=HULL)
        if y0 > 0.01 or y1 > 0.01:
            quad(b, [(-H, n1, y1), (H, n1, y1), (H, n0, y0), (-H, n0, y0)], color=RUST, mat=PLATE, part=HULL, ao=0.5)
    for s in (1, -1):  # the upper strake stands a little proud, scarred by every lock wall and neighbour
        a, c = (-L, L) if s > 0 else (L, -L)
        plating(b, (s * (H + 0.03), a), (s * (H + 0.03), c), split, depth, part=HULL, color=(96, 60, 46), mat=PLATE, low=0.8, high=1.0)
    quad(b, [(H, L, lift if rake else 0), (-H, L, lift if rake else 0), (-H, L, depth), (H, L, depth)], color=RUST, mat=PLATE, part=HULL)
    quad(b, [(-H, -L, tail), (H, -L, tail), (H, -L, depth), (-H, -L, depth)], color=RUST, mat=PLATE, part=HULL)
    if b.lod == 0:
        for s in (1, -1):
            for y in (1.75, 2.62):
                n1 = L - (0.4 if not rake else max(0.4, rake * (1 - y / lift) * 0.62))
                b.beam(at(s * (H + 0.02), -L + 0.3, y), at(s * (H + 0.02), n1, y), 0.07, 0.09, color=(96, 60, 46), mat=PAINT, part=HULL)
        for e in np.linspace(-H + 0.9, H - 0.9, 5):  # push pads on the headlog and the transom
            solid(b, e, L + 0.05, lift + 0.15 if rake else 1.0, 0.36, 0.12, depth - (lift + 0.3 if rake else 1.2), color=(70, 46, 38))
            solid(b, e, -L - 0.05, 1.2, 0.36, 0.12, depth - 1.35, color=(70, 46, 38))


def end_gear(b, length, width, depth, bow, stern, hatches=True):
    """Timberheads, kevels, hand winches and hatches on the two end decks."""
    H, L = width / 2, length / 2
    if b.lod == 2:
        return
    for s in (-1, 1):
        for n in (L - 0.85, -L + 0.75):
            bitts(b, s * (H - 0.55), n, depth, r=0.15, h=0.6, along=False, color=(44, 40, 38))
        for n in np.linspace(-L + 9, L - 10, 4):
            kevel(b, s * (H - 0.36), n, depth, color=(52, 46, 42), size=0.6)
        bitts(b, s * (H - 0.42), 0.0, depth, r=0.13, h=0.5, gap=0.42, color=(44, 40, 38))
        winch(b, s * (H - 2.0), L - 1.5, depth, yaw=np.pi / 2, scale=0.8, color=(120, 124, 126))
        if stern > 1.3:
            winch(b, s * (H - 2.0), -L + 0.72, depth, yaw=np.pi / 2, scale=0.62, color=(120, 124, 126))
    if hatches and b.lod == 0 and bow > 3:
        for e in (-3.4, -1.1, 1.1, 3.4):
            b.lathe([(0.36, 0), (0.36, 0.2), (0.4, 0.2), (0.4, 0.27), (0, 0.3)], center=at(e, L - 3.2, depth), sides=12, color=(60, 52, 46), mat=PAINT)


def hopper(name, lod, rake=True):
    """The open hull of a dry cargo barge."""
    b = Vessel(name, lod)
    H, L = WIDTH / 2, LENGTH / 2
    bow, stern = (5.0, 1.45) if rake else (1.35, 1.35)
    shell(b, LENGTH, WIDTH, DEPTH, 8.2 if rake else 0.0)
    e, a, f = H - SIDE, -L + stern, L - bow
    y = DEPTH
    for p in ([(-H, f, y), (H, f, y), (H, L, y), (-H, L, y)], [(-H, -L, y), (H, -L, y), (H, a, y), (-H, a, y)], [(e, a, y), (H, a, y), (H, f, y), (e, f, y)], [(-H, a, y), (-e, a, y), (-e, f, y), (-H, f, y)]):
        quad(b, p, color=(150, 128, 78), mat=WALKED, part=DECK)
    ring = [(e, a), (e, f), (-e, f), (-e, a)]
    top = y + COAM
    inner = [(e - 0.12, a + 0.12), (e - 0.12, f - 0.12), (-e + 0.12, f - 0.12), (-e + 0.12, a + 0.12)]
    for k in range(4):
        p, q, ip, iq = ring[k], ring[(k + 1) % 4], inner[k], inner[(k + 1) % 4]
        plating(b, p, q, y, top, part=COAMING, color=(120, 44, 40), mat=PLATE, low=0.7, high=1.0)
        plating(b, iq, ip, 0.4, top, part=COAMING, color=(120, 60, 50), mat=PLATE, low=0.15, high=0.95)
        quad(b, [(*p, top), (*q, top), (*iq, top), (*ip, top)], color=(120, 44, 40), mat=PAINT, part=COAMING)
        if lod == 0:
            b.beam(at(*p, top - 0.12), at(*q, top - 0.12), 0.2, 0.09, color=(110, 42, 38), mat=PAINT, part=COAMING)
    # The floor stays above the river even in an empty barge: the page draws the water as one sheet.
    quad(b, [(-e, a, 0.95), (e, a, 0.95), (e, f, 0.95), (-e, f, 0.95)], color=(92, 70, 58), mat=PLATE, ao=0.25)
    if lod == 0:
        for n in np.arange(a + 1.6, f - 0.5, 3.1):  # knees that hold the coaming upright
            for s in (-1, 1):
                if a + 2.8 < n < a + 7.4 if s > 0 else f - 7.4 < n < f - 2.8:
                    continue  # room for the number
                b.flat([at(s * (e + 0.42), n, y), at(s * e, n, y), at(s * e, n, top - 0.15)], [(0, 1, 2), (2, 1, 0)], color=(110, 42, 38), mat=PAINT, part=COAMING)
        for s in (-1, 1):
            for n in (a + 2.4, f - 2.0):
                for k in range(3):
                    b.beam(at(s * (e + 0.1), n - 0.2, y + 0.3 + 0.3 * k), at(s * (e + 0.1), n + 0.2, y + 0.3 + 0.3 * k), 0.03, 0.03, color=GREY, mat=PAINT)
            solid(b, s * (H - 0.3), -L + 3.0, y, 0.05, 0.05, 0.9, color=(230, 200, 60))
    end_gear(b, LENGTH, WIDTH, DEPTH, bow, stern)
    if lod < 2:
        board(b, (e, a + 3.0), (e, a + 7.2), y + 0.28, 0.66, 0.5, NUMBER, COAMING, 0.03)
        board(b, (-e, f - 3.0), (-e, f - 7.2), y + 0.28, 0.66, 0.5, NUMBER, COAMING, 0.03)
        if rake:
            board(b, (3.4, L), (1.0, L), 2.75, 0.62, 0.42, NUMBER, HULL, 0.03)
    b.marks = {"hold": [a, f, e]}
    return b


def lids(name, lod, rake=True):
    """Nine arched covers, every other one a hand higher so that they can be rolled over their neighbours."""
    b = Vessel(name, lod)
    L = LENGTH / 2
    a, f = (-L + 1.45, L - 5.0) if rake else (-L + 1.35, L - 1.35)
    half = WIDTH / 2 - SIDE + 0.22
    y0 = DEPTH + COAM
    count = 9 if lod < 2 else 1
    steps = (10, 6, 4)[lod]
    u = np.linspace(-1, 1, steps + 1)
    arch = 1 - np.abs(u) ** 2.4
    for k in range(count):
        n0, n1 = a - 0.1 + (f - a + 0.2) * k / count, a - 0.1 + (f - a + 0.2) * (k + 1) / count
        high = 0.16 * (k % 2)
        n0, n1 = n0 - 0.14 * (k % 2), n1 + 0.14 * (k % 2)
        rise = 0.62 + high
        x = u * (half + 0.05 * (k % 2))
        h = y0 + 0.16 + high * 0.6 + rise * arch
        slope = np.gradient(h, x)
        nrm = np.stack([-slope, np.ones_like(slope), 0 * slope], 1)
        nrm /= np.linalg.norm(nrm, axis=1, keepdims=True)
        run = np.r_[0, np.cumsum(np.hypot(np.diff(x), np.diff(h)))]
        pos = np.concatenate([[at(x[i], n, h[i]) for i in range(steps + 1)] for n in (n0, n1)])
        m = steps + 1
        tri = [t for i in range(steps) for t in ((i, i + 1, m + i + 1), (i, m + i + 1, m + i))]
        b.add(pos, np.concatenate([nrm, nrm]), tri, color=(206, 206, 198), mat=RIBS, part=LID, uv=[(run[i], n + 40) for n in (n0, n1) for i in range(m)], ao=0.98)
        # The rim down to the coaming, and the end arches that show where neighbours differ in height.
        for s in (1, -1):
            p, q = ((s * abs(x[0]), n0), (s * abs(x[0]), n1)) if s > 0 else ((s * abs(x[0]), n1), (s * abs(x[0]), n0))
            plating(b, p, q, y0 - 0.1, h[0], part=LID, color=(206, 206, 198), low=0.7, high=0.9)
        if lod < 2 or k in (0, count - 1):
            for n, face in ((n0, -1), (n1, 1)):
                low = np.full(m, y0 - 0.05)
                pts = [at(x[i], n, h[i]) for i in range(m)] + [at(x[i], n, low[i]) for i in range(m)]
                tri = [t for i in range(steps) for t in (((i, m + i, m + i + 1), (i, m + i + 1, i + 1)) if face < 0 else ((i, m + i + 1, m + i), (i, i + 1, m + i + 1)))]
                b.add(pts, np.tile((0, 0, -face), (2 * m, 1)), tri, color=(180, 180, 172), mat=PAINT, part=LID, uv=[(x[i % m] + 10, 1.0) for i in range(2 * m)], ao=0.8)
        if lod == 0:
            mid = (n0 + n1) / 2
            for s in (-1, 1):
                for n in (mid - 1.7, mid + 1.7):
                    solid(b, s * half * 0.45, n, np.interp(half * 0.45, x, h) - 0.03, 0.26, 0.09, 0.2, color=(150, 146, 136))
                for n in (n0 + 0.5, n1 - 0.5):
                    solid(b, s * (half + 0.06), n, y0 - 0.12, 0.12, 0.3, 0.22, color=(90, 84, 78))
    if lod == 0:  # hoops of galvanised strip at the overlaps
        for k in range(1, count):
            n = a + (f - a) * k / count
            b.tube([at(xx, n, y0 + 0.32 + 0.78 * (1 - abs(xx / half) ** 2.4)) for xx in np.linspace(-half, half, 9)], 0.035, sides=3, caps=False, color=(168, 170, 168), mat=METAL)
    return b


def pile(name, lod, seed=3, span=(-23.0, 21.0), half=4.2, gap=3.5, base=3.5, height=1.45, low=3.5):
    """Coal, stone or sand as the loader's spout leaves it: a row of cones run into a ridge. `low` keeps its foot above the river outside."""
    b = Vessel(name, lod)
    rng = np.random.default_rng(seed)
    n = np.arange(span[0] + gap / 2, span[1], gap)
    tops = np.stack([rng.normal(0, 0.35, len(n)), n + rng.normal(0, 0.3, len(n)), base + height * rng.uniform(0.82, 1.08, len(n))], 1)
    gn = np.linspace(*span, (90, 34, 9)[lod])
    ge = np.linspace(-half, half, (13, 7, 4)[lod])
    E, N = np.meshgrid(ge, gn)
    y = np.full(E.shape, low)
    for x0, n0, h in tops:
        r = np.hypot((E - x0) * 0.86, N - n0)
        y = np.maximum(y, h - 0.62 * np.sqrt(r * r + 0.12))
    y += 0.05 * np.sin(E * 5.1 + N * 2.3) * np.sin(N * 4.7 - E * 1.9) if lod == 0 else 0
    for s in (0, -1):  # it slumps against the ends of the hold
        y[s] = np.maximum(low - 0.1, y[s] - 0.5)
    dn, de = np.gradient(y, gn, ge)
    nrm = np.stack([-de, np.ones_like(y), dn], -1)
    nrm /= np.linalg.norm(nrm, axis=-1, keepdims=True)
    r, c = y.shape
    tri = [t for i in range(r - 1) for j in range(c - 1) for t in ((i * c + j, i * c + j + 1, (i + 1) * c + j + 1), (i * c + j, (i + 1) * c + j + 1, (i + 1) * c + j))]
    shade = np.clip(0.55 + 0.3 * (y - y.min()) / np.ptp(y), 0, 1).ravel()
    b.add(np.stack([E, y, -N], -1).reshape(-1, 3), nrm.reshape(-1, 3), tri, color=(38, 36, 35), mat=COAL, part=CARGO, uv=np.stack([E + 10, N + 40], -1).reshape(-1, 2), ao=shade)
    return b


def stacked(name, lod):
    """Lids rolled together at both ends of an open barge."""
    b = Vessel(name, lod)
    half = WIDTH / 2 - SIDE + 0.24
    y0 = DEPTH + COAM
    x = np.linspace(-half, half, (9, 6, 4)[lod])
    for n0, n1 in ((-28.2, -21.8), (18.2, 24.6)):
        for k in range(4 if lod == 0 else 1):
            h = y0 + 0.16 + 0.19 * k + (0.0 if lod == 0 else 0.5) + 0.66 * (1 - np.abs(x / half) ** 2.4)
            shift = 0.12 * k
            pts = [at(x[i], n, h[i]) for n in (n0 + shift, n1 + shift) for i in range(len(x))]
            m = len(x)
            tri = [t for i in range(m - 1) for t in ((i, i + 1, m + i + 1), (i, m + i + 1, m + i))]
            slope = np.gradient(h, x)
            nrm = np.stack([-slope, np.ones_like(slope), 0 * slope], 1)
            nrm /= np.linalg.norm(nrm, axis=1, keepdims=True)
            b.add(pts, np.concatenate([nrm, nrm]), tri, color=(206, 206, 198), mat=RIBS, part=LID, uv=[(xx + 10, n + 40) for n in (n0, n1) for xx in x])
            for n, face in ((n0 + shift, -1), (n1 + shift, 1)):
                p = [at(x[i], n, h[i]) for i in range(m)] + [at(x[i], n, h[i] - (0.17 if lod == 0 else 0.8)) for i in range(m)]
                tri = [t for i in range(m - 1) for t in (((i, m + i, m + i + 1), (i, m + i + 1, i + 1)) if face < 0 else ((i, m + i + 1, m + i), (i, i + 1, m + i + 1)))]
                b.add(p, np.tile((0, 0, -face), (2 * m, 1)), tri, color=(190, 190, 182), mat=PAINT, part=LID, ao=0.75)
            if k == 0:
                for s in (1, -1):
                    p, q = ((s * half, n0), (s * half, n1)) if s > 0 else ((s * half, n1), (s * half, n0))
                    plating(b, p, q, y0 - 0.1, y0 + (0.78 if lod == 0 else 0.6), part=LID, color=(206, 206, 198), low=0.6, high=0.9)
    return b


def tank(name, lod):
    """Tank barge: a flat red deck crowded with pipes, valves, hatches and a pump house, and nothing higher than a man save the boom."""
    length, width, depth = 90.8, 16.46, 3.96
    b = Vessel(name, lod)
    H, L = width / 2, length / 2
    shell(b, length, width, depth, 9.5, 2.7)
    quad(b, [(-H, -L, depth), (H, -L, depth), (H, L, depth), (-H, L, depth)], color=(150, 58, 50), mat=WALKED, part=DECK)
    e, a, f = H - 0.55, -L + 3.0, L - 6.5
    pipe = {"color": (196, 190, 178), "mat": PAINT, "part": HOUSE}
    y = depth
    if lod == 2:
        solid(b, 0, -2, y, 2.6, f - a - 8, 0.8, color=(160, 90, 80), part=DECK)
        solid(b, 2.8, -14, y, 3.0, 4.2, 2.3, color=WHITE, part=HOUSE)
        return b
    for k, x in enumerate((-0.75, 0.0, 0.75)):
        b.tube([at(x, a + 4 + k, y + 0.55), at(x, f - 3 - k, y + 0.55)], 0.17 if k != 1 else 0.12, sides=8 if lod == 0 else 4, **pipe)
    for n in np.arange(a + 5, f - 3, 6.2 if lod == 0 else 12.4):
        b.beam(at(-1.2, n, y + 0.32), at(1.2, n, y + 0.32), 0.16, 0.12, color=(120, 48, 42), mat=PAINT, part=DECK)
        for x in (-1.05, 1.05):
            b.beam(at(x, n, y), at(x, n, y + 0.32), 0.14, 0.14, up=(1, 0, 0), color=(120, 48, 42), mat=PAINT, part=DECK)
    for x0, x1 in ((-0.6, -H + 1.4), (0.6, H - 1.4)):  # the manifold reaches to both sides amidships
        for n in (-1.0, 0.4):
            b.tube([at(x0, n, y + 0.6), at(x1, n, y + 0.6)], 0.15, sides=8 if lod == 0 else 4, **pipe)
            if lod == 0:
                b.lathe([(0.24, 0), (0.24, 0.05)], center=at(x1, n, y + 0.6), sides=10, **pipe)
                for xx in (x0 * 3, x1 * 0.72):
                    b.tube([at(xx, n, y + 0.6), at(xx, n, y + 1.15)], 0.04, sides=5, color=GREY, mat=PAINT)
                    b.lathe([(0.24, 0), (0.24, 0.05), (0.18, 0.05), (0.18, 0)], center=at(xx, n, y + 1.12), sides=12, color=(180, 40, 34), mat=PAINT)
    solid(b, 0, -0.3, y, width - 1.6, 3.4, 0.16, color=(120, 48, 42), part=DECK)
    for n in np.linspace(a + 5, f - 4, 6 if lod == 0 else 4):  # tank hatches, vents
        for x in (-4.6, 4.6):
            r = 0.55
            b.lathe([(r, 0), (r, 0.62), (r * 1.12, 0.62), (r * 1.12, 0.7), (0, 0.8)], center=at(x, n, y), sides=12 if lod == 0 else 6, color=(150, 60, 52), mat=PAINT, part=DECK)
        if lod == 0:
            b.tube([at(1.9, n + 1.5, y), at(1.9, n + 1.5, y + 1.0)], 0.07, sides=6, **pipe)
            solid(b, 1.9, n + 1.5, y + 1.0, 0.28, 0.28, 0.28, skip=(), color=(186, 180, 168))
    # Pump house with its engine, exhaust and light mast.
    solid(b, 2.9, -13.0, y + 0.15, 2.9, 4.4, 2.15, color=WHITE, part=HOUSE)
    solid(b, 2.9, -13.0, y + 2.3, 3.2, 4.7, 0.1, color=GREY, part=HOUSE)
    if lod == 0:
        door(b, (4.35, -15.2), (4.35, -10.8), 1.2, y + 0.15)
        b.flat([at(4.39, -13.2, y + 0.9), at(4.39, -11.4, y + 0.9), at(4.39, -11.4, y + 1.9), at(4.39, -13.2, y + 1.9)], [(0, 1, 2, 3)], color=(120, 124, 124), mat=CORRUGATED)
    b.tube([at(2.4, -14.4, y + 2.3), at(2.4, -14.4, y + 3.5), at(2.4, -14.9, y + 3.8)], 0.14, sides=6, color=(40, 36, 34), mat=SOOT)
    solid(b, -3.2, -12.0, y, 1.6, 2.6, 1.3, color=(176, 178, 172), part=HOUSE)
    # Hose boom.
    post(b, -2.4, 3.0, y, y + 5.2, 0.16, sides=8 if lod == 0 else 4, color=WHITE, part=HOUSE)
    b.beam(at(-2.4, 3.0, y + 5.0), at(-6.6, 4.6, y + 4.3), 0.16, 0.2, color=WHITE, mat=PAINT, part=HOUSE)
    if lod == 0:
        b.beam(at(-2.4, 3.0, y + 5.2), at(-6.2, 4.45, y + 4.45), 0.03, 0.03, color=DARK, mat=PAINT)
    for s in (-1, 1):  # spill rail, hand rail along the walk
        c0, c1 = (s * e, a), (s * e, f)
        b.beam(at(*c0, y + 0.13), at(*c1, y + 0.13), 0.06, 0.26, color=(130, 52, 46), mat=PAINT, part=DECK)
        rail(b, [(s * 1.6, a + 6), (s * 1.6, -3.5)], y, color=(220, 210, 160), gap=2.4)
        rail(b, [(s * 1.6, 3.5), (s * 1.6, f - 4)], y, color=(220, 210, 160), gap=2.4)
    for n in (a, f):
        b.beam(at(-e, n, y + 0.13), at(e, n, y + 0.13), 0.06, 0.26, color=(130, 52, 46), mat=PAINT, part=DECK)
    end_gear(b, length, width, depth, 6.5, 3.0, hatches=False)
    board(b, (H + 0.04, 8.0), (H + 0.04, 13.0), 2.7, 0.9, 0.62, NUMBER, HULL, 0.03)
    board(b, (-H - 0.04, -8.0), (-H - 0.04, -13.0), 2.7, 0.9, 0.62, NUMBER, HULL, 0.03)
    return b


def flat_barge(name, lod):
    """Deck barge with low bin walls, for stone, machines and work on the river."""
    b = Vessel(name, lod)
    H, L = WIDTH / 2, LENGTH / 2
    shell(b, LENGTH, WIDTH, 2.75, 6.5, 1.7)
    y = 2.75
    quad(b, [(-H, -L, y), (H, -L, y), (H, L, y), (-H, L, y)], color=(112, 84, 66), mat=WALKED, part=DECK)
    if lod < 2:
        for s in (-1, 1):
            x = s * (H - 0.7)
            solid(b, x, 0, y, 0.22, LENGTH - 11, 0.62, color=(104, 70, 54), part=COAMING)
        for n in (-L + 5.4, L - 5.4):
            solid(b, 0, n, y, WIDTH - 1.2, 0.22, 0.62, color=(104, 70, 54), part=COAMING)
        end_gear(b, LENGTH, WIDTH, y, 5.0, 2.0)
    return b


def crane(name, lod):
    """Lattice boom crane on its tracks, as the revetment and dredging plants carry."""
    b = Vessel(name, lod)
    yellow = {"color": (206, 160, 52), "mat": PAINT, "part": STRIPE}
    for s in (-1, 1):
        solid(b, s * 2.0, 0, 0, 0.9, 6.2, 1.15, color=(52, 48, 46), skip=("-y",), mat=RUBBER)
    solid(b, 0, 0, 0.5, 3.4, 3.2, 0.7, color=(60, 56, 52))
    solid(b, 0, -1.2, 1.25, 3.3, 5.6, 2.1, skip=(), **yellow)
    solid(b, -1.0, 2.2, 1.25, 1.2, 1.7, 2.1, skip=(), color=(60, 72, 78))
    solid(b, 0, -4.4, 1.3, 3.5, 1.0, 1.6, color=(70, 62, 56))
    foot, tip = np.array([0.0, 1.9, 1.7]), np.array([0.0, 17.5, 21.5])
    if lod == 2:
        b.beam(at(*foot), at(*tip), 0.8, 0.8, **yellow)
        return b
    n = 14 if lod == 0 else 7
    cs = [(-1, -1), (1, -1), (1, 1), (-1, 1)]
    at_ = lambda t, c: foot + (tip - foot) * t + np.array([c[0], -c[1] * 0.78, c[1] * 0.62]) * 0.55 * min(1.0, 0.25 + 6 * t, 0.3 + 5 * (1 - t))  # noqa: E731
    for c in cs:
        for k in range(n):
            b.beam(at(*at_(k / n, c)), at(*at_((k + 1) / n, c)), 0.09, 0.09, **yellow)
    if lod == 0:
        for k in range(n):
            for i in range(4):
                b.beam(at(*at_(k / n, cs[i])), at(*at_((k + 1) / n, cs[(i + 1) % 4])), 0.05, 0.05, **yellow)
    mast = np.array([0, -4.2, 6.4])
    b.beam(at(0, -1.0, 3.3), at(*mast), 0.18, 0.18, **yellow)
    b.beam(at(*mast), at(*tip), 0.04, 0.04, color=DARK, mat=PAINT)
    b.beam(at(*tip), at(0, 17.7, 3.0), 0.04, 0.04, color=DARK, mat=PAINT)
    solid(b, 0, 17.7, 1.8, 1.3, 1.3, 1.2, skip=(), color=(62, 58, 54))
    return b


def lashing(name, lod):
    """Wires, chains and ratchets where four barges meet; origin on deck at the crossing."""
    b = Vessel(name, lod)
    wire = {"color": (74, 70, 66), "mat": METAL}
    e, n, y = 0.62, 0.92, 0.36
    r = 0.022 if lod == 0 else 0.03
    for a, c in (((-e, -n), (e, n)), ((e, -n), (-e, n)), ((-e, -n), (-e, n)), ((e, -n), (e, n)), ((-e, -n), (e, -n)), ((-e, n), (e, n))):
        b.tube([at(*a, y), at((a[0] + c[0]) / 2, (a[1] + c[1]) / 2, y - 0.07), at(*c, y)], r, sides=4 if lod == 0 else 3, caps=False, **wire)
    if lod == 0:
        for x in (-e, e):
            b.tube([at(x, -0.42, y - 0.02), at(x, 0.42, y - 0.02)], 0.05, sides=6, color=(196, 170, 60), mat=PAINT)
            b.beam(at(x, 0, y), at(x + 0.05, 0.1, y + 0.55), 0.04, 0.03, color=GREY, mat=METAL)
        b.tube([at(-0.9, -1.4, 0.03), at(-0.5, -1.7, 0.03), at(-0.2, -1.45, 0.05), at(-0.5, -1.2, 0.03), at(-0.8, -1.35, 0.06)], 0.022, sides=4, caps=False, **wire)
    return b


__all__ = ["crane", "flat_barge", "hopper", "lashing", "lids", "pile", "stacked", "tank"]
