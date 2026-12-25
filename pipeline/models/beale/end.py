"""What closes the view down Beale Street: the last old shop building and the tower of flats behind the church."""
import numpy as np
import shapely

import arch
from kit import *
from kit import SITE
from mesh_format import BRICK, CONCRETE, CORRUGATED, FLATS, LAMP, MATTE, METAL, PAINT, PLANTING, STONE, WITH_LAMPS

PALE = (206, 188, 162)


def scroll(fr, x, y0, y1, out, w, color):
    """Cornice bracket: an S-shaped scroll seen from the side, w metres thick."""
    h = y1 - y0
    side = [(0.0, 0.0), (0.14, 0.02), (0.22, 0.12), (0.2, 0.3), (0.3, 0.45), (0.62, 0.6), (0.9, 0.72), (1.0, 0.86), (1.0, 1.0), (0.0, 1.0)]
    fr.moulding(fr.m, [(o * out, k * h) for o, k in side], y0, x - w / 2, x + w / 2, color=color, mat=PAINT)


def carpenter(bl):
    """Two storeys of painted brick with iron shop windows; the photograph of July 2026 shows it from the plaza opposite."""
    S = SITE["carpenter"]
    y = S["pavement"]
    red, white, grey = (188, 82, 74), (226, 224, 216), (92, 94, 98)
    b, f = bl.m, bl.f
    bl.ground(y)
    mass(bl, "carpenter", 9.15, 9.45, red, coping=(168, 76, 68), back=red, roof_color=(206, 206, 202), skip={S["front"], 3})
    fr = Front.of(bl, "carpenter")
    west = Front.of(bl, "carpenter", 3)
    L, W = fr.length, west.length
    # Upstairs two broad pairs of sashes, between them and the shops one long sill
    xs = (2.85, L - 2.85)
    up = [sash(fr, x, 5.36, 2.5, 2.62, pair=2, frame=white, level=0.004, seed=0.3 + 0.2 * k, depth=0.24) for k, x in enumerate(xs)]
    spans = [(0.55, 4.85), (L - 4.85, L - 0.55)]
    fr.shops(10.55, up, spans, 3.75, red, worn=0.25)
    for x in xs:
        fr.sheet(f, rect(x - 1.42, 5.36, x + 1.42, 7.98).difference(rect(x - 1.25, 5.3, x + 1.25, 7.98)), 0.05, thick=0.05, color=white, mat=PAINT)
        fr.box(f, x - 1.5, x + 1.5, 7.98, 8.5, 0, 0.1, color=white, mat=STONE)
    fr.box(b, -0.02, L + 0.02, 5.08, 5.34, 0, 0.12, color=white, mat=STONE)
    fr.band(4.98, 0.08, 0.05, b=f, color=red, mat=BRICK)
    # Shop windows, three to a group, between slim iron columns; the door is the last on the right
    kw = {"glass": (0.42, 2.72), "transom": True, "col_color": grey, "door_color": white, "door_h": 2.5}
    bay = [("W", 1.28), ("C", 0.16), ("W", 1.28), ("C", 0.16), ("W", 1.28)]
    shopfront(fr, *spans[0], 3.75, bay, "street", "dark", white, **kw)
    shopfront(fr, *spans[1], 3.75, [*bay[:-1], ("F", 1.28)], "street", "dark", white, **kw)
    # Tin cornice on three great brackets, with a little sloping roof of its own
    fr.box(b, 0, L, 8.62, 8.98, 0, 0.09, color=grey, mat=PAINT)
    for x in (0.24, L / 2, L - 0.24):
        scroll(fr, x, 8.18, 9.02, 0.62, 0.3, grey)
    fr.dentils(8.8, 0.16, 0.34, 0.12, 0.3, color=grey, mat=PAINT)
    fr.box(b, -0.12, L + 0.12, 8.98, 9.14, 0, 0.7, color=grey, mat=PAINT, skip=())
    fr.moulding(b, [(0.76, 0.0), (0.76, 0.07), (0.0, 0.42)], 9.14, -0.16, L + 0.16, color=(186, 186, 182), mat=CORRUGATED)
    fr.box(b, 0, L, 10.4, 10.55, -0.3, 0.04, color=(168, 76, 68), mat=BRICK, skip=())
    fr.text(f, L / 2, 4.38, "CARPENTER LAW", 0.34, "cinzel", weight=700, out=0.05, depth=0.05, color=(40, 34, 34), mat=METAL)
    for x in (0.3, L / 2, L - 0.3):
        fr.box(f, x - 0.08, x + 0.08, 3.05, 3.4, 0, 0.14, color=(236, 234, 228), mat=LAMP, light=0.09, prog=WITH_LAMPS)
    # The long west wall: higher in its front half, blank but for two small windows, four lamps and the creeper
    low = 11.4
    small = [sash(west, x, 1.02, 0.95, 1.25, frame=white, level=0.004) for x in (5.7, 11.3)]
    west.weather(9.4, small, red, 0.35)
    west.wall(-SUNK, 9.45, small, 0.2, color=red, mat=BRICK)
    for s in (5.7, 11.3):
        west.sheet(f, rect(s - 0.58, 0.92, s + 0.58, 2.37).difference(rect(s - 0.475, 1.02, s + 0.475, 2.27)), 0.03, thick=0.03, color=white, mat=PAINT)
    west.box(b, low, W, 9.45, 10.3, -0.3, 0.0, color=red, mat=BRICK, skip=())
    west.box(b, W - 1.2, W, 10.3, 10.55, -0.3, 0.0, color=red, mat=BRICK, skip=())
    west.box(f, low - 0.03, W + 0.02, 10.28, 10.36, -0.33, 0.04, color=(168, 76, 68), mat=BRICK, skip=())
    for s in (2.6, 7.9, 13.4, 19.3):
        west.box(f, s - 0.08, s + 0.08, 3.95, 4.3, 0, 0.14, color=(236, 234, 228), mat=LAMP, light=0.07, prog=WITH_LAMPS)
    creeper(west, 0.1, 4.7, 9.2)
    u, v = np.array([0.9921, -0.1253]), np.array([0.1253, 0.9921])
    for a, c, size in ((-2.2, 0.4, (2.7, 1.35, 1.5)), (1.4, 3.9, (1.9, 1.1, 1.3))):
        p = np.array([1061.2, -623.2]) + u * a + v * c - bl.origin
        b.box((p[0], y + 9.2 + size[1] / 2, -p[1]), size, yaw=0.126, color=(150, 148, 154), mat=PAINT)
    bl.place("carpenter", "Carpenter Law building, 386 Beale", "Shop building of the early 20th century, now a law office. It is the first house left standing east of Fourth Street.", top=10.4)


