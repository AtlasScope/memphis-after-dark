"""Trucks, trailers, buses and the vehicles of the emergency services. Plain bodies, no names, no badges."""
import numpy as np

from mesh_format import ALWAYS, BRAKE, CARPAINT, CORRUGATED, GLASS, HEAD, LAMP, MATTE, METAL, PAINT, RUBBER, TAIL, TURN_LEFT, TURN_RIGHT, WITH_LAMPS, MeshBuilder

from .cars import BODY, CHROME, FAR, GLOSS, MIDDLE, NEAR, PANE, PLASTIC, Car
from .saloon import AMBER, RED, WHITE, doors, face, lamp, rear, wipers
from .skin import Skin
from .wheels import wheel

STEEL = dict(color=(58, 59, 61), mat=PAINT)
BLACK = dict(color=(18, 18, 19), mat=PAINT)
ALU = dict(color=(186, 189, 192), mat=METAL)
WHITEBOX = dict(color=(222, 223, 222), mat=PAINT)


def pod(b, x, z0, z1, y0, y1, corner=0.12, edge=0.08, look=BODY, lod=0, lid=None, taper=0.0, lean=(0.0, 0.0), crown=0.0, floor=True, y_cut=(), arches=()):
    """Box with rounded corners in plan and a rounded edge around the roof. x: half width; lean: how far front and
    rear lean back at the top; arches: (z, axle height, radius) of wheel openings in the lower edge."""
    n = {NEAR: 4, MIDDLE: 2, FAR: 1}[lod]
    corner = corner if lod < FAR else 0.0
    a = np.linspace(0, np.pi / 2, n + 1)
    extra = []
    if lod < FAR:
        for zc, _, R in arches:
            extra += [zc - R * 1.004] + [zc - R * 0.9995 * np.cos(t) for t in np.linspace(0, np.pi, 11 if lod == NEAR else 5)] + [zc + R * 1.004]
    extra = np.array(sorted(z for z in extra if z0 + lean[0] + corner + edge < z < z1 - lean[1] - corner - edge))

    def low(z):
        y = np.full(np.shape(z), y0, float)
        for zc, r, R in arches if lod < FAR else ():
            q = R**2 - (z - zc) ** 2
            y = np.where(q > 0, np.maximum(y, r + np.sqrt(np.maximum(q, 0))), y)
        return y

    def ring(shrink, y):
        k = np.clip((y - y0) / (y1 - y0), 0, 1)
        X = x - taper * k - shrink
        a0, a1 = z0 + lean[0] * k + shrink, z1 - lean[1] * k - shrink
        c = max(corner - shrink * 0.4, 0.004)
        pts = [(0, y, a0)]
        pts += [(X - c + c * np.sin(t), y, a0 + c - c * np.cos(t)) for t in a] if lod < FAR else [(X, y, a0)]
        pts += [(X, y, z) for z in extra]
        pts += [(X - c + c * np.cos(t), y, a1 - c + c * np.sin(t)) for t in a] if lod < FAR else [(X, y, a1)]
        pts += [(0, y, a1)]
        return np.array(pts, float)

    e = {NEAR: [(0.0, -edge), (edge * 0.10, -edge * 0.5), (edge * 0.45, -edge * 0.12), (edge, 0.0)], MIDDLE: [(0.0, -edge), (edge * 0.6, 0.0)], FAR: [(0.0, 0.0)]}[lod]
    levels = [(0.0, y0)] + [(0.0, y) for y in y_cut] + [(s, y1 + d) for s, d in e]
    P = np.stack([ring(s, y) for s, y in levels])
    if arches:
        lo = low(P[0, :, 2])
        lo[0], lo[-1] = y0, y0
        for i in range(len(levels) - 1):
            P[i, :, 1] = np.maximum(P[i, :, 1], lo + i * 0.004)
    mid = np.array([0, (y0 + y1) / 2, (z0 + z1) / 2])
    s = Skin(middle=lambda c: np.stack([np.zeros(c.shape[:-1]), np.full(c.shape[:-1], mid[1]), np.clip(c[..., 2], z0 + x, z1 - x) if z1 - z0 > 2 * x else np.full(c.shape[:-1], mid[2])], -1))
    s.grid(P, mirror=True, **look)
    u = np.linspace(-1, 1, 5 if lod == NEAR and crown else 2)
    top = np.stack([np.stack([p[0] * u, p[1] + crown * (1 - u**2) * min(p[0] / x, 1), np.full(len(u), p[2])], 1) for p in P[-1]])
    s.grid(top, **(lid or look))
    if floor:
        f = P[0].copy()
        f[:, 1] = y0 + (0.12 if arches else 0)
        s.grid(np.stack([np.stack([p[0] * 0.99 * np.array([-1, 1]), np.full(2, p[1]), np.full(2, p[2])], 1) for p in f]), color=(14, 14, 15), mat=MATTE, ao=0.35)
    s.write(b)
    if lod < FAR:
        from .wheels import well

        for zc, r, R in arches:
            for m in (1, -1):
                well(b, m * (x - 0.012), m * (x - 0.55), zc, r, R - 0.003, lod)


def side_quad(b, x, z0, z1, y0, y1, look, both=True):
    """Flat rectangle on the side of a box, standing off it by nothing: give x a few millimetres more than the wall."""
    for m in (1, -1) if both else (1,):
        v = [(m * x, y0, z0), (m * x, y0, z1), (m * x, y1, z1), (m * x, y1, z0)]
        b.flat(v, [(3, 2, 1, 0) if m > 0 else (0, 1, 2, 3)], **look)


def end_quad(b, z, x0, x1, y0, y1, look, front=True):
    v = [(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)]
    b.flat(v, [(1, 0, 3, 2) if front else (0, 1, 2, 3)], **look)


def lights_rear(b, z, w, y, lod, amber=False, wide=0.16, tall=0.10):
    """Round or square lamps of a truck: brake with tail, indicator, a row of three in the middle on wide vehicles."""
    if lod == FAR:
        return
    for m, turn in ((1, TURN_RIGHT), (-1, TURN_LEFT)):
        a, c = m * (w - wide), m * w
        end_quad(b, z + 0.006, min(a, c), max(a, c), y, y + tall, lamp(RED, 2.6, BRAKE), front=False)
        if lod == NEAR:
            a, c = m * (w - 2.1 * wide), m * (w - 1.1 * wide)
            end_quad(b, z + 0.006, min(a, c), max(a, c), y, y + tall, lamp(AMBER if amber else RED, 2.2, turn), front=False)


def markers(b, z, xs, y, color, front, lod):
    """Clearance lamps on wide vehicles: five amber ones in front, red ones behind."""
    if lod == NEAR:
        for x in xs:
            b.box((x, y, z + (-0.012 if front else 0.012)), (0.10, 0.035, 0.03), **lamp(color, 0.30, TAIL))


def axle_pair(b, zs, x, r, width, first, lod, dual=True, color=(196, 198, 200), style="hub"):
    for i, z in enumerate(zs):
        for s, m in ((0, -1), (1, 1)):
            wheel(b, m * x, z, r, width, first + 2 * i + s, lod, style, r * 0.565, color, dual=dual and lod == NEAR)
            if lod == MIDDLE and dual:
                wheel(b, m * (x - width - 0.04), z, r, width, first + 2 * i + s, 2, style)


def chassis(b, z0, z1, y=0.92, lod=0, wide=0.42):
    if lod == FAR:
        return
    for m in (1, -1):
        b.box((m * wide, y - 0.13, (z0 + z1) / 2), (0.09, 0.26, z1 - z0), color=(24, 24, 25), mat=PAINT)


def flaps(b, z, x, lod, y0=0.18, y1=0.78):
    if lod == NEAR:
        for m in (1, -1):
            b.box((m * x, (y0 + y1) / 2, z), (0.58, y1 - y0, 0.015), color=(20, 20, 21), mat=RUBBER)


