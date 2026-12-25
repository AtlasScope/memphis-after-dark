"""Parts that aircraft share: engines, landing gear, propellers and the numbers that tell the renderer what moves."""
import numpy as np

from mesh_format import GLASS, LAMP, METAL, PAINT, RUBBER, MeshBuilder

# Moving parts, see src/render/shaders/fleet.vert.glsl. The left half of an aircraft is mirrored when it is loaded.
STILL, NOSE_GEAR, MAIN_GEAR, CENTRE_GEAR, FLAP_IN, FLAP_OUT, SPOILER, SLEEVE, CARGO_DOOR, SPIN, BLUR, TAIL_SPIN, SLEEVE_TAIL, DOORS = range(14)
# Materials beyond pipeline/mesh_format.py, see fleet.frag.glsl
SKIN, CABIN, WINGSKIN, FAN, WORD, BURNT, HOLD, DOOR, BLADE, SCREENED, BRIGHT = range(20, 31)

DARK = (34, 36, 40)
STRUT = (176, 180, 184)
BARE = (190, 194, 200)


class Craft(MeshBuilder):
    """A mesh whose pieces know which moving part they belong to: set `piece` before adding them."""

    def __init__(self, name):
        super().__init__(name)
        self.piece = STILL

    def add(self, *a, **k):
        self.ground = self.piece / 2 - 32.5 if self.piece else None
        return super().add(*a, **k)


def spin(b, profile, centre, sides=28, arc=(0.0, 2 * np.pi), axis="z", squash=None, crease=38, uv=None, **kw):
    """A turned shape about an axis along the body (z) or across it (x). profile: (radius, distance along the axis).

    Normals are smooth along the profile except where it turns by more than `crease` degrees. squash: function of angle
    giving a factor on the radius, for engines that are flat underneath. Angles start at the top and run to the right.
    """
    pr = np.asarray(profile, float)
    ang = np.linspace(*arc, sides + 1)
    d = np.diff(pr, axis=0)
    # Outward is to the left of the direction of travel, with the profile given from front to back on the outside.
    nn = np.stack([d[:, 1], -d[:, 0]], 1)
    nn /= np.maximum(np.linalg.norm(nn, axis=1, keepdims=True), 1e-9)
    k = np.ones(sides + 1) if squash is None else squash(ang)
    along = np.r_[0, np.cumsum(np.hypot(*d.T))]
    # Runs of segments between creases share their normals.
    runs, start = [], 0
    for i in range(1, len(d)):
        if np.dot(nn[i], nn[i - 1]) < np.cos(np.radians(crease)):
            runs.append((start, i))
            start = i
    runs.append((start, len(d)))
    c = np.asarray(centre, float)
    for i0, i1 in runs:
        q = pr[i0: i1 + 1]
        m = np.zeros((len(q), 2))
        m[:-1] += nn[i0:i1]
        m[1:] += nn[i0:i1]
        m /= np.maximum(np.linalg.norm(m, axis=1, keepdims=True), 1e-9)
        s, o = np.sin(ang), np.cos(ang)
        r = q[:, :1] * k
        if axis == "z":
            P = np.stack([r * s, r * o, np.repeat(q[:, 1:], sides + 1, 1)], -1)
            N = np.stack([m[:, :1] * s, m[:, :1] * o, np.repeat(m[:, 1:], sides + 1, 1)], -1)
        else:
            P = np.stack([np.repeat(q[:, 1:], sides + 1, 1), r * o, r * s], -1)
            N = np.stack([np.repeat(m[:, 1:], sides + 1, 1), m[:, :1] * o, m[:, :1] * s], -1)
        n = sides + 1
        a = (np.arange(len(q) - 1)[:, None] * n + np.arange(sides)).ravel()
        tri = np.concatenate([np.stack([a, a + n, a + n + 1], 1), np.stack([a, a + n + 1, a + 1], 1)])
        if axis == "x":
            tri = tri[:, ::-1]
        chart = np.stack([np.repeat((along[i0: i1 + 1] + 0.0)[:, None], n, 1), np.repeat(ang[None] * max(pr[:, 0].max(), 0.1), len(q), 0)], -1) if uv is None else uv(q, ang)
        pp = P.reshape(-1, 3)
        t = tri
        # Trust the normals: turn triangles that look the other way.
        e1, e2 = pp[t[:, 1]] - pp[t[:, 0]], pp[t[:, 2]] - pp[t[:, 0]]
        w = np.einsum("ij,ij->i", np.cross(e1, e2), N.reshape(-1, 3)[t].mean(1))
        t = np.where((w < 0)[:, None], t[:, ::-1], t)
        ok = np.linalg.norm(np.cross(e1, e2), axis=1) > 1e-10
        b.add(pp + c, N.reshape(-1, 3), t[ok], uv=chart.reshape(-1, 2), **kw)