def creeper(wall, s0, s1, high, seed=8):
    """Climbing plant in winter: a brown net of stems with some leaves left, runners reaching along the wall."""
    rng = np.random.default_rng(seed)
    f = wall.f
    for _ in range(120):
        x, h = rng.uniform(s0, s1), high * rng.random() ** 0.8
        r = rng.uniform(0.3, 0.75)
        blob = shapely.Polygon([(x + r * rng.uniform(0.6, 1.15) * np.cos(t), h + r * rng.uniform(0.6, 1.25) * np.sin(t)) for t in np.linspace(0, 2 * np.pi, 9)[:-1]]).buffer(0)
        wall.sheet(f, blob.intersection(rect(0.02, -0.2, wall.length, high + 0.2)), rng.uniform(0.04, 0.12), color=tuple(int(c * rng.uniform(0.7, 1.15)) for c in (92, 78, 50)), mat=PLANTING)
    for _ in range(16):
        h, d = rng.uniform(1.5, high), rng.uniform(0.8, 3.2)
        pts = [(s1 - 0.4 + d * t, h + 0.25 * np.sin(4 * t + h), 0.03) for t in np.linspace(0, 1, 6)]
        wall.rod(f, pts, 0.03, sides=4, color=(84, 70, 48), mat=PLANTING)