def under_ride(b, z, w, lod):
    """Bar at the rear of a trailer with its red and white stripes."""
    if lod == FAR:
        return
    b.box((0, 0.52, z), (2 * w, 0.11, 0.09), color=(170, 30, 26), mat=PAINT)
    if lod == NEAR:
        for x in np.arange(-w + 0.15, w, 0.36):
            end_quad(b, z + 0.048, x - 0.08, x + 0.08, 0.475, 0.565, dict(color=(228, 228, 226), mat=PAINT), front=False)
        for m in (1, -1):
            b.box((m * w * 0.45, 0.76, z - 0.01), (0.08, 0.42, 0.06), color=(60, 60, 62), mat=PAINT)


# Tractors and straight trucks --------------------------------------------------------------------------------------

CABS = dict(
    # Aerodynamic long-haul tractor with a high sleeper
    sleeper=dict(
        L=5.62, W=2.46, H=3.96, front=1.22, wb=99, r=0.505, arch=0.60, sill=0.36, cf=0.60, cr=0.10, belt=1.92, roll=0.10, flare=0.02, taper=(0.10, 0.0), tyre=0.30,
        under=[0.27, 0.27, 0.36, 0.40, 0.42, 0.42],
        nose=[(0.26, 0.04), (0.40, 0.0), (0.72, 0.0), (0.80, 0.03), (1.35, 0.16), (1.62, 0.34), (2.2, 0.9)],
        tail=[(0.3, 0.0), (4.0, 0.0)],
        top=[(0, 1.42), (0.3, 1.56), (0.9, 1.74), (1.75, 1.90), (2.3, 1.95), (5.62, 1.95)],
        nf=3.4, nr=9.0, line=1.30,
        cabin=dict(base=(1.70, 2.12, 5.56, 5.60), roof=(3.02, 3.34, 5.50, 5.56), wbase=(1.170, 1.190), wroof=(0.980, 1.120), lid=0.12, bow=0.03, panes=[(0.075, 0.285)], glasstop=0.43, cowl=0.05, arc=[(0, -0.30), (0.25, -0.05), (0.5, 0.0), (1, 0.0)], backlight=False, nr=9.0),
        crown=(0.10, 0.0), doors=([(2.22, -0.10), (3.20, 0.0)], [(3.05, 1.62)]), mirror=None, fin=None,
        face=dict(lamp=((0.86, 0.90), (1.06, 1.22)), span=(0.66, 1.0), wrap=0.10, grille=(0.70, 1.36), grille_w=0.50, grille_rise=0.0, intake=(0.32, 0.52), bars=5, bar=dict(color=(120, 122, 124), mat=PAINT)),
    ),
    # Medium truck with a bonnet, under box and dump bodies
    medium=dict(
        L=3.25, W=2.22, H=2.48, front=1.02, wb=99, r=0.485, arch=0.575, sill=0.46, cf=0.42, cr=0.10, belt=1.55, roll=0.09, flare=0.03, taper=(0.09, 0.0), tyre=0.27,
        under=[0.40, 0.40, 0.46, 0.50, 0.55, 0.55],
        nose=[(0.40, 0.02), (0.50, 0.0), (0.72, 0.0), (0.78, 0.05), (1.10, 0.09), (1.30, 0.22), (1.8, 0.7)],
        tail=[(0.3, 0.0), (4.0, 0.0)],
        top=[(0, 1.18), (0.3, 1.32), (0.9, 1.44), (1.45, 1.52), (3.25, 1.56)],
        nf=3.6, nr=9.0, line=1.10,
        cabin=dict(base=(1.38, 1.66, 3.18, 3.22), roof=(1.98, 2.10, 3.10, 3.18), wbase=(1.020, 1.020), wroof=(0.900, 0.900), lid=0.075, bow=0.03, panes=[(0.09, 0.80)], cowl=0.04, arc=[(0, -0.05), (0.3, 0.0), (1, 0.0)], back=0.6, nr=9.0),
        crown=(0.07, 0.0), doors=([(1.66, -0.06), (3.02, 0.0)], [(2.86, 1.36)]), mirror=None, fin=None,
        face=dict(lamp=((0.80, 0.82), (1.02, 1.08)), span=(0.70, 1.0), wrap=0.05, grille=(0.74, 1.14), grille_w=0.60, grille_rise=0.0, intake=(0.42, 0.50), bars=4, bar=dict(color=(130, 132, 134), mat=PAINT), chrome=False),
    ),
)


def cab(name, lod, title, **over):
    s = dict(CABS[name], **over)
    c = Car(f"{title}.{lod}", lod, **s)
    c.shell()
    D = c.rim_[:, 2] - c.z0
    front = [i for i, (k, v) in enumerate(c.st) if D[i] < s["cabin"]["base"][1] + 0.12 and k != "R"]
    ramp = lambda z: s["crown"][0] * np.clip((z - c.z0) / 0.6, 0, 1) ** 0.6
    c.cap(0, front[-1] + 1, ramp, lines=[(0.50, 0.70, 0.02)])
    c.glasshouse()
    face(c)
    c.floor()
    wipers(c)
    doors(c, *s["doors"])
    return c, s


def tall_mirrors(b, z, x, y, lod):
    """The long mirrors of trucks and buses on their arms."""
    if lod == FAR:
        return
    for m in (1, -1):
        b.box((m * (x + 0.17), y, z), (0.20, 0.52, 0.09), **BLACK)
        end_quad(b, z + 0.047, m * (x + 0.17) - 0.085, m * (x + 0.17) + 0.085, y - 0.23, y + 0.23, dict(color=(120, 126, 132), mat=GLASS), front=False)
        if lod == NEAR:
            for d in (-0.18, 0.18):
                b.beam((m * x, y + d, z + 0.05), (m * (x + 0.10), y + d, z), 0.03, 0.03, **BLACK)


def shift(b, dz):
    for p in b.p:
        p[:, 2] += dz


def tractor(lod):
    c, s = cab("sleeper", lod, "tractor")
    b = c.finish()
    L = 7.55
    dz = -L / 2 - c.z0  # the cab sits at the front of the whole tractor
    shift(b, dz)
    z0 = -L / 2
    r = s["r"]
    axles = [z0 + s["front"], z0 + 5.72, z0 + 7.05 - 0.02]
    axles[2] = axles[1] + 1.32
    b2 = b
    x = 1.03
    for sgn, part in ((-1, 1), (1, 2)):
        wheel(b2, sgn * 1.04, axles[0], r, 0.29, part, lod, "hub", r * 0.565, (196, 198, 200))
        if lod < FAR:
            from .wheels import well

            well(b2, sgn * 1.13, sgn * 0.72, axles[0], r, s["arch"] - 0.004, lod)
    axle_pair(b2, axles[1:], x + 0.08, r, 0.28, 3, lod)
    chassis(b2, z0 + 1.0, z0 + L, 0.98, lod)
    if lod < FAR:
        # Fuel tanks with steps behind the front wheels, fairings over the drive wheels, the fifth wheel
        for m in (1, -1):
            b2.box((m * 1.02, 0.66, z0 + 3.45), (0.44, 0.60, 2.9), **BODY)
            if lod == NEAR:
                b2.box((m * 1.23, 0.62, z0 + 2.62), (0.06, 0.10, 0.7), **ALU)
                b2.box((m * 1.23, 0.34, z0 + 2.62), (0.06, 0.05, 0.7), **ALU)
        b2.lathe([(0.0, 1.06), (0.46, 1.06), (0.46, 1.13), (0.0, 1.16)], center=(0, 0, axles[1] + 0.55), sides=14 if lod == NEAR else 8, color=(38, 36, 34), mat=METAL)
        end = z0 + L
        b2.box((0, 0.92, end - 0.05), (0.95, 0.22, 0.08), **STEEL)
        lights_rear(b2, end - 0.01, 0.46, 0.86, lod)
        flaps(b2, end - 0.06, 1.02, lod)
        # Chimney fairings between cab and trailer
        for m in (1, -1):
            b2.box((m * 1.155, 2.36, z0 + 5.66), (0.035, 2.50, 0.42), **BODY)
    tall_mirrors(b2, z0 + 2.42, 1.17, 2.30, lod)
    markers(b2, z0 + 3.18, (-0.7, -0.35, 0, 0.35, 0.7), 3.62, AMBER, True, lod)
    return b2, dict(size=(L, 2.46, 3.96), axles=axles, r=r, track=2.08, steer=1, hitch=axles[1] + 0.55, cabin=(z0 + 1.7, z0 + 3.35, 1.95, 2.85, 1.05), lamps=((0.86, 1.02, z0 + 0.12), (0.42, 0.91, z0 + L)))


