"""Small parts that the machines, halls and yards share. Heights in metres, plans as (east, north)."""
import numpy as np
import shapely

from . import plan
from arch import ccw, up
from mesh_format import CORRUGATED, MATTE, PAINT, RUBBER

# Materials that only src/render/shaders/plant.frag.glsl knows; all of them read uv in metres.
MEMBRANE, PANEL, TILTUP, RIBBED, SOLAR, GALV, COIL, LOUVRE, FABRIC, WORN, CABINET, TINTED, FANTOP, CHILLER, FANDECK, SEAMED, WRAPPED, BOARDS = range(32, 50)

C = {k: tuple(v) for k, v in ((n, plan.colour(n)) for n in plan.materials())}
BLACK, DARK, STEEL, RUST = (22, 23, 25), (52, 55, 58), (150, 156, 158), (122, 96, 78)


def fillet(pts, r, steps=4):
    """Rounds the corners of a polyline in space, for pipes and ducts."""
    p = np.asarray(pts, float)
    out = [p[0]]
    for a, c, d in zip(p, p[1:], p[2:]):
        u, v = a - c, d - c
        lu, lv = np.linalg.norm(u), np.linalg.norm(v)
        k = min(r, lu * 0.48, lv * 0.48)
        s, e = c + u / lu * k, c + v / lv * k
        for t in np.linspace(0, 1, steps + 1):
            out.append((1 - t) ** 2 * s + 2 * t * (1 - t) * c + t * t * e)
    out.append(p[-1])
    keep = [out[0]]
    for q in out[1:]:
        if np.linalg.norm(q - keep[-1]) > 1e-3:
            keep.append(q)
    return np.array(keep)


def pipe(b, pts, r, sides=8, bend=None, steps=3, **kw):
    """Pipe with round elbows through points (x, y, z)."""
    return b.tube(fillet(pts, bend or r * 2.2, steps), r, sides=sides, **({"color": C["pipe_black"], "mat": PAINT} | kw))


def quad(b, a, c, y0, y1, out=0.0, **kw):
    """Upright panel in front of the wall from a to c, (x, z) points left to right from outside."""
    a, c = np.asarray(a, float), np.asarray(c, float)
    d = (c - a) / np.linalg.norm(c - a)
    n = np.array([-d[1], d[0]]) * out
    return b.wall(a + n, c + n, y0, y1, **kw)


def cowl(b, c, r, h, sides=20, throat=0.88, flare=1.06, color=None, mat=CORRUGATED, inside=(150, 146, 130), hub=True, disc=True, **kw):
    """Fan cylinder that narrows to a throat and flares again, open at the top; what the blades hide is a dark disc."""
    color = color or C["cowl_beige"]
    x, y, z = c
    b.lathe([(r, 0), (r * (throat + 0.06), h * 0.35), (r * (throat + 0.02), h * 0.6), (r * flare, h)], center=c, sides=sides, color=color, mat=mat, **kw)
    b.lathe([(r * flare, h), (r * (flare - 0.035), h)], center=c, sides=sides, color=color, mat=PAINT)
    b.lathe([(r * (flare - 0.035), h), (r * (throat - 0.02), h * 0.6), (r * (throat - 0.02), h * 0.42)], center=c, sides=sides, color=inside, mat=PAINT, ao=0.72)
    if disc:
        b.lathe([(r * (throat - 0.02), h * 0.42), (0.02, h * 0.42)], center=c, sides=sides, color=(30, 31, 32), mat=MATTE, ao=0.35)
    if hub:
        b.lathe([(r * 0.13, h * 0.42), (r * 0.13, h * 0.58), (0.01, h * 0.62)], center=c, sides=6, color=(70, 72, 72), mat=PAINT)
    return b


def xbrace(b, p, q, y0, y1, w=0.12, **kw):
    """Crossed diagonals between two columns at (east, north) p and q."""
    kw = {"color": C["steel_galv"], "mat": GALV} | kw
    b.beam(up(p, y0), up(q, y1), w, w, **kw)
    b.beam(up(p, y1), up(q, y0), w, w, **kw)
    return b


def ladder(b, p, out, y0, y1, cage=True, color=None):
    """Caged ladder standing at (east, north) p; out: unit vector away from the wall."""
    kw = {"color": color or C["steel_galv"], "mat": GALV}
    p, out = np.asarray(p, float), np.asarray(out, float)
    s = np.array([-out[1], out[0]])
    for k in (-0.23, 0.23):
        b.beam(up(p + s * k, y0), up(p + s * k, y1 + 1.0), 0.05, 0.05, up=(1, 0, 0.01), **kw)
    for y in np.arange(y0 + 0.3, y1 + 0.9, 0.6):
        b.beam(up(p - s * 0.23, y), up(p + s * 0.23, y), 0.03, 0.03, **kw)
    if cage:
        for y in np.arange(y0 + 2.4, y1 + 1.0, 1.2):
            ring = [p + s * 0.35 * np.cos(t) + out * (0.7 * np.sin(t)) for t in np.linspace(0, np.pi, 5)]
            for a, c in zip(ring, ring[1:]):
                b.beam(up(a, y), up(c, y), 0.05, 0.02, **kw)
        for t in np.linspace(0, np.pi, 5)[1:-1]:
            q = p + s * 0.35 * np.cos(t) + out * (0.7 * np.sin(t))
            b.beam(up(q, y0 + 2.4), up(q, y1 + 1.0), 0.04, 0.02, up=(1, 0, 0.01), **kw)
    return b


