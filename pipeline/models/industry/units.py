"""Models that are drawn many times by src/world/Industry.ts: the cranes of the container yard, containers, chassis, water
towers.

A model faces -Z, stands on y = 0 and is turned to its place in the browser. Containers and chassis take their paint from the
instance: material CORRUGATED with 1024 added to uv.y is multiplied by it in solid.frag.glsl.

The cranes were measured in the aerial picture of June 2025 (0.3 m) and the laser survey of 2017: +X points across the tracks
to the south-west, the middle of the crane lies half way between its two rails.
"""
import numpy as np

from mesh_format import CORRUGATED, GLASS, LAMP, METAL, PAINT, RUBBER, WITH_LAMPS, MeshBuilder
from shapes import bars, boxes, quads, shell, tubes

SALMON = (166, 122, 102)     # girders and legs: a sun-bleached orange, little brighter than the ground in the picture
SALMON_ = (152, 102, 86)     # trolley and machine houses, a little redder
GREY = (128, 132, 134)
DARK = (46, 46, 46)
GRATE = (118, 120, 118)
RAIL = (182, 156, 74)

# Half the distance between the two rails, ends of the girders from the middle, metres
BIG = dict(half=21.2, ends=(-40.8, 38.6), house=(-5.4, 1.6), long=(2.4, 15.4), reel=1)
SMALL = dict(half=15.3, ends=(-31.8, 18.6), house=(-4.6, 2.4), long=(3.2, 14.6), reel=1)
GIRDER = 10.25               # girders stand this far from the middle, so that a 53-foot box passes between the legs
TOP = 21.3                   # top of the girders above the ground
DECK = 22.5                  # floor of the trolley


def A(*rows):
    return np.array(rows, float)


def taper(b, foot, top, s0, s1, **k):
    """An upright leg from foot to top whose section changes from s0 to s1 (along x, along z)."""
    f, t = np.asarray(foot, float), np.asarray(top, float)
    c = A((-1, 1), (1, 1), (1, -1), (-1, -1)) / 2
    lo = np.stack([f[0] + c[:, 0] * s0[0], np.full(4, f[1]), f[2] + c[:, 1] * s0[1]], 1)
    hi = np.stack([t[0] + c[:, 0] * s1[0], np.full(4, t[1]), t[2] + c[:, 1] * s1[1]], 1)
    return quads(b, [[lo[i], lo[(i + 1) % 4], hi[(i + 1) % 4], hi[i]] for i in range(4)], **k)


def railing(b, pts, h=1.05, post=2.6, color=RAIL):
    """Handrail along points: posts and two bars."""
    p = np.asarray(pts, float)
    for a, c in zip(p, p[1:]):
        n = max(1, int(np.linalg.norm(c - a) / post))
        q = a + (c - a) * np.linspace(0, 1, n + 1)[:, None]
        up = A((0, h, 0))
        bars(b, q, q + up, 0.06, color=color)
        bars(b, A(a, a) + up * A((1,), (0.52,)), A(c, c) + up * A((1,), (0.52,)), 0.05, color=color)


def flights(b, x, z, y0, y1, side, run=3.6, w=0.9):
    """Zigzag stairs beside a leg, climbing along z."""
    n = int(round((y1 - y0) / 2.9))
    dy = (y1 - y0) / n
    for i in range(n):
        s = 1 if i % 2 else -1
        a, c = np.array([x + side * (0.5 if i % 2 else 1.5), y0 + i * dy, z - s * run / 2]), np.array([x + side * (0.5 if i % 2 else 1.5), y0 + (i + 1) * dy, z + s * run / 2])
        o = np.array([w / 2, 0, 0])
        quads(b, [[a - o, a + o, c + o, c - o] if s < 0 else [a + o, a - o, c - o, c + o]], color=GRATE, both=True)
        bars(b, [a - o, a + o], [c - o, c + o], 0.05, 0.26, color=GREY)
        bars(b, [a - o + (0, 1, 0), a + o + (0, 1, 0)], [c - o + (0, 1, 0), c + o + (0, 1, 0)], 0.05, color=RAIL)
        boxes(b, (x + side, c[1] - 0.04, c[2] + s * 0.55), (2.1, 0.08, 1.1), color=GRATE, floor=True)
    for dx in (0, 2.05):
        for dz in (-run / 2 - 1.1, run / 2 + 1.1):
            bars(b, [(x + side * dx, y0 - 0.6, z + dz)], [(x + side * dx, y1 + 1, z + dz)], 0.12, color=GREY)