def trailer(kind, lod):
    """Semi-trailers: dry van and refrigerated 53 ft, flatbed 48 ft, tank 42 ft, 40 ft container on its chassis."""
    b = MeshBuilder(f"{kind}.{lod}")
    L = dict(dryvan=16.15, reefer=16.15, flatbed=14.63, tank=12.9, container=12.6)[kind]
    z0, z1, w = -L / 2, L / 2, 1.295
    r = 0.505
    axles = [z1 - 2.55 - 0.62, z1 - 2.55 + 0.62] if kind in ("dryvan", "reefer") else [z1 - 1.75 - 0.62, z1 - 1.75 + 0.62]
    H = 4.11
    if kind in ("dryvan", "reefer"):
        pod(b, w, z0, z1, 1.12, H, 0.05 if kind == "dryvan" else 0.12, 0.03, BODY, lod, lid=dict(color=(196, 198, 200), mat=PAINT))
        if lod < FAR:
            side_quad(b, w + 0.004, z0 + 0.05, z1 - 0.03, 1.12, 1.24, ALU)
            side_quad(b, w + 0.004, z0 + 0.05, z1 - 0.03, H - 0.13, H - 0.03, ALU)
        if lod == NEAR:
            for z in np.arange(z0 + 1.22, z1 - 0.3, 1.22):  # joints of the side sheets
                side_quad(b, w + 0.005, z - 0.018, z + 0.018, 1.24, H - 0.13, dict(color=(150, 152, 154), mat=PAINT))
            for k in range(13):  # reflecting tape
                z = z0 + 0.7 + k * (L - 1.4) / 12
                side_quad(b, w + 0.007, z - 0.15, z, 1.15, 1.20, dict(color=(190, 24, 22), mat=PAINT))
                side_quad(b, w + 0.007, z, z + 0.15, 1.15, 1.20, dict(color=(226, 226, 224), mat=PAINT))
            for m in (1, -1):  # rear doors with their lock rods
                for x in (0.42, 0.82):
                    b.box((m * x, 2.6, z1 + 0.02), (0.035, 2.8, 0.035), **ALU)
                b.box((m * 0.015, 2.6, z1 + 0.003), (0.014, 2.85, 0.006), color=(30, 30, 31), mat=MATTE)
        if kind == "reefer" and lod < FAR:
            pod(b, 0.98, z0 - 0.46, z0 + 0.02, 2.05, 3.98, 0.14, 0.10, dict(color=(214, 216, 216), mat=PAINT), lod)
            if lod == NEAR:
                end_quad(b, z0 - 0.466, -0.62, 0.62, 2.35, 3.1, dict(color=(30, 31, 32), mat=MATTE))
                end_quad(b, z0 - 0.470, -0.62, 0.62, 3.35, 3.75, dict(color=(40, 41, 42), mat=MATTE))
        # Skirts that keep the wind out, then the legs
        if lod < FAR:
            side_quad(b, w - 0.10, z0 + 3.4, axles[0] - 0.75, 0.42, 1.12, dict(color=(205, 206, 206), mat=PAINT))
            for m in (1, -1):
                v = [(m * (w - 0.10), 0.42, z0 + 3.4), (m * (w - 0.10), 0.42, axles[0] - 0.75), (m * (w - 0.10), 1.12, axles[0] - 0.75), (m * (w - 0.10), 1.12, z0 + 3.4)]
                b.flat(v, [(0, 1, 2, 3) if m > 0 else (3, 2, 1, 0)], color=(60, 60, 61), mat=MATTE)
        tail_y = 1.16
    elif kind == "flatbed":
        b.box((0, 1.38, 0), (2 * w, 0.14, L), color=(112, 84, 58), mat=MATTE)
        if lod < FAR:
            b.box((0, 1.12, 0), (1.0, 0.44, L * 0.86), **STEEL)
            for m in (1, -1):
                b.box((m * (w - 0.02), 1.36, 0), (0.06, 0.18, L), **ALU)
        # A load: bundles of lumber under straps, as hardwood leaves Memphis
        for i, z in enumerate(np.arange(z0 + 1.7, z1 - 1.3, 2.62)):
            for j in range(2 if i % 3 != 2 else 1):
                for m in (1, -1):
                    b.box((m * 0.62, 1.45 + 0.37 + j * 0.82, z), (1.18, 0.74, 2.44), color=(164, 128, 84) if (i + j) % 2 else (176, 142, 98), mat=MATTE)
            if lod == NEAR:
                h = 1.45 + 0.78 + (0.82 if i % 3 != 2 else 0)
                for m in (1, -1):
                    side_quad(b, 1.222, z - 0.05, z + 0.05, 1.45, h, dict(color=(196, 150, 30), mat=MATTE))
                b.box((0, h, z), (2.44, 0.012, 0.10), color=(196, 150, 30), mat=MATTE)
        H = 3.2
        tail_y = 1.20
    elif kind == "tank":
        n = {NEAR: 20, MIDDLE: 10, FAR: 6}[lod]
        a = np.linspace(0, 2 * np.pi, n + 1)
        prof = {NEAR: [(z0 - 0.02, 0.0), (z0 + 0.02, 0.55), (z0 + 0.16, 0.92), (z0 + 0.36, 1.0), (0, 1.0), (z1 - 0.36, 1.0), (z1 - 0.16, 0.92), (z1 - 0.02, 0.55), (z1 + 0.02, 0.0)], MIDDLE: [(z0, 0.0), (z0 + 0.2, 0.95), (z1 - 0.2, 0.95), (z1, 0.0)], FAR: [(z0, 0.7), (z1, 0.7)]}[lod]
        P = np.stack([np.stack([1.16 * k * np.sin(a), 2.42 + 1.02 * k * np.cos(a), np.full(n + 1, z)], 1) for z, k in prof])
        s = Skin(middle=lambda c: np.stack([np.zeros(c.shape[:-1]), np.full(c.shape[:-1], 2.42), np.clip(c[..., 2], z0 + 1, z1 - 1)], -1))
        s.grid(P, color=(200, 203, 206), mat=METAL)
        s.write(b)
        if lod < FAR:
            b.box((0, 1.24, 0), (0.9, 0.30, L * 0.9), **STEEL)
            b.box((0, 3.47, -0.2), (0.52, 0.05, L * 0.62), color=(120, 122, 124), mat=METAL)
        if lod == NEAR:
            for z in (-3.4, 0.0, 3.4):
                b.lathe([(0.26, 3.44), (0.26, 3.60), (0.0, 3.62)], center=(0, 0, z), sides=12, **ALU)
            for z in np.linspace(z0 + 1, z1 - 1, 5):
                b.tube([(1.165 * np.sin(t), 2.42 + 1.025 * np.cos(t), z) for t in np.linspace(0, 2 * np.pi, 21)], 0.022, sides=4, caps=False, **ALU)
            for m in (1, -1):
                b.box((m * 1.0, 1.02, z1 - 1.75), (0.30, 0.06, 2.7), color=(180, 183, 186), mat=METAL)
        H = 3.62
        tail_y = 1.05
    else:
        for m in (1, -1):
            b.box((m * 0.48, 1.12, 0), (0.12, 0.34, L), color=(46, 50, 58), mat=PAINT)
        if lod == NEAR:
            for z in np.linspace(z0 + 0.3, z1 - 0.3, 7):
                b.box((0, 1.14, z), (2.3 if abs(z) > L / 2 - 0.6 else 1.0, 0.16, 0.12), color=(46, 50, 58), mat=PAINT)
        c0, c1 = z0 + 0.18, z0 + 0.18 + 12.19
        kw = dict(color=(255, 255, 255), mat=CARPAINT)
        # Pressed steel sides: real folds near by
        if lod == NEAR:
            n = 43
            pitch = (c1 - c0 - 0.24) / n
            prof = [(0.0, 0.0), (0.26, 0.0), (0.5, 0.036), (0.76, 0.036), (1.0, 0.0)]
            z = np.array([c0 + 0.12 + (k + u) * pitch for k in range(n) for u, _ in prof[:-1]] + [c1 - 0.12])
            d = np.array([v for k in range(n) for _, v in prof[:-1]] + [0.0])
            for m in (1, -1):
                P = np.stack([np.stack([m * (1.205 - d), np.full(len(z), y), z], 1) for y in (1.44, 3.82)])
                Skin(middle=lambda c: np.zeros_like(c) + np.array([0, 2.6, 0]) + c * np.array([0, 0, 1.0]), crease=20).grid(P, **kw).write(b)
            b.flat([(-1.2, 3.86, c0), (1.2, 3.86, c0), (1.2, 3.86, c1), (-1.2, 3.86, c1)], [(3, 2, 1, 0)], **kw)
            for m in (1, -1):
                b.box((m * 1.17, 3.85, (c0 + c1) / 2), (0.10, 0.10, c1 - c0), **kw)
                b.box((m * 1.17, 1.38, (c0 + c1) / 2), (0.10, 0.16, c1 - c0), **kw)
                for z in (c0 + 0.07, c1 - 0.07):
                    b.box((m * 1.15, 2.6, z), (0.15, 2.5, 0.14), **kw)
                for x in (0.35, 0.80):
                    b.box((m * x, 2.6, c1 + 0.03), (0.035, 2.35, 0.035), **ALU)
            end_quad(b, c1 - 0.004, -1.12, 1.12, 1.44, 3.82, kw, front=False)
            end_quad(b, c0 + 0.004, -1.12, 1.12, 1.44, 3.82, kw)
        else:
            b.box((0, 2.60, (c0 + c1) / 2), (2.44, 2.59, 12.19), **kw)
        H = 3.90
        tail_y = 1.02
    if lod < FAR:
        for m in (1, -1):
            b.box((m * 0.95, 0.62, z0 + 2.75), (0.13, 0.86, 0.13), **STEEL)
        chassis(b, axles[0] - 1.0, axles[1] + 1.0, 1.10, lod, 0.55)
    axle_pair(b, axles, 1.13, r, 0.27, 1, lod)
    under_ride(b, z1 - 0.10, 1.15, lod)
    if lod < FAR:
        lights_rear(b, z1 + 0.002, 1.20, tail_y, lod, wide=0.12, tall=0.10) if kind in ("dryvan", "reefer") else lights_rear(b, z1 - 0.03, 1.15, 0.80, lod, wide=0.12, tall=0.10)
    if kind in ("dryvan", "reefer"):
        markers(b, z1 + 0.004, (-0.25, 0, 0.25), H - 0.08, RED, False, lod)
    flaps(b, axles[1] + 0.70, 1.02, lod)
    return b, dict(size=(L, 2.59, H), axles=axles, r=r, track=2.26, steer=0, hitch=z0 + 0.91, cabin=None, lamps=(None, (1.12, tail_y + 0.05, z1)))