def rail(b, pts, h=1.07, post=2.4, color=None, mat=GALV):
    """Light handrail along [(east, north, height)...]: posts, top rail, knee rail."""
    kw = {"color": color or C["steel_galv"], "mat": mat}
    p = np.asarray(pts, float)
    for a, c in zip(p, p[1:]):
        L = np.linalg.norm(c - a)
        if L < 0.2:
            continue
        at = lambda s, y: ((a + (c - a) * s)[0], (a + (c - a) * s)[2] + y, -(a + (c - a) * s)[1])
        for y in (h, h * 0.52):
            b.beam(at(0, y), at(1, y), 0.05, 0.05, **kw)
        n = max(1, int(round(L / post)))
        for k in range(n + 1):
            b.beam(at(k / n, 0), at(k / n, h), 0.05, 0.05, up=(1, 0, 0.01), **kw)
    return b


def disc(b, x, y, z, r, face, sides=12, **kw):
    """Round plate square to the axle x, facing +x or -x."""
    ring = [(x, y + r * np.sin(t), z + r * np.cos(t)) for t in np.linspace(0, 2 * np.pi, sides + 1)[:-1]]
    return b.flat(ring, [tuple(range(sides - 1, -1, -1)) if face > 0 else tuple(range(sides))], **kw)


def wheels(b, z, half=1.15, r=0.5, w=0.55, sides=12):
    """One axle with twin tyres under a trailer: round shoulders, a pale rim with its hub sunk into the outer face."""
    for s in (-1, 1):
        x = lambda k: s * (half - w * (1 - k))
        b.tube([(x(0), r, z), (x(0.05), r, z), (x(0.93), r, z), (x(1), r, z)], [r * 0.93, r, r, r * 0.93], sides=sides, caps=False, color=(30, 30, 32), mat=RUBBER)
        disc(b, x(0), r, z, r * 0.93, -s, sides, color=(20, 20, 21), mat=RUBBER, ao=0.5)
        disc(b, x(1), r, z, r * 0.93, s, sides, color=(27, 27, 29), mat=RUBBER)
        disc(b, x(1) + s * 0.006, r, z, r * 0.56, s, 10, color=(150, 152, 153), mat=PAINT)
        disc(b, x(1) + s * 0.012, r, z, r * 0.40, s, 8, color=(74, 75, 77), mat=PAINT)
        b.tube([(x(1), r, z), (x(1) + s * 0.07, r, z)], r * 0.19, sides=6, color=(120, 121, 122), mat=PAINT)
    return b


def stairs(b, base, turn, y0, y1, w=1.0, run=4.2, color=None, posts=True):
    """Zig-zag stair tower with open flights. base: (east, north) of its middle, turn: degrees of its long axis from east.
    posts: True, False, or the colour of the four corner posts when it differs from the flights."""
    color = color or C["stair_yellow"]
    kw = {"color": color, "mat": PAINT}
    a = np.radians(turn)
    u, v = np.array([np.cos(a), np.sin(a)]), np.array([-np.sin(a), np.cos(a)])
    base = np.asarray(base, float)
    n = max(1, int(round((y1 - y0) / 3.0)))
    rise = (y1 - y0) / n
    for k in range(n):
        s = 1 if k % 2 == 0 else -1
        side = v * (w * 0.55 * s)
        p, q = base - u * run / 2 * s + side, base + u * run / 2 * s + side
        lo, hi = y0 + k * rise, y0 + (k + 1) * rise
        for e in (-w / 2, w / 2):
            b.beam(up(p + v * e, lo), up(q + v * e, hi), 0.06, 0.28, **kw)
            b.beam(up(p + v * e, lo + 1.0), up(q + v * e, hi + 1.0), 0.05, 0.05, **kw)
        steps = max(3, int(rise / 0.42))
        for t in range(1, steps):
            m = p + (q - p) * t / steps
            b.box(up(m, lo + rise * t / steps), (0.30, 0.04, w), yaw=-a, color=(96, 98, 98), mat=GALV, skip=("-x", "+x"))
        b.box(up(base + u * (run / 2 + 0.6) * s, hi - 0.05), (1.2, 0.08, w * 2.3), yaw=-a, color=(110, 112, 112), mat=GALV)
    if posts:
        frame = kw if posts is True else {"color": posts, "mat": PAINT}
        for i in (-1, 1):
            for j in (-1, 1):
                q = base + u * (run / 2 + 1.15) * i + v * w * 1.12 * j
                b.beam(up(q, y0), up(q, y1 + 1.1), 0.14, 0.14, up=(1, 0, 0.01), **frame)
        for k in range(n + 1):
            y = y0 + k * rise + 1.0
            for j in (-1, 1):
                b.beam(up(base - u * (run / 2 + 1.15) + v * w * 1.12 * j, y), up(base + u * (run / 2 + 1.15) + v * w * 1.12 * j, y), 0.05, 0.05, **kw)
    return b