def crane(name, half, ends, house, long, reel):
    """A wide-span gantry crane: two box girders on four legs, open at both ends of the span, with a house of switchgear."""
    b = MeshBuilder(name)
    x0, x1 = ends
    mid, L = (x0 + x1) / 2, x1 - x0
    for s in (-1, 1):
        z = s * GIRDER
        boxes(b, (mid, TOP - 1.35, z), (L, 2.7, 1.5), color=SALMON, floor=True, ao=0.96)
        boxes(b, A((mid, TOP - 0.06, z)), (L + 0.1, 0.12, 1.86), color=tuple(v * 0.92 for v in SALMON), floor=True)
        boxes(b, A((mid, TOP - 2.62, z)), (L + 0.1, 0.12, 1.86), color=tuple(v * 0.9 for v in SALMON), floor=True)
        # Seams where the girder was joined, ribs under the walkway.
        x = np.arange(x0 + 3.2, x1, 6.4)
        boxes(b, np.stack([x, np.full_like(x, TOP - 1.35), np.full_like(x, z)], 1), (0.12, 2.5, 1.66), color=tuple(v * 0.86 for v in SALMON))
        bars(b, [(x0 + 0.4, TOP + 0.09, z)], [(x1 - 0.4, TOP + 0.09, z)], 0.1, 0.16, color=(92, 88, 84), mat=METAL)
        w = z + s * 1.3
        boxes(b, (mid, TOP - 1.0, w), (L - 0.6, 0.07, 1.0), color=GRATE, floor=True)
        bars(b, np.stack([x, np.full_like(x, TOP - 1.1), np.full_like(x, z + s * 0.75)], 1), np.stack([x, np.full_like(x, TOP - 1.1), np.full_like(x, w + s * 0.5)], 1), 0.1, 0.14, color=SALMON)
        railing(b, [(x0 + 0.4, TOP - 0.96, w + s * 0.48), (x1 - 0.4, TOP - 0.96, w + s * 0.48)])
    # The tray that carries power and signals to the trolley.
    boxes(b, (mid, TOP - 0.5, -GIRDER + 1.25), (L - 4, 0.42, 0.62), color=(96, 104, 112), floor=True)
    x = np.arange(x0 + 2, x1 - 1, 1.9)
    boxes(b, np.stack([x, np.full_like(x, TOP - 0.24), np.full_like(x, -GIRDER + 1.25)], 1), (0.9, 0.2, 0.5), color=DARK)
    for x in (x0 + 0.6, x1 - 0.6):  # ties that close the frame at both ends
        boxes(b, (x, TOP - 1.5, 0), (1.1, 1.7, 2 * GIRDER - 1.4), color=SALMON, floor=True)
        railing(b, [(x, TOP - 0.62, -GIRDER + 0.8), (x, TOP - 0.62, GIRDER - 0.8)])
    for s in (-1, 1):
        x = s * half
        stiff = s < 0
        for t in (-1, 1):
            taper(b, (x, 3.1, t * GIRDER), (x, TOP - 2.6, t * GIRDER), (1.15, 1.3), (2.7 if stiff else 1.3, 1.5), color=SALMON)
            boxes(b, (x, TOP - 3.1, t * GIRDER), (3.1 if stiff else 1.7, 0.9, 1.7), color=tuple(v * 0.93 for v in SALMON))
            taper(b, (x, 3.05, t * (GIRDER - 1.9)), (x, 6.4, t * (GIRDER - 0.75)), (0.9, 0.5), (0.9, 0.3), color=SALMON)  # gusset
            # Two bogies of two wheels at each corner, buffers and rail clamps.
            for k in (-1.5, 1.5):
                q = t * (GIRDER + 0.4) + k
                boxes(b, (x, 1.35, q), (0.8, 0.8, 2.3), color=SALMON_)
                tubes(b, [(x - 0.12, 0.52, q - 0.75), (x - 0.12, 0.52, q + 0.75)], [(x + 0.12, 0.52, q - 0.75), (x + 0.12, 0.52, q + 0.75)], 0.42, sides=12, color=(80, 76, 72), mat=METAL)
                boxes(b, (x, 0.62, q), (0.62, 0.5, 2.1), color=(120, 78, 58))
                boxes(b, (x + s * 0.75, 1.3, q + 0.5), (0.7, 0.6, 0.6), color=(70, 92, 116))  # motor
            boxes(b, (x, 1.1, t * (GIRDER + 3.35)), (0.4, 0.4, 0.8), color=(178, 146, 60))
        boxes(b, (x, 2.5, 0), (1.05, 1.3, 2 * GIRDER + 3.4), color=SALMON, floor=True)
        boxes(b, (x, 3.2, 0), (1.35, 0.1, 2 * GIRDER + 3.4), color=tuple(v * 0.92 for v in SALMON))
        railing(b, [(x + s * 0.6, 3.25, -GIRDER + 1.2), (x + s * 0.6, 3.25, GIRDER - 1.2)])
    # Switchgear houses on the outer side of one girder, on brackets.
    z = -GIRDER - 2.15
    for (p, q), h, w, c in ((house, 3.3, 2.7, (190, 122, 96)), (long, 2.7, 2.1, SALMON_)):
        boxes(b, ((p + q) / 2, TOP - 2.2 + h / 2, z - (w - 2.1) / 2), (q - p, h, w), color=c, floor=True, mat=CORRUGATED)
        boxes(b, ((p + q) / 2, TOP - 2.2 + h + 0.06, z - (w - 2.1) / 2), (q - p + 0.3, 0.12, w + 0.3), color=(170, 168, 160))
        for x in np.arange(p + 1.2, q - 0.4, 2.6):
            boxes(b, (x, TOP - 2.2 + h / 2 - 0.2, z - w + 1.05 - (0.02 if w > 2.5 else 0)), (0.95, 2.0, 0.08), color=(96, 96, 94))
        n = int((q - p) / 3.4) + 1
        x = np.linspace(p + 0.8, q - 0.8, n)
        boxes(b, np.stack([x, np.full(n, TOP - 2.2 + h + 0.55), np.full(n, z)], 1), (1.1, 0.9, 1.0), color=(188, 188, 182))
    flights(b, half + 0.9, -GIRDER - 2.6, 0.6, TOP - 1.0, 1)
    # Drum that pays out the supply cable as the crane travels: this crane runs on mains power.
    x, y, z = -half - 1.15, 3.6, 3.2
    a = np.linspace(0, 2 * np.pi, 25)
    ring = np.stack([np.full(25, x), y + 2.35 * np.sin(a), z + 2.35 * np.cos(a)], 1)
    for dx in (-0.28, 0.28):
        bars(b, ring[:-1] + (dx, 0, 0), ring[1:] + (dx, 0, 0), 0.08, 0.16, up=(1, 0, 0), color=(172, 168, 158))
        k = np.arange(0, 24, 3)
        bars(b, np.tile([(x + dx, y, z)], (len(k), 1)), ring[k] + (dx, 0, 0), 0.07, color=(150, 148, 140))
    tubes(b, [(x - 0.25, y, z)], [(x + 0.25, y, z)], 1.75, sides=20, color=(30, 30, 30), mat=RUBBER)
    tubes(b, [(x - 0.4, y, z)], [(-half, y, z)], 0.3, sides=8, color=GREY, mat=PAINT)
    for s in (-1, 1):
        n = 5 if half > 18 else 4
        x = np.linspace(x0 + 3.5, x1 - 3.5, n)
        M = np.stack([x, np.full(n, TOP - 2.95), np.full(n, s * GIRDER)], 1)
        boxes(b, M, (0.7, 0.3, 0.55), color=(70, 72, 74))
        h = A((0.3, 0, 0.22))[0]
        q = M - (0, 0.17, 0)
        quads(b, np.stack([q + h * (-1, 0, -1), q + h * (1, 0, -1), q + h * (1, 0, 1), q + h * (-1, 0, 1)], 1), color=(235, 238, 240), mat=LAMP, light=3.0, prog=WITH_LAMPS)
    return b