def boxtruck(lod):
    """26 ft box behind a conventional cab, as rental and delivery firms use them."""
    c, s = cab("medium", lod, "boxtruck")
    b = c.finish()
    L = 10.6
    shift(b, -L / 2 - c.z0)
    z0 = -L / 2
    r = s["r"]
    axles = [z0 + s["front"], z0 + 7.45]
    front_wheels(b, axles[0], r, s, lod)
    axle_pair(b, axles[1:], 1.0, r, 0.25, 3, lod)
    chassis(b, z0 + 0.9, -z0 - 0.1, 1.08, lod)
    pod(b, 1.26, z0 + 3.42, -z0, 1.06, 3.92, 0.05, 0.03, BODY, lod, lid=dict(color=(206, 208, 208), mat=PAINT))
    if lod < FAR:
        side_quad(b, 1.264, z0 + 3.46, -z0 - 0.03, 1.06, 1.20, ALU)
        side_quad(b, 1.264, z0 + 3.46, -z0 - 0.03, 3.80, 3.90, ALU)
    if lod == NEAR:
        end_quad(b, -z0 + 0.004, -1.10, 1.10, 1.24, 3.62, dict(color=(196, 198, 198), mat=PAINT), front=False)
        for y in np.arange(1.62, 3.6, 0.40):  # slats of the roll-up door
            end_quad(b, -z0 + 0.006, -1.10, 1.10, y - 0.008, y + 0.008, dict(color=(110, 111, 112), mat=PAINT), front=False)
    under_ride(b, -z0 - 0.08, 1.05, lod)
    lights_rear(b, -z0 + 0.002, 1.22, 1.10, lod, wide=0.10, tall=0.10)
    markers(b, -z0 + 0.004, (-0.25, 0, 0.25), 3.80, RED, False, lod)
    markers(b, z0 + 3.42, (-0.8, -0.25, 0, 0.25, 0.8), 3.82, AMBER, True, lod)
    tall_mirrors(b, z0 + 1.86, 1.02, 1.86, lod)
    flaps(b, axles[1] + 0.75, 0.95, lod)
    return b, dict(size=(L, 2.52, 3.92), axles=axles, r=r, track=2.0, steer=1, cabin=(z0 + 1.4, z0 + 3.2, 1.56, 2.46, 0.95), lamps=((0.85, 0.94, z0 + 0.06), (1.17, 1.15, -z0)))


def front_wheels(b, z, r, s, lod, x=0.94):
    from .wheels import well

    for sgn, part in ((-1, 1), (1, 2)):
        wheel(b, sgn * x, z, r, 0.27, part, lod, "hub", r * 0.565, (196, 198, 200))
        if lod < FAR:
            well(b, sgn * (s["W"] / 2 - 0.10), sgn * 0.60, z, r, s["arch"] - 0.004, lod)