def cove(bl, pts, y0, y1, flare, body=0.0, base=0.0, color=PALE):
    """A crown piece: a screen along plan points (scene, wall on the left) that curves outwards towards its top.

    body: share of its height that stands upright. Lamps at its foot lit it in 2016; later pictures show it dark, so it is.
    """
    p = np.asarray(pts, float) - bl.origin
    line = shapely.LineString(p)
    cut = np.unique(np.r_[np.linspace(0, line.length, max(2, int(line.length / 0.55))), [line.project(shapely.Point(q)) for q in p]].round(4))
    q = np.array([line.interpolate(s).coords[0] for s in cut])
    t = np.diff(p, axis=0)
    t /= np.linalg.norm(t, axis=1, keepdims=True)
    n = np.stack([t[:, 1], -t[:, 0]], 1)
    corner = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
    off = np.empty_like(q)
    for k, s in enumerate(cut):
        j = int(np.clip(np.searchsorted(corner, s + 1e-3) - 1, 0, len(t) - 1))
        i = int(np.clip(np.searchsorted(corner, s - 1e-3) - 1, 0, len(t) - 1))
        m = n[i] + n[j]
        off[k] = m / max(m @ n[j], 0.4) if i != j else n[j]
    rows = [(0.0, 0.0), (body, 0.0)] if body else [(0.0, 0.0)]
    rows += [(body + (1 - body) * u, v) for u, v in ((0.3, 0.05), (0.55, 0.2), (0.75, 0.48), (0.9, 0.82), (1.0, 1.0))]
    H = y1 - 0.28 - y0
    ring = lambda u, v: np.stack([q[:, 0] + off[:, 0] * (base + flare * v), np.full(len(q), y0 + H * u), -(q[:, 1] + off[:, 1] * (base + flare * v))], 1)
    for (u0, v0), (u1, v1) in zip(rows, rows[1:]):
        a, c = ring(u0, v0), ring(u1, v1)
        slope = np.arctan2(flare * (v1 - v0), max(H * (u1 - u0), 1e-6))
        nn = np.stack([off[:, 0] * np.cos(slope), np.full(len(q), -np.sin(slope)), -off[:, 1] * np.cos(slope)], 1)
        nn /= np.linalg.norm(nn, axis=1, keepdims=True)
        k = np.arange(len(q) - 1)
        tri = np.concatenate([np.stack([k, k + 1, k + 1 + len(q)], 1), np.stack([k, k + 1 + len(q), k + len(q)], 1)])
        bl.m.add(np.concatenate([a, c]), np.concatenate([nn, nn]), tri, color=color, mat=MATTE, uv=np.concatenate([np.stack([cut, np.full(len(q), u0 * H)], 1), np.stack([cut, np.full(len(q), u1 * H)], 1)]))
    # Edge, top and the plain back of the screen, with corners only where the plan has them
    keep = np.isin(cut, [cut[int(np.argmin(np.abs(cut - s)))] for s in corner])
    e, o = q[keep], off[keep]
    at = lambda d, h: [np.array([e[k][0] + o[k][0] * d, h, -(e[k][1] + o[k][1] * d)]) for k in range(len(e))]
    full = base + flare
    rail = {"color": color, "mat": MATTE}
    A, B, C, D = at(full, y1 - 0.28), at(full, y1), at(-0.35, y1), at(-0.35, y0 - 0.6)
    for k in range(len(e) - 1):
        bl.m.flat([A[k], A[k + 1], B[k + 1], B[k]], [(0, 1, 2, 3)], **rail)
        bl.m.flat([B[k], B[k + 1], C[k + 1], C[k]], [(0, 1, 2, 3)], **rail)
        bl.m.flat([C[k], C[k + 1], D[k + 1], D[k]], [(0, 1, 2, 3)], ao=0.7, **rail)