def trolley():
    """Runs on the girders with the hoist: a wide beam over both, an eight-sided deck with the machinery, the cab below."""
    b = MeshBuilder("crane.trolley")
    for s in (-1, 1):
        z = s * GIRDER
        boxes(b, (0, TOP + 0.75, z), (7.2, 0.9, 0.8), color=SALMON_, floor=True)
        tubes(b, [(-2.9, TOP + 0.5, z - 0.1), (2.9, TOP + 0.5, z - 0.1), (-1.7, TOP + 0.5, z - 0.1), (1.7, TOP + 0.5, z - 0.1)],
              [(-2.9, TOP + 0.5, z + 0.1), (2.9, TOP + 0.5, z + 0.1), (-1.7, TOP + 0.5, z + 0.1), (1.7, TOP + 0.5, z + 0.1)], 0.34, sides=10, color=(80, 76, 72), mat=METAL)
        railing(b, [(-3.4, TOP + 1.2, z + s * 0.5), (3.4, TOP + 1.2, z + s * 0.5)])
    boxes(b, A((0, DECK - 0.35, 0)), (2.2, 1.5, 2 * GIRDER + 1.2), color=SALMON_, floor=True)
    x, z = 3.3, 4.8
    ring = A((-x, z - 1.6), (-x + 1.6, z), (x - 1.6, z), (x, z - 1.6), (x, -z + 1.6), (x - 1.6, -z), (-x + 1.6, -z), (-x, -z + 1.6))
    lo, hi = (np.stack([ring[:, 0], np.full(8, y), ring[:, 1]], 1) for y in (DECK - 0.7, DECK + 0.1))
    for i in range(8):
        quads(b, [[lo[i], lo[(i + 1) % 8], hi[(i + 1) % 8], hi[i]]], color=SALMON_)
    for i in range(1, 7):
        b.add(hi[[0, i, i + 1]], np.tile([0, 1, 0], (3, 1)), [(0, 1, 2)], color=(150, 128, 112), mat=PAINT)
        b.add(lo[[0, i + 1, i]], np.tile([0, -1, 0], (3, 1)), [(0, 1, 2)], color=(96, 80, 70), mat=PAINT)
    railing(b, np.r_[hi, hi[:1]])
    boxes(b, (0.2, DECK + 1.55, 0.6), (4.2, 2.9, 5.2), color=(192, 134, 106), mat=CORRUGATED)
    boxes(b, (0.2, DECK + 3.05, 0.6), (4.5, 0.12, 5.5), color=(168, 166, 158))
    boxes(b, A((1.4, DECK + 3.5, 2.0), (-1.0, DECK + 3.45, -0.4)), (1.2, 0.8, 1.4), color=(184, 184, 178))
    tubes(b, [(-2.1, DECK + 0.85, -3.6)], [(2.1, DECK + 0.85, -3.6)], 0.55, sides=12, color=(104, 104, 100), mat=METAL)
    boxes(b, A((-2.4, DECK + 0.7, -3.6), (2.4, DECK + 0.7, -3.6)), (0.5, 1.2, 1.2), color=(74, 96, 120))
    # The driver's cab hangs beside the load and looks down on it.
    boxes(b, (-4.6, DECK - 2.05, 0), (2.5, 0.35, 2.0), color=SALMON_, floor=True)
    boxes(b, (-4.6, DECK - 3.3, 0), (2.3, 2.2, 1.8), color=(28, 34, 38), mat=GLASS, floor=True)
    for dx in (-1.15, 1.15):
        for dz in (-0.9, 0.9):
            bars(b, [(-4.6 + dx, DECK - 4.45, dz)], [(-4.6 + dx, DECK - 2.1, dz)], 0.12, color=(206, 204, 196))
    bars(b, A((-5.6, DECK - 2, -0.7), (-3.6, DECK - 2, -0.7), (-3.6, DECK - 2, 0.7), (-5.6, DECK - 2, 0.7)), A((-3.0, DECK - 0.6, -0.7), (-2.6, DECK - 0.6, -0.7), (-2.6, DECK - 0.6, 0.7), (-3.0, DECK - 0.6, 0.7)), 0.14, color=SALMON_)
    M = A((-2.6, DECK - 0.8, -4.0), (2.6, DECK - 0.8, -4.0), (-2.6, DECK - 0.8, 4.0), (2.6, DECK - 0.8, 4.0))
    boxes(b, M, (0.6, 0.3, 0.5), color=(70, 72, 74))
    h, q = A((0.26, 0, 0.2))[0], M - (0, 0.17, 0)
    quads(b, np.stack([q + h * (-1, 0, -1), q + h * (1, 0, -1), q + h * (1, 0, 1), q + h * (-1, 0, 1)], 1), color=(235, 238, 240), mat=LAMP, light=3.0, prog=WITH_LAMPS)
    return b