def dump(lod):
    """Tandem dump truck."""
    c, s = cab("medium", lod, "dump", W=2.36)
    b = c.finish()
    L = 8.3
    shift(b, -L / 2 - c.z0)
    z0 = -L / 2
    r = s["r"]
    axles = [z0 + s["front"], z0 + 5.55, z0 + 6.90]
    front_wheels(b, axles[0], r, s, lod, 1.0)
    axle_pair(b, axles[1:], 1.06, r, 0.27, 3, lod)
    chassis(b, z0 + 0.9, -z0 - 0.4, 1.02, lod)
    if lod < FAR:
        b.box((0, 1.17, z0 + 5.8), (1.0, 0.32, 4.6), **STEEL)
    # Steel body, higher in front, with ribs and a hood over the cab
    d0, d1 = z0 + 3.55, -z0
    steel = dict(color=(92, 95, 98), mat=PAINT)
    x, y0, y1 = 1.22, 1.32, 2.72
    b.flat([(x, y0, d0), (x, y0, d1 - 0.1), (x, y1, d1), (x, y1, d0)], [(3, 2, 1, 0)], **steel)
    b.flat([(-x, y0, d0), (-x, y0, d1 - 0.1), (-x, y1, d1), (-x, y1, d0)], [(0, 1, 2, 3)], **steel)
    end_quad(b, d0, -x, x, y0, y1 + 0.25, steel)
    b.flat([(-x, y0, d1 - 0.1), (x, y0, d1 - 0.1), (x, y1 - 0.12, d1), (-x, y1 - 0.12, d1)], [(0, 1, 2, 3)], **steel)
    b.flat([(-x, y0, d0), (x, y0, d0), (x, y0, d1), (-x, y0, d1)], [(0, 1, 2, 3)], color=(20, 20, 21), mat=MATTE)
    load = [(-x + 0.05, y1 - 0.35, d0 + 0.05), (x - 0.05, y1 - 0.35, d0 + 0.05), (x - 0.05, y1 - 0.40, d1 - 0.1), (-x + 0.05, y1 - 0.40, d1 - 0.1), (0, y1 + 0.10, d0 + 1.5), (0, y1 + 0.05, d1 - 1.5)]
    b.flat(load, [(4, 0, 3, 5), (1, 4, 5, 2), (0, 4, 1), (5, 3, 2)], color=(132, 118, 96), mat=MATTE)
    if lod < FAR:
        b.box((0, y1 + 0.30, d0 - 0.45), (2 * x, 0.06, 1.0), **steel)
    if lod == NEAR:
        for m in (1, -1):
            for z in np.linspace(d0 + 0.25, d1 - 0.3, 7):
                b.box((m * (x + 0.045), (y0 + y1) / 2, z), (0.09, y1 - y0, 0.12), **steel)
            b.box((m * (x + 0.04), y1, (d0 + d1) / 2), (0.14, 0.14, d1 - d0), **steel)
            b.box((m * 1.02, 0.75, z0 + 3.4), (0.42, 0.52, 0.95), **ALU)
    lights_rear(b, d1 - 0.35, 1.0, 0.95, lod, wide=0.12, tall=0.10)
    flaps(b, axles[2] + 0.72, 1.0, lod)
    tall_mirrors(b, z0 + 1.86, 1.09, 1.86, lod)
    return b, dict(size=(L, 2.5, 2.98), axles=axles, r=r, track=2.12, steer=1, cabin=(z0 + 1.4, z0 + 3.2, 1.56, 2.46, 0.95), lamps=((0.88, 0.94, z0 + 0.06), (0.94, 1.0, d1 - 0.35)))


def stepvan(lod):
    """Walk-in parcel truck: plain white, with a purple and an orange stripe."""
    b = MeshBuilder(f"parcel.{lod}")
    L, w, H = 7.45, 1.14, 2.98
    z0, z1 = -L / 2, L / 2
    white = dict(color=(232, 233, 232), mat=PAINT)
    r = 0.40
    axles = [z0 + 1.05, z0 + 1.05 + 4.50]
    # Body behind a steep windscreen, short sloping bonnet in front
    open_ = [(z, r, r + 0.085) for z in axles]
    pod(b, w, z0 + 0.72, z1, 0.60, H, 0.12, 0.13, white, lod, lean=(0.42, 0.0), crown=0.03, y_cut=(1.1,), arches=open_)
    pod(b, w - 0.03, z0, z0 + 1.60, 0.40, 1.42, 0.26, 0.24, white, lod, lean=(0.24, 0.0), y_cut=(0.95,), arches=open_[:1])
    k = lambda y: z0 + 0.72 + 0.42 * (y - 0.62) / (H - 0.62)
    v = [(-1.0, 1.50, k(1.50) - 0.006), (1.0, 1.50, k(1.50) - 0.006), (0.97, 2.42, k(2.42) - 0.006), (-0.97, 2.42, k(2.42) - 0.006)]
    b.flat(v, [(1, 0, 3, 2)], **PANE)
    side_quad(b, w + 0.004, z0 + 1.62, z0 + 2.48, 1.50, 2.36, PANE)
    if lod < FAR:
        purple, orange = dict(color=(77, 20, 140), mat=PAINT), dict(color=(255, 98, 0), mat=PAINT)
        side_quad(b, w + 0.004, z0 + 2.75, z1 - 0.12, 1.66, 1.86, purple)
        side_quad(b, w + 0.004, z0 + 2.75, z1 - 0.12, 1.52, 1.62, orange)
        end_quad(b, z1 + 0.004, -0.98, 0.98, 1.66, 1.86, purple, front=False)
        end_quad(b, z1 + 0.004, -0.98, 0.98, 1.52, 1.62, orange, front=False)
        side_quad(b, w + 0.003, axles[0] + r + 0.12, axles[1] - r - 0.12, 0.60, 0.74, BLACK)
        side_quad(b, w + 0.003, axles[1] + r + 0.12, z1 - 0.08, 0.60, 0.74, BLACK)
        # Bumpers, lamps, grille
        b.box((0, 0.52, z0 - 0.05), (2.08, 0.20, 0.12), **BLACK)
        b.box((0, 0.50, z1 + 0.06), (2.16, 0.14, 0.14), **BLACK)
        g = lambda y: z0 + 0.24 * (y - 0.40) / 1.02 - 0.006
        b.flat([(-0.55, 0.70, g(0.70)), (0.55, 0.70, g(0.70)), (0.55, 1.12, g(1.12)), (-0.55, 1.12, g(1.12))], [(1, 0, 3, 2)], **BLACK)
        for m, turn in ((1, TURN_RIGHT), (-1, TURN_LEFT)):
            q = sorted((m * 0.66, m * 0.90))
            b.flat([(q[0], 0.80, g(0.80)), (q[1], 0.80, g(0.80)), (q[1], 0.98, g(0.98)), (q[0], 0.98, g(0.98))], [(1, 0, 3, 2)], **lamp(WHITE, 9.0, HEAD))
            b.flat([(q[0], 0.70, g(0.70)), (q[1], 0.70, g(0.70)), (q[1], 0.77, g(0.77)), (q[0], 0.77, g(0.77))], [(1, 0, 3, 2)], **lamp(AMBER, 2.2, turn))
    if lod == NEAR:
        for m in (1, -1):  # sliding doors, seams, rear doors
            for z in (z0 + 1.50, z0 + 2.60):
                b.box((m * (w + 0.003), 1.70, z), (0.008, 2.1, 0.014), color=(40, 40, 41), mat=MATTE)
        b.box((0, 1.75, z1 + 0.004), (0.014, 2.1, 0.008), color=(40, 40, 41), mat=MATTE)
        for y in (0.72, 1.35, 2.70):
            b.box((0, y, z1 + 0.004), (2.0, 0.012, 0.008), color=(60, 60, 61), mat=MATTE)
        b.beam((-0.8, 1.56, k(1.56) - 0.03), (-0.1, 1.62, k(1.62) - 0.03), 0.02, 0.015, **BLACK)
    lights_rear(b, z1 + 0.004, 1.08, 0.86, lod, amber=True, wide=0.13, tall=0.13)
    markers(b, z1 + 0.004, (-0.25, 0, 0.25), H - 0.12, RED, False, lod)
    markers(b, z0 + 1.10, (-0.8, -0.2, 0, 0.2, 0.8), H - 0.13, AMBER, True, lod)
    tall_mirrors(b, z0 + 1.20, w, 1.85, lod)
    from .wheels import well

    for sgn in (-1, 1):
        wheel(b, sgn * 0.98, axles[0], r, 0.24, 1 if sgn < 0 else 2, lod, "hub", r * 0.6, (214, 215, 214))
    axle_pair(b, axles[1:], 0.98, r, 0.22, 3, lod, color=(214, 215, 214))
    return b, dict(size=(L, 2 * w, H), axles=axles, r=r, track=1.96, steer=1, cabin=(z0 + 0.8, z0 + 2.7, 1.5, 2.5, 1.05), lamps=((0.78, 0.89, z0), (1.02, 0.92, z1)))