def venson(bl):
    """Eleven storeys of flats 60 m south of the street. Its broken crown of flared screens was measured in the lidar."""
    S = SITE["venson"]
    y = S["pavement"]
    bl.ground(y)
    b, f = bl.m, bl.f
    brick, pale, frame = (176, 134, 104), PALE, (150, 142, 130)
    ring = np.asarray(S["ring"], float)
    roof, floor0, storey = 30.9, 3.6, 2.7
    b.prism(shapely.Polygon(arch.ccw(bl.rel(ring))), y + roof - 0.3, y + roof, color=(198, 190, 178), mat=MATTE, ao=0.9)
    flats = b.glazing(bay=3.55, storey=storey, w=2.2, h=1.35, lift=0.1, recess=0.2, mull=(1.1, 0), frame=frame, use=FLATS, blinds=0.6, seed=0.21)
    stair = b.glazing(bay=2.4, storey=storey, w=0.9, h=1.3, lift=0.1, recess=0.2, mull=(0, 0.65), frame=frame, use=FLATS, blinds=0.2, seed=0.63)
    lobby = b.glazing(bay=3.0, storey=3.2, w=2.7, h=2.7, recess=0.3, mull=(1.35, 0), frame=(90, 88, 84), use=FLATS, blinds=0.1, level=0.012, seed=0.4)
    out = lambda fr, s0, s1, d, part, y0=floor0, y1=roof, cols=None, mat=BRICK, color=brick: b.wall(*[(q[0], -q[1]) for q in (fr.plan(s0, d), fr.plan(s1, d))], y + y0, y + y1, part=part, cols=cols, color=color, mat=mat)
    fronts = [Front(bl, ring[k], ring[(k + 1) % 4], y) for k in range(4)]
    for k, fr in enumerate(fronts):
        L = fr.length
        long_ = L > 30
        half, deep = (4.95, 1.2) if long_ else (2.3, 0.6)
        c0, c1 = L / 2 - half, L / 2 + half
        fr.wall(-SUNK, floor0, [], color=pale, mat=CONCRETE, s0=0, s1=c0)
        fr.wall(-SUNK, floor0, [], color=pale, mat=CONCRETE, s0=c1, s1=L)
        out(fr, 0, c0, 0, flats)
        out(fr, c1, L, 0, flats)
        # The middle steps forward
        if long_:
            out(fr, c0, c1, deep, stair, cols=4)
            out(fr, c0 + 0.6, c1 - 0.6, deep + 0.01, lobby, 0.0, 3.2, cols=3, mat=CONCRETE, color=pale)
            fr.wall(-SUNK, floor0, [], color=pale, mat=CONCRETE, s0=c0, s1=c1, out=deep)
        else:
            out(fr, c0, c1, deep, 0, -SUNK, roof)
        for s, back in ((c0, True), (c1, False)):
            q = [fr.plan(s, 0), fr.plan(s, deep)]
            q = q if back else q[::-1]
            b.wall(*[(v[0], -v[1]) for v in q], y - SUNK, y + roof, color=brick, mat=BRICK)
        # A pale band at every floor, and piers that carry the crown
        for j in range(11):
            h = floor0 + storey * j
            for s0, s1, d in ((0, c0, 0), (c1, L, 0)):
                fr.box(b, s0, s1, h - 0.14, h + 0.12, d, d + 0.07, color=pale, mat=CONCRETE)
        for s in (0.0, c0 / 2, c0, c1, (c1 + L) / 2, L):
            fr.box(b, max(0, s - 0.3), min(L, s + 0.3), -SUNK, roof, 0, 0.18, color=brick, mat=BRICK)
    # The crown, piece by piece: stretches of the walls with the heights and the overhang of the lidar
    P = lambda fr, s0, s1, d=0.0, wrap=1.8: [fr.plan(s, o) + bl.origin for s, o in ((s0, d - wrap), (s0, d), (s1, d), (s1, d - wrap))]
    n = len(fronts)
    for k, fr in enumerate(fronts):
        L = fr.length
        mid = L / 2
        if L > 30:
            for s in (-1, 1):
                a, c = sorted((mid + s * 5.2, mid + s * 13.0))
                cove(bl, P(fr, a, c, 0.0, 3.4), y + 31.0, y + 35.0, 2.0, body=0.35, base=0.1)
                a, c = sorted((mid + s * 13.3, mid + s * 27.2))
                cove(bl, P(fr, a, c), y + 30.6, y + 32.1, 1.3, base=0.1)
            cove(bl, P(fr, mid - 4.9, mid + 4.9, 1.2, 4.6), y + 31.0, y + 37.0, 2.6, body=0.45, base=0.1)
        else:
            cove(bl, P(fr, mid - 2.3, mid + 2.3, 0.6, 3.8), y + 31.0, y + 35.1, 1.5, body=0.62, base=0.1)
            cove(bl, P(fr, mid - 2.3, mid + 2.3, 0.6, 0.55), y + 28.0, y + 30.6, 0.8, base=0.05)
        # Each corner piece turns from this wall into the next
        g = fronts[(k + 1) % n]
        a = 7.6 if L > 30 else mid - 2.7
        c = 7.6 if g.length > 30 else g.length / 2 - 2.7
        cove(bl, [fr.plan(L - a) + bl.origin, fr.plan(L) + bl.origin, g.plan(c) + bl.origin], y + 30.6, y + 33.1, 1.5, base=0.1)
    # Lift house and vents
    u = (ring[1] - ring[0]) / np.linalg.norm(ring[1] - ring[0])
    v = np.array([-u[1], u[0]])
    mid = ring.mean(0) - bl.origin
    at = lambda a, c, h: (*(mid + u * a + v * c)[:1], y + h, -(mid + u * a + v * c)[1])
    yaw = float(np.arctan2(u[1], u[0]))
    b.box(at(0.4, 3.0, roof + 1.7), (8.2, 3.4, 4.4), yaw=yaw, color=pale, mat=MATTE)
    b.box(at(0.4, 3.0, roof + 3.45), (8.5, 0.12, 4.7), yaw=yaw, color=(150, 146, 138), mat=MATTE)
    for a in np.arange(-27.0, 30.0, 5.6):
        if abs(a) > 5:
            for c in (0.9, -2.2):
                f.box(at(a, c, roof + 0.45), (0.8, 0.9, 0.8), yaw=yaw, color=(168, 168, 164), mat=METAL)
    # Teal canopy where the cars stop, at the north-west corner
    e, n_ = np.array([1165.2, -704.2]) - bl.origin
    b.box((e, y + 3.25, -n_), (4.6, 0.4, 5.6), yaw=yaw, color=(46, 142, 134), mat=PAINT)
    for i in (-1.9, 1.9):
        for j in (-2.4, 2.4):
            q = np.array([e, n_]) + u * i + v * j
            f.lathe([(0.11, -1.0), (0.11, 3.1)], center=(q[0], y, -q[1]), sides=8, color=(200, 196, 186), mat=PAINT)
    bl.place("venson", "Dr. R. Q. Venson Center", "Eleven storeys of public housing flats, about 1971, that close the view down Beale Street. Named for the Beale Street dentist who founded the Cotton Makers' Jubilee.", top=33.0)


def build(bl):
    for part in (carpenter, venson):
        t = [sum(len(i) for i in b.i) for b in (bl.m, bl.f)]
        part(bl)
        u = [sum(len(i) for i in b.i) for b in (bl.m, bl.f)]
        print(f"  {part.__name__:<14} {u[0] - t[0]:>7} main {u[1] - t[1]:>7} fine")