def spreader():
    """The frame that locks into the four corners of a box; 53-foot boxes are lifted at the places of the 40-foot corners.

    y = 0 is the roof of the box it holds."""
    b = MeshBuilder("crane.spreader")
    c = (184, 92, 46)
    boxes(b, A((-0.62, 0.42, 0), (0.62, 0.42, 0)), (0.36, 0.42, 12.0), color=c, floor=True)
    boxes(b, A((0, 0.36, -5.98), (0, 0.36, 5.98)), (2.44, 0.4, 0.42), color=c, floor=True)
    boxes(b, (0, 0.5, 0), (2.0, 0.55, 3.8), color=tuple(v * 0.9 for v in c), floor=True)
    boxes(b, A((-1.13, 0.1, -5.98), (1.13, 0.1, -5.98), (-1.13, 0.1, 5.98), (1.13, 0.1, 5.98)), (0.18, 0.24, 0.18), color=(140, 136, 128), mat=METAL)
    boxes(b, (0, 1.05, 0), (1.5, 0.7, 3.0), color=(172, 140, 62), floor=True)
    boxes(b, (0.2, 0.95, 2.4), (0.9, 0.5, 1.0), color=(70, 92, 116))
    tubes(b, A((-0.95, 1.45, -1.2), (-0.95, 1.45, 1.2), (0.95, 1.45, -1.2), (0.95, 1.45, 1.2)), A((-0.78, 1.45, -1.2), (-0.78, 1.45, 1.2), (0.78, 1.45, -1.2), (0.78, 1.45, 1.2)), 0.34, sides=12, color=(96, 94, 90), mat=METAL)
    return b