def wheel(b, x, y, z, r, w, sides=20, rim=0.56):
    """A tyre with rounded shoulders and a light hub, turning about the x axis."""
    h = w / 2
    tyre = [(rim * r, -h * 0.72), (0.80 * r, -h), (0.94 * r, -h * 0.86), (r, -h * 0.45), (r, h * 0.45), (0.94 * r, h * 0.86), (0.80 * r, h), (rim * r, h * 0.72)]
    spin(b, tyre if sides > 10 else [(rim * r, -h), (0.94 * r, -h), (r, -h * 0.4), (r, h * 0.4), (0.94 * r, h), (rim * r, h)], (x, y, z), sides, axis="x", crease=60, color=(26, 26, 28), mat=RUBBER)
    if sides > 10:
        for way in (-1, 1):
            hub = [(0.0, way * h * 0.55), (0.2 * r, way * h * 0.55), (0.24 * r, way * h * 0.2), (0.5 * r, way * h * 0.32), (rim * r, way * h * 0.72)]
            # Profiles run from the front to the back of the outside, so the hub on the far side is given from its rim.
            spin(b, hub[::-way], (x, y, z), 10, axis="x", crease=20, color=(168, 170, 172), mat=PAINT)
    else:
        for way in (-1, 1):
            spin(b, [(0.0, way * h * 0.5), (rim * r, way * h * 0.8)][::-way], (x, y, z), sides, axis="x", color=(150, 152, 154), mat=PAINT)


def pipe(b, a, c, r, sides=10, **kw):
    b.tube([a, c], r, sides=sides, caps=False, **({"color": STRUT, "mat": PAINT} | kw))


def main_gear(b, x, top, wheel_r, wheel_w, rows=2, pair=0.57, step=1.42, fine=True, lean=0.0, door=None):
    """One leg with its bogie. rows: axles one behind the other; pair: half the distance between the wheels of an axle.

    The origin of the model is the ground below the middle of the bogie.
    """
    n = 16 if fine else 8
    zs = (np.arange(rows) - (rows - 1) / 2) * step
    for z in zs:
        for way in (-1, 1):
            wheel(b, x + way * pair, wheel_r, z, wheel_r, wheel_w, n)
        if fine:
            pipe(b, (x - pair, wheel_r, z), (x + pair, wheel_r, z), 0.09)
    if rows > 1:
        b.beam((x, wheel_r + 0.04, zs[0]), (x, wheel_r + 0.04, zs[-1]), 0.24, 0.26, color=STRUT, mat=PAINT)
    hip = (x + lean, top, 0.12)
    pipe(b, (x, wheel_r, 0), (x + lean * 0.45, wheel_r + (top - wheel_r) * 0.45, 0.05), 0.11 if fine else 0.13, color=(205, 208, 212), mat=METAL, sides=10 if fine else 6)
    pipe(b, (x + lean * 0.42, wheel_r + (top - wheel_r) * 0.42, 0.05), hip, 0.17 if fine else 0.19, sides=10 if fine else 6)
    if fine:
        # Side brace towards the body, torque links, brake lines.
        pipe(b, (x + lean * 0.5, wheel_r + (top - wheel_r) * 0.5, 0.05), (x - 1.5, top - 0.05, 0.1), 0.07)
        pipe(b, (x + lean * 0.7, wheel_r + (top - wheel_r) * 0.72, 0.05), (x, top - 0.02, -1.5), 0.06)
        b.beam((x, wheel_r + 0.2, 0.22), (x, wheel_r + 0.62, 0.42), 0.14, 0.05, color=STRUT, mat=PAINT)
        b.beam((x, wheel_r + 0.62, 0.42), (x + lean * 0.3, wheel_r + 1.02, 0.2), 0.14, 0.05, color=STRUT, mat=PAINT)
        for d in (-0.13, 0.13):
            pipe(b, (x + d, wheel_r + 0.15, 0.13), (x + lean * 0.7 + d, wheel_r + (top - wheel_r) * 0.75, 0.2), 0.018, sides=5, color=DARK, mat=RUBBER)
    if door:
        # The door hangs outside the leg.
        w, h, color = door
        dx = x + 0.34 + lean * 0.5
        b.box((dx, top - h / 2, 0.1), (0.05, h, w), color=color, mat=PAINT)