def tank(b, c, d, h, y, roof=1.0, color=None, sides=32, mat=PANEL, fine=None):
    """Welded or bolted water tank with a low cone; ladder and rail go into `fine`."""
    color = color or C["tank_white"]
    r = d / 2
    b.lathe([(r, 0), (r, h)], center=up(c, y), sides=sides, color=color, mat=mat)
    b.lathe([(r + 0.08, h - 0.05), (r + 0.08, h + 0.12), (r * 0.12, h + roof), (0.01, h + roof)], center=up(c, y), sides=sides, color=color, mat=PAINT)
    if fine is not None:
        o = np.array([np.cos(0.6), np.sin(0.6)])
        ladder(fine, np.asarray(c) + o * (r + 0.12), o, y, y + h)
        fine.lathe([(0.35, 0), (0.35, 0.5), (0.5, 0.5), (0.5, 0.7), (0.01, 0.9)], center=up(c, y + h + roof), sides=8, color=STEEL, mat=GALV)
        fine.lathe([(0.45, 0.0), (0.45, 0.1)], center=(c[0] + r + 0.02, y + 1.0, -c[1]), sides=8, color=DARK, mat=PAINT)
    return b


def container(b, c, size, yaw, y, color, doors=True, mat=RIBBED):
    """Shipping container or box of that build: ribbed sides, flat roof."""
    L, W, H = size
    b.box((c[0], y + H / 2 + 0.1, -c[1]), (W, H, L), yaw=yaw, skip=("-y",), color=color, mat=mat, ao=lambda p: np.clip(0.55 + 0.45 * (p[:, 1] - y) / 1.2, 0, 1))
    return b


def chiller_shell(b, L, W, y0, y1):
    """Sides, ends and fan deck of an air-cooled chiller as five plain faces; the shader draws the V panels and the fans."""
    x, z = W / 2, L / 2
    for s in (-1, 1):
        b.add([(s * x, y0, s * z), (s * x, y0, -s * z), (s * x, y1, -s * z), (s * x, y1, s * z)], [(s, 0, 0)] * 4, [(0, 1, 2), (0, 2, 3)], uv=[(0, y0), (L, y0), (L, y1), (0, y1)], color=(255, 255, 255), mat=CHILLER)
        b.flat([(-s * x, y0, s * z), (s * x, y0, s * z), (s * x, y1, s * z), (-s * x, y1, s * z)], [(0, 1, 2, 3)], color=(255, 255, 255), mat=TINTED, ao=0.9)
    b.add([(-x, y1, z), (x, y1, z), (x, y1, -z), (-x, y1, -z)], [(0, 1, 0)] * 4, [(0, 1, 2), (0, 2, 3)], uv=[(0, 0), (8, 0), (8, 51.7), (0, 51.7)], color=(255, 255, 255), mat=FANDECK)
    return b


def polygon(rings, holes=()):
    g = shapely.union_all([shapely.Polygon(r).buffer(0) for r in rings])
    return g.difference(shapely.union_all([shapely.Polygon(h).buffer(0) for h in holes])) if len(holes) else g


def deck(b, ring, y, turn=0.0, origin=(0.0, 0.0), **kw):
    """Level surface whose uv runs along axes turned by `turn` degrees (counter-clockwise from east) from `origin`."""
    import mapbox_earcut as earcut

    g = ring if hasattr(ring, "exterior") else shapely.Polygon(ccw(ring))
    g = shapely.geometry.polygon.orient(g)
    rings = [np.asarray(r.coords)[:-1, :2] for r in [g.exterior, *g.interiors]]
    flat = np.concatenate(rings)
    t = earcut.triangulate_float64(flat, np.cumsum([len(r) for r in rings]).astype(np.uint32)).reshape(-1, 3)
    e1, e2 = flat[t[:, 1]] - flat[t[:, 0]], flat[t[:, 2]] - flat[t[:, 0]]
    cw = e1[:, 0] * e2[:, 1] - e1[:, 1] * e2[:, 0] < 0
    t = np.where(cw[:, None], t[:, ::-1], t)
    a = np.radians(turn)
    q = flat - np.asarray(origin, float)
    uv = np.stack([q[:, 0] * np.cos(a) + q[:, 1] * np.sin(a), -q[:, 0] * np.sin(a) + q[:, 1] * np.cos(a)], 1)
    return b.add(np.stack([flat[:, 0], np.full(len(flat), y), -flat[:, 1]], 1), np.tile([0, 1.0, 0], (len(flat), 1)), t, uv=uv - np.minimum(uv.min(0), 0), **kw)


def grid_points(a, c, step):
    """Points from a to c, both included, about `step` apart."""
    a, c = np.asarray(a, float), np.asarray(c, float)
    n = max(1, int(round(np.linalg.norm(c - a) / step)))
    return [a + (c - a) * k / n for k in range(n + 1)]


__all__ = [n for n, v in list(globals().items()) if (callable(v) and getattr(v, "__module__", "") == __name__) or n.isupper()]