def ropes():
    """Two metres of the eight hoisting ropes, hung one below the other for any length."""
    b = MeshBuilder("crane.ropes")
    P = [(x + dx, 0, z) for x in (-0.86, 0.86) for z in (-1.2, 1.2) for dx in (-0.3, 0.3)]
    q = np.array(P, float)
    bars(b, q, q + (0, 2.0, 0), 0.05, color=(60, 60, 58), mat=METAL)
    return b


# Parts in the paint of the instance --------------------------------------------------------------------------------------
def tinted(b, Q, ribs, shade=1.0, ao=1.0):
    """Plates in the paint of the instance; ribs: 0 smooth, 1 corrugated along the first edge of the plate."""
    n = len(b.uv)
    v = int(255 * shade)
    quads(b, Q, color=(v, v, v), mat=CORRUGATED, ao=ao)
    for u in b.uv[n:]:
        u[:, 1] += 1025.0
        if not ribs:
            u[:, 0] = 0.14


def sides(L, W, y0, y1):
    """The five faces of a box as (corner, along, up) seen from outside: left, right, front, doors, roof."""
    x, z = W / 2, L / 2
    return [((-x, y0, -z), (0, 0, L), (0, y1 - y0, 0)), ((x, y0, z), (0, 0, -L), (0, y1 - y0, 0)), ((x, y0, -z), (-W, 0, 0), (0, y1 - y0, 0)),
            ((-x, y0, z), (W, 0, 0), (0, y1 - y0, 0)), ((x, y1, z), (0, 0, -L), (-W, 0, 0))]


def plate(face, u0, u1, v0, v1, sink=0.0):
    o, u, v = (np.asarray(q, float) for q in face)
    n = np.cross(u, v)
    n /= np.linalg.norm(n)
    k, m = u / np.linalg.norm(u), v / np.linalg.norm(v)
    o = o - n * sink
    return [o + k * u0 + m * v0, o + k * u1 + m * v0, o + k * u1 + m * v1, o + k * u0 + m * v1]


def container(name, L, W, far=False, H=2.9):
    """A steel box: frame, corrugated walls set back by four centimetres, door leaves with their locking bars."""
    b = MeshBuilder(name)
    F = sides(L, W, 0.0, H)
    size = [(L, H), (L, H), (W, H), (W, H), (L, W)]
    if far:
        for i, (f, (u, v)) in enumerate(zip(F, size)):
            tinted(b, [plate(f, 0, u, 0, v)], 0, 0.93 if i < 4 else 0.97, ao=np.array([0.55, 0.55, 1, 1]) if i < 4 else 1.0)
        return b
    e = 0.13
    for i, (f, (u, v)) in enumerate(zip(F, size)):
        dim = np.array([0.55, 0.55, 1, 1]) if i < 4 else 1.0
        tinted(b, [plate(f, e, u - e, e, v - e, 0.045)], i != 3, 0.95, ao=dim)
        frame = [plate(f, 0, u, 0, e), plate(f, 0, u, v - e, v), plate(f, 0, e, e, v - e), plate(f, u - e, u, e, v - e)]
        tinted(b, frame, 0, 0.9, ao=0.9)
        inner = [[plate(f, e, u - e, v - e, v - e)[0], plate(f, e, u - e, v - e, v - e)[1], plate(f, e, u - e, v - e, v - e, 0.045)[1], plate(f, e, u - e, v - e, v - e, 0.045)[0]]]
        if i < 4:
            quads(b, [inner[0][::-1]], color=(40, 38, 36), mat=PAINT)
    f = F[3]
    c = (150, 150, 146)
    quads(b, [plate(f, x - 0.025, x + 0.025, 0.1, H - 0.1, -0.05) for x in (W * 0.16, W * 0.38, W * 0.62, W * 0.84)], color=c, mat=METAL)
    quads(b, [plate(f, W / 2 - 0.02, W / 2 + 0.02, 0.1, H - 0.1, 0.02)], color=(34, 32, 30))
    quads(b, [plate(f, x - 0.02, x + 0.42, 1.18, 1.24, -0.06) for x in (W * 0.16, W * 0.62)], color=c, mat=METAL)
    white = (214, 214, 208)  # owner's code, size code and weights stand where the rules want them
    quads(b, [plate(f, W * 0.60, W * 0.93, H - 0.46, H - 0.35, -0.004), plate(f, W * 0.60, W * 0.76, H - 0.64, H - 0.54, -0.004), plate(f, W * 0.56, W * 0.93, 1.45, 2.05, 0.028)], color=white)
    for f in F[:2]:
        quads(b, [plate(f, L - 1.75, L - 0.5, H - 0.47, H - 0.35, 0.03), plate(f, L - 1.0, L - 0.5, H - 0.66, H - 0.55, 0.03)], color=white)
    f = F[4]
    quads(b, [plate(f, L - 2.2, L - 0.8, W * 0.35, W * 0.5, 0.03)], color=white)
    boxes(b, [(x * (W / 2 - 0.09), y, z * (min(L, 12.19) / 2 - 0.09)) for x in (-1, 1) for y in (0.06, H - 0.05) for z in (-1, 1)], (0.2, 0.13, 0.2), color=(66, 62, 58))
    return b