def nose_gear(b, z, top, wheel_r, wheel_w, pair=0.3, fine=True, doors=None, lamps=True):
    n = 16 if fine else 8
    wheel(b, pair, wheel_r, z, wheel_r, wheel_w, n)
    # Only the right half is modelled, so the leg is a half pipe seen from both sides once mirrored.
    pipe(b, (0.0, wheel_r, z), (0.0, wheel_r + (top - wheel_r) * 0.5, z + 0.05), (0.07 if fine else 0.09) * min(1, wheel_r / 0.35), color=(205, 208, 212), mat=METAL, sides=8)
    pipe(b, (0.0, wheel_r + (top - wheel_r) * 0.48, z + 0.05), (0.0, top, z + 0.12), (0.115 if fine else 0.13) * min(1, wheel_r / 0.35), sides=8)
    if fine:
        if pair:
            pipe(b, (0, wheel_r, z), (pair, wheel_r, z), 0.06, sides=8)
        pipe(b, (0.0, wheel_r + (top - wheel_r) * 0.6, z), (0.0, top - 0.02, z - 1.3 * min(1, wheel_r / 0.42) if wheel_r > 0.25 else z + 0.35), 0.055 * min(1, wheel_r / 0.35), sides=6)
        b.beam((0.0, wheel_r + 0.12, z + 0.14), (0.0, wheel_r + 0.45, z + 0.32), 0.1, 0.04, color=STRUT, mat=PAINT)
    if lamps:
        k = min(1, wheel_r / 0.35)
        spin(b, [(0.0, -0.1 * k), (0.1 * k, -0.09 * k), (0.11 * k, 0.0), (0.06 * k, 0.08 * k)], (0.2 * k, wheel_r + (top - wheel_r) * 0.72, z - 0.12 * k), 10 if fine else 6, color=(235, 238, 240), mat=LAMP)
    if doors:
        w, h, color = doors
        b.box((0.42, top - h / 2 + 0.05, z - 0.2), (0.035, h, w), color=color, mat=PAINT)