# Buses ------------------------------------------------------------------------------------------------------------------


def citybus(lod):
    """A 40 ft low-floor bus as MATA runs them in 2026: white, a black band of windows, black front, a bicycle rack."""
    b = MeshBuilder(f"citybus.{lod}")
    L, w, H = 12.35, 1.295, 3.12
    z0, z1 = -L / 2, L / 2
    r = 0.485
    axles = [z0 + 2.72, z0 + 2.72 + 7.09]
    white = BODY
    pod(b, w, z0, z1, 0.33, H, 0.20, 0.17, white, lod, lean=(0.10, 0.03), crown=0.05, y_cut=(1.10, 2.55), arches=[(z, r, 0.575) for z in axles])
    f = lambda y: z0 + 0.10 * (y - 0.33) / (H - 0.33) - 0.008
    e = lambda y: z1 - 0.03 * (y - 0.33) / (H - 0.33) + 0.008
    # Windscreen and the sign above it
    v = [(-1.10, 1.02, f(1.02)), (1.10, 1.02, f(1.02)), (1.10, 2.45, f(2.45)), (-1.10, 2.45, f(2.45))]
    b.flat(v, [(1, 0, 3, 2)], **PANE)
    v = [(-1.02, 2.50, f(2.50)), (1.02, 2.50, f(2.50)), (1.02, 2.86, f(2.86)), (-1.02, 2.86, f(2.86))]
    b.flat(v, [(1, 0, 3, 2)], **GLOSS)
    # The black band of windows, on the kerb side broken by two doors
    band = dict(color=(13, 13, 14), mat=PAINT)
    y0, y1 = 1.26, 2.52
    for m in (1, -1):
        a, c = z0 + (1.62 if m > 0 else 0.45), z1 - 1.05
        q = [(m * (w + 0.004), y0, a), (m * (w + 0.004), y0, c), (m * (w + 0.004), y1, c), (m * (w + 0.004), y1, a)]
        b.flat(q, [(3, 2, 1, 0) if m > 0 else (0, 1, 2, 3)], **(band if lod < FAR else PANE))
        if lod < FAR:
            zs = np.linspace(a + 0.05, c - 0.05, 8 if lod == NEAR else 4)
            for s0, s1 in zip(zs[:-1], zs[1:]):
                if m > 0 and lod == NEAR and s0 < z0 + 6.95 < s1 + 0.2 and s1 > z0 + 5.9:
                    pass
                q = [(m * (w + 0.007), y0 + 0.06, s0 + 0.05), (m * (w + 0.007), y0 + 0.06, s1 - 0.05), (m * (w + 0.007), y1 - 0.06, s1 - 0.05), (m * (w + 0.007), y1 - 0.06, s0 + 0.05)]
                b.flat(q, [(3, 2, 1, 0) if m > 0 else (0, 1, 2, 3)], light=0.014, prog=TAIL, **PANE)
    # Doors on the right: front and middle
    for z, wide in ((z0 + 0.98, 1.05), (z0 + 6.95, 1.15)):
        q = [(w + 0.010, 0.40, z - wide / 2), (w + 0.010, 0.40, z + wide / 2), (w + 0.010, 2.46, z + wide / 2), (w + 0.010, 2.46, z - wide / 2)]
        b.flat(q, [(3, 2, 1, 0)], **band)
        if lod == NEAR:
            for s in (-1, 1):
                q = [(w + 0.013, 0.52, z + s * wide / 4 - wide / 4 + 0.05), (w + 0.013, 0.52, z + s * wide / 4 + wide / 4 - 0.05), (w + 0.013, 2.38, z + s * wide / 4 + wide / 4 - 0.05), (w + 0.013, 2.38, z + s * wide / 4 - wide / 4 + 0.05)]
                b.flat(q, [(3, 2, 1, 0)], light=0.012, prog=TAIL, **PANE)
    if lod < FAR:
        # Black bumper, lamps; rear: engine grille, high window
        pod(b, w + 0.02, z0 - 0.10, z0 + 0.9, 0.30, 0.62, 0.22, 0.03, BLACK, lod, floor=False)
        pod(b, w + 0.02, z1 - 0.5, z1 + 0.08, 0.36, 0.64, 0.16, 0.03, BLACK, lod, floor=False)
        for m, turn in ((1, TURN_RIGHT), (-1, TURN_LEFT)):
            for x, k in ((0.74, 0), (0.95, 0), (1.13, 1)):
                q = sorted((m * (x - 0.08), m * (x + 0.08)))
                b.flat([(q[0], 0.72, f(0.72) - 0.004), (q[1], 0.72, f(0.72) - 0.004), (q[1], 0.88, f(0.88) - 0.004), (q[0], 0.88, f(0.88) - 0.004)], [(1, 0, 3, 2)], **(lamp(AMBER, 2.4, turn) if k else lamp(WHITE, 9.0, HEAD)))
            for y, kw in ((0.86, lamp(RED, 2.8, BRAKE)), (1.06, lamp(AMBER, 2.4, turn)), (1.26, lamp(RED, 0.5, TAIL))):
                q = sorted((m * 1.00, m * 1.16))
                b.flat([(q[0], y, e(y) + 0.004), (q[1], y, e(y) + 0.004), (q[1], y + 0.16, e(y) + 0.004), (q[0], y + 0.16, e(y) + 0.004)], [(0, 1, 2, 3)], **kw)
        b.flat([(-0.85, 0.72, e(0.72)), (0.85, 0.72, e(0.72)), (0.85, 1.42, e(1.42)), (-0.85, 1.42, e(1.42))], [(0, 1, 2, 3)], color=(196, 198, 198), mat=PAINT)
        b.flat([(-0.95, 1.55, e(1.55)), (0.95, 1.55, e(1.55)), (0.95, 2.35, e(2.35)), (-0.95, 2.35, e(2.35))], [(0, 1, 2, 3)], color=(40, 41, 42), mat=MATTE)
        # Air conditioning on the roof
        pod(b, 0.95, z1 - 3.4, z1 - 0.7, H + 0.02, H + 0.24, 0.10, 0.08, dict(color=(214, 215, 214), mat=PAINT), lod, floor=False)
    if lod == NEAR:
        for y in np.arange(1.64, 2.3, 0.085):  # louvres
            b.box((0, y, e(y) + 0.008), (1.8, 0.018, 0.012), color=(70, 71, 72), mat=PAINT)
        # Folding rack for two bicycles
        for x in (-0.62, -0.2, 0.2, 0.62):
            b.beam((x, 0.52, z0 - 0.10), (x, 0.60, z0 - 0.62), 0.03, 0.03, color=(40, 41, 42), mat=PAINT)
        b.beam((-0.70, 0.60, z0 - 0.62), (0.70, 0.60, z0 - 0.62), 0.035, 0.035, color=(40, 41, 42), mat=PAINT)
        b.beam((-0.70, 0.56, z0 - 0.35), (0.70, 0.56, z0 - 0.35), 0.03, 0.03, color=(40, 41, 42), mat=PAINT)
        for x in (-0.55, 0.05):
            b.beam((x, 1.10, f(1.10) - 0.03), (x + 0.45, 1.75, f(1.75) - 0.03), 0.022, 0.016, **BLACK)
        for m in (1, -1):  # rubber edge around the wheel openings
            for z in axles:
                b.tube([(m * (w + 0.006), max(r + 0.59 * np.sin(t), 0.34), z + 0.59 * np.cos(t)) for t in np.linspace(0, np.pi, 11)], 0.022, sides=4, caps=False, color=(16, 16, 17), mat=RUBBER)
    # Destination signs, amber: the letters are drawn by the shader over this strip
    s0 = lamp((255, 150, 24), 0.9, TAIL)
    if lod < FAR:
        v = [(-0.86, 2.58, f(2.58) - 0.004), (0.86, 2.58, f(2.58) - 0.004), (0.86, 2.79, f(2.79) - 0.004), (-0.86, 2.79, f(2.79) - 0.004)]
        b.flat(v, [(1, 0, 3, 2)], part=20, **s0)
        q = [(w + 0.016, 2.58, z0 + 1.75), (w + 0.016, 2.58, z0 + 2.75), (w + 0.016, 2.74, z0 + 2.75), (w + 0.016, 2.74, z0 + 1.75)]
        b.flat(q, [(3, 2, 1, 0)], part=20, **s0)
        q = [(-0.30, 2.62, e(2.62) + 0.002), (0.30, 2.62, e(2.62) + 0.002), (0.30, 2.82, e(2.82) + 0.002), (-0.30, 2.82, e(2.82) + 0.002)]
        b.flat(q, [(0, 1, 2, 3)], part=20, **s0)
    markers(b, z0 + 0.09, (-0.8, -0.2, 0, 0.2, 0.8), 2.98, AMBER, True, lod)
    markers(b, z1 - 0.02, (-0.8, -0.2, 0, 0.2, 0.8), 2.98, RED, False, lod)
    tall_mirrors(b, z0 - 0.05, w - 0.05, 2.05, lod)
    axle_pair(b, axles[:1], 1.12, r, 0.28, 1, lod, dual=False)
    axle_pair(b, axles[1:], 1.12, r, 0.28, 3, lod)
    return b, dict(size=(L, 2 * w, H), axles=axles, r=r, track=2.24, steer=1, cabin=(z0 + 0.1, z1 - 1.0, 1.26, 2.52, 1.25), lamps=((0.85, 0.80, z0), (1.08, 0.94, z1)))