def chassis(name, L, far=False):
    """The bare frame a box rides on, with its tandem axle at the rear and the landing gear let down."""
    b = MeshBuilder(name)
    if far:
        # Two beams with a gap look like one that is a little darker. The cross pieces at both ends carry the corners of a box.
        for at, long_, wide, y0, k in ((0, L, 1.18, 0.86, 0.72), (-L / 2 + 0.14, 0.28, 2.44, 0.96, 0.95), (L / 2 - 0.14, 0.28, 2.44, 0.96, 0.95)):
            for f in sides(long_, wide, y0, 1.17):
                o, u, v = f
                tinted(b, [plate(((o[0], o[1], o[2] + at), u, v), 0, np.linalg.norm(u), 0, np.linalg.norm(v))], 0, k)
        boxes(b, (0, 0.48, L / 2 - 1.7), (2.4, 0.86, 2.1), color=(52, 50, 48), mat=RUBBER)
        return b
    z0, z1 = -L / 2, L / 2
    def bar(x0, x1, y0, y1, a, c):
        for f in sides(c - a, x1 - x0, y0, y1):
            o, u, v = f
            tinted(b, [plate(((o[0] + (x0 + x1) / 2, o[1], o[2] + (a + c) / 2), u, v), 0, np.linalg.norm(u), 0, np.linalg.norm(v))], 0)
    for s in (-1, 1):
        bar(s * 0.5 - 0.09, s * 0.5 + 0.09, 0.78, 1.14, z0 + 2.4, z1)
        bar(s * 0.5 - 0.09, s * 0.5 + 0.09, 0.98, 1.2, z0, z0 + 2.6)
        bars(b, [(s * 0.62, 0.12, z0 + 2.9)], [(s * 0.62, 0.95, z0 + 2.9)], 0.16, color=(96, 92, 86))
        boxes(b, (s * 0.62, 0.06, z0 + 2.9), (0.34, 0.08, 0.3), color=(80, 78, 74))
    for z in (z0 + 0.12, z1 - 0.12, *((-5.98, 5.98) if L > 14 else ())):
        bar(-1.22, 1.22, 0.96, 1.18, z - 0.12, z + 0.12)
    for z in np.linspace(z0 + 3.6, z1 - 3.4, 4):
        bar(-0.45, 0.45, 0.86, 1.0, z - 0.06, z + 0.06)
    for z in (z1 - 2.3, z1 - 1.05):
        bars(b, [(-0.7, 0.52, z)], [(0.7, 0.52, z)], 0.14, color=(60, 58, 56))
        t = np.linspace(0, 2 * np.pi, 11)[:-1]
        for s in (-1, 1):  # twin tyres
            tubes(b, [(s * 0.63, 0.51, z)], [(s * 1.22, 0.51, z)], 0.51, sides=10, color=(34, 34, 34), mat=RUBBER)
            rim = np.stack([np.full(10, s * 1.22), 0.51 + 0.51 * np.sin(t), z + 0.51 * np.cos(t)], 1)
            b.add(rim, np.tile([s, 0, 0], (10, 1)), [(0, i, i + 1) if s < 0 else (0, i + 1, i) for i in range(1, 9)], color=(44, 44, 44), mat=RUBBER)
    boxes(b, (0, 0.62, z1 - 0.06), (2.3, 0.14, 0.1), color=(118, 40, 34))
    return b