def nacelle(b, at, front, back, radius, fan_z=0.95, core=None, plug=None, lip=BARE, cowl=(244, 245, 246), sides=30, sleeve=None, squash=None, arc=(0.0, 2 * np.pi), fine=True, throat=0.80,
            nozzle=0.80, fan=(52, 54, 58), piece=SLEEVE, shape=None, paint=0):
    """A turbofan pod. at: (sideways, height) of its axis; front, back: ends of the outer cowl; core: (end, radius) of the
    hot nozzle; plug: (end, radius). sleeve: where the sliding reverser part of the cowl begins.
    """
    x, y = at
    R, L = radius, back - front
    lipped = [(throat * R, front + 0.20 * R), (0.815 * R, front + 0.07 * R), (0.85 * R, front + 0.015 * R), (0.885 * R, front), (0.92 * R, front + 0.02 * R), (0.95 * R, front + 0.08 * R), (0.972 * R, front + 0.18 * R)]
    if not fine:
        lipped = [(throat * R, front + 0.2 * R), (0.885 * R, front), (0.972 * R, front + 0.18 * R)]
    kw = dict(sides=sides, arc=arc, squash=squash)
    c = (x, y, 0)
    spin(b, lipped, c, color=lip, mat=METAL, crease=70, **kw)
    inner = [(throat * R, front + fan_z), (throat * R * 0.985, front + 0.5 * fan_z + 0.1 * R), (throat * R, front + 0.20 * R)]
    spin(b, inner, c, color=(150, 153, 158), mat=PAINT, ao=0.5, **kw)
    curve = shape or [(0.18, 0.972), (0.35, 0.995), (0.6, 1.0), (1.0, 0.985), (1.5, 0.955)]
    body = [(f * R, front + d * R) for d, f in curve if d * R < L * 0.8]
    end = [(nozzle * R + (body[-1][0] - nozzle * R) * 0.55, front + L * 0.86), (nozzle * R, back)]
    if sleeve and fine:
        cut = [p for p in body if p[1] < sleeve]
        r = np.interp(sleeve, [p[1] for p in body + end], [p[0] for p in body + end])
        spin(b, [*cut, (r, sleeve)], c, color=cowl, mat=SKIN, part=paint, **kw)
        was, b.piece = b.piece, piece
        spin(b, [(r, sleeve), *[p for p in body if p[1] > sleeve + 0.05], *end], c, color=cowl, mat=SKIN, part=paint, **kw)
        spin(b, [(nozzle * R, back), (nozzle * R * 0.985, back - 0.02), (nozzle * R * 0.97, sleeve + 0.1)], c, color=(96, 98, 102), mat=METAL, crease=80, **kw)
        b.piece = was
        # Cascades that show when the sleeve slides back.
        far = sleeve + (back - sleeve) * 0.62
        thin = np.interp(far, [q[1] for q in body + end], [q[0] for q in body + end])
        spin(b, [(r * 0.955, sleeve - 0.05), (min(r * 0.94, thin - 0.04), far)], c, color=(58, 60, 64), mat=METAL, **kw)
    else:
        spin(b, [*body, *end], c, color=cowl, mat=SKIN, part=paint, **kw)
        spin(b, [(nozzle * R, back), (nozzle * R * 0.97, back - 0.02), (nozzle * R * 0.95, back - 0.8)], c, color=(80, 82, 86), mat=METAL, crease=80, **kw)
    # The fan with its spinner; the renderer draws the blades from the polar chart.
    rf = throat * R * 0.99
    polar = lambda q, ang: np.stack([np.repeat(q[:, :1] / rf, len(ang), 1) * 32, np.repeat(ang[None] / (2 * np.pi) * 32, len(q), 0)], -1)
    disc = [(rf * 0.02, front + fan_z - 0.30 * rf), (rf * 0.14, front + fan_z - 0.2 * rf), (rf * 0.29, front + fan_z), (rf, front + fan_z + 0.02)]
    spin(b, disc if fine else [(0.02, front + fan_z - 0.2 * rf), (rf, front + fan_z)], c, color=fan, mat=FAN, crease=80, uv=polar, **kw)
    if core:
        z1, r1 = core
        rs = nozzle * R * 0.70
        spin(b, [(rs, back - 0.45), (rs * 0.97, back + 0.1), (r1 + (rs - r1) * 0.3, back + (z1 - back) * 0.7), (r1, z1)], c, color=(150, 146, 140), mat=BURNT, **kw)
        if fine:
            spin(b, [(r1, z1), (r1 * 0.95, z1 - 0.01), (r1 * 0.93, z1 - 0.5)], c, color=(60, 56, 52), mat=BURNT, crease=80, **kw)
        # The dark gap between fan duct and core.
        spin(b, [(rs, back - 0.4), (nozzle * R * 0.97, back - 0.4)], c, color=(22, 23, 25), mat=METAL, **kw)
    if plug:
        z2, r2 = plug
        z1 = core[0] if core else back
        rim = core[1] * 0.93 if core else nozzle * R * 0.95
        spin(b, [(rim, z1 - 0.3), (r2, z1 - 0.3)], c, color=(20, 20, 22), mat=BURNT, **kw)
        spin(b, [(r2, z1 - 0.4), (r2 * 0.92, z1), (r2 * 0.5, z1 + (z2 - z1) * 0.65), (0.02, z2)], c, color=(140, 134, 126), mat=BURNT, **kw)