def schoolbus(lod):
    """Yellow school bus with a bonnet."""
    b = MeshBuilder(f"schoolbus.{lod}")
    L, w, H = 11.0, 1.22, 3.10
    z0, z1 = -L / 2, L / 2
    r = 0.485
    axles = [z0 + 0.95, z0 + 0.95 + 6.55]
    yellow, black = dict(color=(246, 166, 0), mat=PAINT), dict(color=(18, 18, 19), mat=PAINT)
    d0 = z0 + 1.75
    pod(b, w, d0, z1, 0.62, H, 0.10, 0.34, yellow, lod, lean=(0.10, 0.02), crown=0.04, y_cut=(1.10, 1.72, 2.44), arches=[(axles[1], r, 0.58)])
    pod(b, 1.09, z0 + 0.10, d0 + 0.10, 0.50, 1.62, 0.28, 0.20, yellow, lod, lean=(0.16, 0.0), y_cut=(1.10,), arches=[(axles[0], r, 0.58)])
    g = lambda y: z0 + 0.10 + 0.16 * (y - 0.50) / 1.12 - 0.006
    f = lambda y: d0 + 0.10 * (y - 0.62) / (H - 0.62) - 0.006
    b.flat([(-0.98, 1.66, f(1.66)), (0.98, 1.66, f(1.66)), (0.98, 2.50, f(2.50)), (-0.98, 2.50, f(2.50))], [(1, 0, 3, 2)], **PANE)
    n = 11 if lod == NEAR else 5
    for m in (1, -1):
        zs = np.linspace(d0 + (1.15 if m > 0 else 0.35), z1 - 0.35, n + 1) if lod < FAR else np.array([d0 + 0.4, z1 - 0.4])
        for a, c in zip(zs[:-1], zs[1:]):
            q = [(m * (w + 0.004), 1.76, a + 0.05), (m * (w + 0.004), 1.76, c - 0.05), (m * (w + 0.004), 2.42, c - 0.05), (m * (w + 0.004), 2.42, a + 0.05)]
            b.flat(q, [(3, 2, 1, 0) if m > 0 else (0, 1, 2, 3)], **PANE)
        if lod < FAR:
            for y in (0.86, 1.22, 1.56):  # rub rails
                gap = np.sqrt(max(0.58**2 - max(y - r, 0) ** 2, 0)) + 0.03 if y < 1.05 else 0.0
                side_quad(b, w + 0.012, d0 + 1.05, axles[1] - gap, y, y + 0.055, black)
                side_quad(b, w + 0.012, axles[1] + gap, z1 - 0.12, y, y + 0.055, black)
    if lod < FAR:
        q = [(w + 0.008, 0.70, d0 + 0.18), (w + 0.008, 0.70, d0 + 1.02), (w + 0.008, 2.46, d0 + 1.02), (w + 0.008, 2.46, d0 + 0.18)]
        b.flat(q, [(3, 2, 1, 0)], **PANE)
        b.box((0, 0.56, z0 + 0.05), (2.30, 0.26, 0.12), **black)
        b.box((0, 0.60, z1 + 0.08), (2.36, 0.26, 0.14), **black)
        b.flat([(-0.52, 0.72, g(0.72)), (0.52, 0.72, g(0.72)), (0.52, 1.30, g(1.30)), (-0.52, 1.30, g(1.30))], [(1, 0, 3, 2)], **black)
        for m, turn in ((1, TURN_RIGHT), (-1, TURN_LEFT)):
            q = sorted((m * 0.62, m * 0.86))
            b.flat([(q[0], 0.86, g(0.86)), (q[1], 0.86, g(0.86)), (q[1], 1.06, g(1.06)), (q[0], 1.06, g(1.06))], [(1, 0, 3, 2)], **lamp(WHITE, 9.0, HEAD))
            b.flat([(q[0], 1.12, g(1.12)), (q[1], 1.12, g(1.12)), (q[1], 1.20, g(1.20)), (q[0], 1.20, g(1.20))], [(1, 0, 3, 2)], **lamp(AMBER, 2.2, turn))
            # Warning lamps above the windows, off while it drives
            for x, col in ((0.74, (150, 88, 12)), (0.96, (120, 14, 12))):
                b.box((m * x, 2.78, f(2.78) - 0.02), (0.18, 0.18, 0.06), **black)
                b.box((m * x, 2.78, f(2.78) - 0.05), (0.13, 0.13, 0.02), color=col, mat=PAINT)
                b.box((m * x, 2.74, z1 + 0.0), (0.18, 0.18, 0.06), **black)
                b.box((m * x, 2.74, z1 + 0.035), (0.13, 0.13, 0.02), color=col, mat=PAINT)
        end_quad(b, z1 - 0.006, -0.42, 0.42, 1.55, 2.30, PANE, front=False)
        for m in (1, -1):
            q = sorted((m * 0.55, m * 0.98))
            end_quad(b, z1 - 0.006, q[0], q[1], 1.70, 2.30, PANE, front=False)
    if lod == NEAR:
        b.text("SCHOOL BUS", (0, 2.70, f(2.8) - 0.014), right=(-1, 0, 0), up=(0, 1, 0), cap=0.125, font="archivo-black", depth=0.004, curve=2, **black)
        b.text("SCHOOL BUS", (0, 2.60, z1 + 0.002), right=(1, 0, 0), up=(0, 1, 0), cap=0.125, font="archivo-black", depth=0.004, curve=2, **black)
        # Stop arm folded to the left side
        b.box((-w - 0.05, 1.45, d0 + 0.9), (0.03, 0.44, 0.44), color=(186, 20, 18), mat=PAINT)
        for m in (1, -1):
            b.beam((m * 0.9, 1.55, z0 + 0.35), (m * 1.02, 1.95, z0 + 0.25), 0.02, 0.02, **black)
            b.box((m * 1.04, 2.02, z0 + 0.22), (0.18, 0.26, 0.06), **black)
    lights_rear(b, z1 - 0.004, 1.12, 1.12, lod, amber=True, wide=0.17, tall=0.17)
    markers(b, d0 + 0.10, (-0.8, -0.2, 0, 0.2, 0.8), H - 0.20, AMBER, True, lod)
    markers(b, z1 - 0.02, (-0.8, -0.2, 0, 0.2, 0.8), H - 0.20, RED, False, lod)
    tall_mirrors(b, d0 - 0.05, w, 1.95, lod)
    axle_pair(b, axles[:1], 0.93, r, 0.26, 1, lod, dual=False, color=(30, 30, 31))
    axle_pair(b, axles[1:], 1.02, r, 0.25, 3, lod, color=(30, 30, 31))
    return b, dict(size=(L, 2 * w, H), axles=axles, r=r, track=2.0, steer=1, cabin=(d0, z1 - 0.3, 1.7, 2.45, 1.15), lamps=((0.74, 0.96, z0 + 0.1), (1.03, 1.2, z1)))