# Water towers ------------------------------------------------------------------------------------------------------------
def tank_shell(b, r, y0, y1, bottom, roof, sides_=24, **k):
    """A tank with a bowl below and a dome above, as (radius, height) through both curves."""
    a = np.linspace(0, np.pi / 2, 6)
    low = [(max(r * np.sin(t), 0.02), y0 - bottom * np.cos(t)) for t in a]
    top = [(max(r * np.cos(t), 0.02), y1 + roof * np.sin(t)) for t in a]
    return shell(b, (0, 0, 0), low + top, sides_, stain=0.03, **k)


def paint_by_instance(b, first):
    """Turns everything added since into the paint of the instance."""
    for k in range(first, len(b.c)):
        b.c[k] = b.c[k].copy()
        b.c[k][:, :3] = np.clip(b.c[k][:, :3], 0, 255)
        b.c[k][:, 3] = CORRUGATED
        b.uv[k] = np.stack([np.full(len(b.uv[k]), 0.14), np.full(len(b.uv[k]), 1025.0)], 1)


def balcony(b, r, y, n=20, w=0.9, color=(222, 222, 222)):
    a = np.linspace(0, 2 * np.pi, n + 1)
    p, q = (np.stack([k * np.cos(a), np.full(n + 1, y), k * np.sin(a)], 1) for k in (r, r + w))
    quads(b, np.stack([p[1:], p[:-1], q[:-1], q[1:]], 1), color=color, both=True)
    bars(b, q[:-1] + (0, 1.05, 0), q[1:] + (0, 1.05, 0), 0.07, color=color)
    bars(b, q[:-1] + (0, 0.55, 0), q[1:] + (0, 0.55, 0), 0.05, color=color)
    bars(b, q[:-1], q[:-1] + (0, 1.05, 0), 0.06, color=color)


def tower_legs():
    """The tank on many legs that stands in most towns round Memphis: 45 m, six legs, a riser in the middle."""
    b = MeshBuilder("tower.legs")
    n = len(b.c)
    w = (255, 255, 255)
    tank_shell(b, 8.6, 37.2, 40.0, 4.6, 4.4, color=w)
    balcony(b, 8.6, 38.1)
    a = np.arange(6) * np.pi / 3 + 0.26
    foot, head = (np.stack([r * np.cos(a), np.full(6, y), r * np.sin(a)], 1) for r, y in ((11.4, 0.0), (8.35, 38.0)))
    tubes(b, foot, head, 0.42, sides=8, color=(248, 248, 248))
    shell(b, (0, 0, 0), [(1.15, 0), (0.95, 1.2), (0.95, 31.6), (1.7, 33.2)], 12, color=(240, 240, 240))
    rows = [foot + (head - foot) * t for t in (0.02, 0.35, 0.68, 0.98)]
    for p in rows[1:3]:
        bars(b, p, np.roll(p, -1, 0), 0.34, color=(238, 238, 238))
        bars(b, p[::2], np.tile([(0, p[0, 1], 0)], (3, 1)), 0.1, color=(230, 230, 230))
    for p, q in zip(rows, rows[1:]):
        bars(b, p, np.roll(q, -1, 0), 0.09, color=(232, 232, 232))
        bars(b, np.roll(p, -1, 0), q, 0.09, color=(232, 232, 232))
    tubes(b, [(0, 44.2, 0)], [(0, 45.2, 0)], 0.45, sides=8, color=(230, 230, 230))
    tubes(b, [(8.7, 38, 0.4), (8.7, 38, -0.4)], [(8.7, 41.0, 0.4), (8.7, 41.0, -0.4)], 0.05, sides=4, color=(200, 200, 200))
    paint_by_instance(b, n)
    boxes(b, [(p[0], 0.25, p[2]) for p in foot], (1.6, 0.6, 1.6), color=(150, 146, 138), mat=11)
    return b