def pylon(b, x, spine, width=0.42, color=(238, 240, 242), part=0):
    """The wedge that carries an engine. spine: [(z, bottom, top), ...] from front to back."""
    s = np.asarray(spine, float)
    n = len(s)
    w = width / 2 * np.sin(np.linspace(0.12, 1, n) * np.pi * 0.62) ** 0.7
    w[-1] = 0.03
    for way in (-1, 1):
        P = np.stack([np.stack([np.full(n, x) + way * w, s[:, 1], s[:, 0]], 1), np.stack([np.full(n, x) + way * w, s[:, 2], s[:, 0]], 1)], 1)
        t = np.gradient(w, s[:, 0])
        N = np.stack([np.full(n, way * 1.0), np.zeros(n), -t], 1)
        N /= np.linalg.norm(N, axis=1, keepdims=True)
        tri = [(2 * i, 2 * i + 2, 2 * i + 3) if way < 0 else (2 * i, 2 * i + 3, 2 * i + 2) for i in range(n - 1)] + [(2 * i, 2 * i + 3, 2 * i + 1) if way < 0 else (2 * i, 2 * i + 1, 2 * i + 3) for i in range(n - 1)]
        tri = [t[::-1] for t in tri]
        p = P.reshape(-1, 3)
        e = np.cross(p[tri[0][1]] - p[tri[0][0]], p[tri[0][2]] - p[tri[0][0]])
        if e[0] * way < 0:
            tri = [t[::-1] for t in tri]
        b.add(p, np.repeat(N, 2, 0), tri, color=color, mat=SKIN, part=part, uv=p[:, [2, 1]] - p[:, [2, 1]].min(0))
    for row, up in ((2, 1.0), (1, -1.0)):
        lid = np.stack([np.stack([np.full(n, x) - w, s[:, row], s[:, 0]], 1), np.stack([np.full(n, x) + w, s[:, row], s[:, 0]], 1)], 1).reshape(-1, 3)
        tri = [t for i in range(n - 1) for t in ((2 * i, 2 * i + 3, 2 * i + 1), (2 * i, 2 * i + 2, 2 * i + 3))]
        b.add(lid, np.tile([0, up, 0], (2 * n, 1)), tri if up > 0 else [t[::-1] for t in tri], color=color, mat=SKIN, part=part, uv=lid[:, [2, 0]] - lid[:, [2, 0]].min(0))


def propeller(b, at, radius, blades=6, chord=0.3, spinner=0.28, color=(30, 32, 35), tip=(230, 230, 228), hub=(214, 216, 218), piece=SPIN):
    """Hub and blades. When they turn fast the renderer drops the blades and draws a disc instead."""
    x, y, z = at
    was, b.piece = b.piece, piece
    spin(b, [(0.01, z - spinner * 2.1), (spinner * 0.5, z - spinner * 1.6), (spinner * 0.9, z - spinner * 0.7), (spinner, z + spinner * 0.4)], (x, y, 0), 16, color=hub, mat=PAINT)
    for k in range(blades):
        a = 2 * np.pi * k / blades + 0.2
        out, across = np.array([np.sin(a), np.cos(a), 0]), np.array([np.cos(a), -np.sin(a), 0])
        rs = np.array([0.16, 0.35, 0.7, 0.92, 1.0]) * radius
        cs = chord * np.array([0.55, 0.9, 1.0, 0.8, 0.45])
        tw = np.radians([62, 48, 28, 20, 18])
        for way in (1, -1):
            P, N, T = [], [], []
            for r, c, t in zip(rs, cs, tw):
                d = across * np.cos(t) * c / 2 + np.array([0, 0, 1]) * np.sin(t) * c / 2
                m = np.cross(out, d / np.linalg.norm(d)) * way
                P += [np.array([x, y, z]) + out * r - d + m * 0.012, np.array([x, y, z]) + out * r + d + m * 0.012]
                N += [m, m]
            for i in range(len(rs) - 1):
                q = [(2 * i, 2 * i + 2, 2 * i + 3), (2 * i, 2 * i + 3, 2 * i + 1)]
                T += q if way > 0 else [t[::-1] for t in q]
            p, nn = np.array(P), np.array(N)
            e = np.cross(p[T[0][1]] - p[T[0][0]], p[T[0][2]] - p[T[0][0]])
            if e @ nn[0] < 0:
                T = [t[::-1] for t in T]
            col = np.repeat(np.array([color, color, color, color, tip], float), 2, 0)
            b.add(p, nn, T, color=col, mat=BLADE)
    b.piece = was


def lens(b, at, r, color, long=0.0):
    """A small coloured lamp glass."""
    x, y, z = at
    spin(b, [(0.0, z - r - long), (r * 0.7, z - r * 0.7 - long), (r, z), (r * 0.7, z + r * 0.7), (0.0, z + r)], (x, y, 0), 8, color=color, mat=GLASS)