# Emergency services --------------------------------------------------------------------------------------------------------


def ambulance(lod):
    """Van front with a square module, white with a red band."""
    s = dict(L=2.95, wb=99, cr=0.10, H=2.18, tyre=0.24, cabin=dict(base=(0.70, 1.06, 2.86, 2.92), roof=(1.62, 1.76, 2.80, 2.88), wbase=(0.985, 0.985), wroof=(0.840, 0.840), lid=0.075, bow=0.030, panes=[(0.10, 0.62)], glasstop=0.90, cowl=0.03, arc=[(0, -0.06), (0.3, 0.0), (1, 0.0)], backlight=False, nr=9.0),
             tail=[(0.3, 0.0), (3.0, 0.0)], top=[(0, 0.985), (0.18, 1.060), (0.5, 1.160), (0.95, 1.270), (2.95, 1.300)], doors=([(1.30, -0.12), (2.34, 0.0)], [(2.14, 1.06)]))
    from .saloon import SPECS

    s = dict(SPECS["van"], **s)
    c = Car(f"ambulance.{lod}", lod, **s)
    c.shell()
    D = c.rim_[:, 2] - c.z0
    front = [i for i, (k, v) in enumerate(c.st) if D[i] < s["cabin"]["base"][1] + 0.12 and k != "R"]
    c.cap(0, front[-1] + 1, lambda z: 0.045 * np.clip((z - c.z0) / 0.45, 0, 1) ** 0.6)
    c.glasshouse()
    face(c)
    c.floor()
    wipers(c)
    doors(c, *s["doors"])
    c.wheels("hub", (200, 202, 204), 0.24)
    b = c.finish()
    L = 6.95
    shift(b, -L / 2 - c.z0)
    z0 = -L / 2
    r = s["r"]
    axles = [z0 + s["front"], z0 + 5.05]
    pod(b, 1.20, z0 + 2.70, -z0, 0.56, 2.86, 0.06, 0.05, BODY, lod, y_cut=(0.95,), arches=[(axles[1], r, r + 0.075)])
    red = dict(color=(176, 20, 24), mat=PAINT)
    if lod < FAR:
        side_quad(b, 1.204, z0 + 2.74, -z0 - 0.04, 1.42, 1.62, red)
        side_quad(b, 1.204, z0 + 2.74, -z0 - 0.04, 1.34, 1.38, dict(color=(28, 48, 110), mat=PAINT))
        end_quad(b, -z0 + 0.004, -1.16, 1.16, 1.42, 1.62, red, front=False)
        for m in (1, -1):
            q = sorted((m * 0.12, m * 0.66))
            end_quad(b, -z0 + 0.005, q[0], q[1], 1.75, 2.35, PANE, front=False)
        side_quad(b, 1.205, z0 + 3.35, z0 + 3.95, 1.80, 2.30, PANE)
        b.box((0, 0.50, -z0 + 0.12), (2.2, 0.12, 0.30), **ALU)
        # Lamps along the top edge; they flash while the siren is on
        for m in (1, -1):
            for z in np.linspace(z0 + 2.95, -z0 - 0.25, 4):
                b.box((m * 1.205, 2.68, z), (0.03, 0.14, 0.26), color=(196, 22, 20), mat=LAMP, light=2.0, prog=TURN_LEFT if m > 0 else TURN_RIGHT, part=21)
            for x in (0.35, 0.85):
                b.box((m * x, 2.70, z0 + 2.69), (0.24, 0.12, 0.03), color=(196, 22, 20), mat=LAMP, light=2.0, prog=TURN_LEFT if m > 0 else TURN_RIGHT, part=21)
                b.box((m * x, 2.70, -z0 + 0.01), (0.24, 0.12, 0.03), color=(196, 22, 20), mat=LAMP, light=2.0, prog=TURN_LEFT if m > 0 else TURN_RIGHT, part=21)
    lights_rear(b, -z0 + 0.004, 1.14, 0.90, lod, amber=True, wide=0.14, tall=0.14)
    axle_pair(b, axles[1:], 0.98, r, 0.22, 3, lod)
    tall_mirrors(b, z0 + 1.55, 1.0, 1.55, lod)
    return b, dict(size=(L, 2.4, 2.86), axles=axles, r=r, track=1.86, steer=1, cabin=(z0 + 0.8, z0 + 2.75, 1.3, 2.15, 0.93), lamps=((0.82, 0.92, z0 + 0.1), (1.07, 0.97, -z0)))


def police(lod):
    """Patrol car on the crossover body: white with a blue band, bar of lamps on the roof, push bar in front."""
    from . import saloon

    b, c = saloon.car("crossover", lod, wheels="steel", rim=(44, 45, 47), name_="police", rail=None)
    s = c.s
    band = dict(color=(20, 52, 130), mat=PAINT)
    if lod < FAR:
        z = [c.z0 + d for d in (1.36, 1.8, 2.4, 3.0, 3.42)]
        sk = Skin(middle=c.inside)
        for y0, y1, look in ((0.80, 0.95, band), (0.755, 0.785, dict(color=(206, 160, 44), mat=PAINT))):
            P = np.stack([np.stack([c.plan("S", q, y) for q in z]) + np.array([0.005, 0, 0]) for y in (y0, y1)])
            sk.grid(P, mirror=True, **look)
        sk.write(b)
        y, zc = c.H + 0.045, c.z0 + 2.55
        b.box((0, y - 0.03, zc), (1.10, 0.03, 0.20), color=(20, 20, 21), mat=PAINT)
        for k, x in enumerate(np.linspace(-0.47, 0.47, 8)):
            col = (28, 60, 230) if x < 0 else (226, 20, 24)
            b.box((x, y + 0.02, zc), (0.115, 0.07, 0.26), color=col, mat=LAMP, light=3.0, prog=TURN_LEFT if k % 2 else TURN_RIGHT, part=21)
    if lod == NEAR:
        for x in (-0.24, 0.24):
            b.beam((x, 0.42, c.z0 - 0.05), (x, 0.98, c.z0 - 0.02), 0.05, 0.05, **BLACK)
        for y in (0.50, 0.90):
            b.beam((-0.42, y, c.z0 - 0.06), (0.42, y, c.z0 - 0.06), 0.05, 0.05, **BLACK)
        x = float(c.half(np.array(c.z0 + 1.62), np.array(1.08)))
        b.tube([(-x - 0.03, 1.20, c.z0 + 1.66), (-x - 0.10, 1.26, c.z0 + 1.52)], 0.06, sides=8, **CHROME)  # spot lamp
    return b, c