def tower_old():
    """The older kind of a factory or small town: a drum with a round bottom and a pointed roof on four thin legs, 39 m."""
    b = MeshBuilder("tower.old")
    n = len(b.c)
    w = (255, 255, 255)
    a = np.linspace(0, np.pi / 2, 6)
    shell(b, (0, 0, 0), [(max(4.6 * np.sin(t), 0.02), 30.6 - 3.4 * np.cos(t)) for t in a] + [(4.6, 35.4), (5.0, 35.3), (0.35, 38.6), (0.3, 39.2), (0.02, 39.4)], 20, color=w, stain=0.05)
    balcony(b, 4.6, 30.7, 16, 0.75)
    foot, head = (A(*[(sx * r, y, sz * r) for sx, sz in ((1, 1), (1, -1), (-1, -1), (-1, 1))]) for r, y in ((4.9, 0.0), (3.25, 31.4)))
    bars(b, foot, head, 0.36, color=(244, 244, 244))
    shell(b, (0, 0, 0), [(0.5, 0), (0.42, 1), (0.42, 27.4)], 10, color=(238, 238, 238))
    rows = [foot + (head - foot) * t for t in (0.02, 0.26, 0.51, 0.76, 0.97)]
    for p in rows[1:4]:
        bars(b, p, np.roll(p, -1, 0), 0.2, color=(236, 236, 236))
    for p, q in zip(rows, rows[1:]):
        bars(b, p, np.roll(q, -1, 0), 0.07, color=(230, 230, 230))
        bars(b, np.roll(p, -1, 0), q, 0.07, color=(230, 230, 230))
    paint_by_instance(b, n)
    boxes(b, [(p[0], 0.25, p[2]) for p in foot], (1.3, 0.6, 1.3), color=(150, 146, 138), mat=11)
    return b


def tower_stem():
    """A flattened ball on a slender stem that widens to a bell at the ground, 43 m."""
    b = MeshBuilder("tower.stem")
    n = len(b.c)
    a = np.linspace(-1.18, np.pi / 2, 13)
    ball = [(max(8.4 * np.cos(t), 0.02), 37.0 + (5.0 if t < 0 else 6.0) * np.sin(t)) for t in a]
    stem = [(4.3, 0.0), (3.6, 1.6), (2.7, 4.2), (2.05, 7.6), (1.8, 12.0), (1.75, 25.5), (2.1, 29.4), (ball[0][0], ball[0][1])]
    shell(b, (0, 0, 0), stem + ball[1:], 28, color=(255, 255, 255), stain=0.03)
    tubes(b, [(0, 42.8, 0)], [(0, 43.7, 0)], 0.5, sides=8, color=(230, 230, 230))
    a = np.linspace(0, 2 * np.pi, 13)
    q = np.stack([1.5 * np.cos(a), np.full(13, 42.9), 1.5 * np.sin(a)], 1)
    bars(b, q[:-1] + (0, 1, 0), q[1:] + (0, 1, 0), 0.06, color=(224, 224, 224))
    bars(b, q[:-1], q[:-1] + (0, 1, 0), 0.06, color=(224, 224, 224))
    boxes(b, (3.55, 1.1, 0), (0.7, 2.2, 1.0), color=(150, 150, 150))
    paint_by_instance(b, n)
    return b


def tower_wide():
    """A broad tank on a fluted column, the big modern kind, 44 m."""
    b = MeshBuilder("tower.wide")
    n = len(b.c)
    k = 24
    a = np.linspace(0, 2 * np.pi, 2 * k + 1)
    r = np.where(np.arange(2 * k + 1) % 2, 5.05, 5.45)
    y = np.array([0, 28.5])
    p = np.stack([np.stack([r * np.cos(a), np.full_like(a, v), r * np.sin(a)], 1) for v in y])
    quads(b, np.stack([p[0, 1:], p[0, :-1], p[1, :-1], p[1, 1:]], 1), color=(242, 242, 242))
    t = np.linspace(0, np.pi / 2, 7)
    shell(b, (0, 0, 0), [(5.5, 28.3), (8.4, 30.2), (11.0, 32.6), (11.9, 34.6), (12.0, 36.4), (12.0, 38.6)] + [(max(12.0 * np.cos(v), 0.02), 38.6 + 4.6 * np.sin(v)) for v in t[1:]], 40, color=(255, 255, 255), stain=0.03)
    tubes(b, [(0, 43.0, 0)], [(0, 43.9, 0)], 0.5, sides=8, color=(230, 230, 230))
    quads(b, [[(5.5, 0, 2.0), (5.5, 0, -2.0), (5.5, 4.4, -2.0), (5.5, 4.4, 2.0)]], color=(150, 150, 150))
    paint_by_instance(b, n)
    return b


def builders():
    return [crane("crane.big", **BIG), crane("crane.small", **SMALL), trolley(), spreader(), ropes(),
            container("box.40", 12.19, 2.44), container("box.53", 16.15, 2.59), container("box.40.far", 12.19, 2.44, True), container("box.53.far", 16.15, 2.59, True),
            chassis("chassis.40", 12.4), chassis("chassis.53", 16.1), chassis("chassis.far", 13.6, True), tower_legs(), tower_old(), tower_stem(), tower_wide()]
