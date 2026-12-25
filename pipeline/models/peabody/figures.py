"""People for places where a crowd belongs to the building: in the seats, round a fire, on the ice.

A figure is (corners, normals, triangles, worn): corners as (right, up, back) in metres, facing -back, and for every corner
what is worn there: 0 coat, 1 trousers, 2 skin, 3 hair or cap, 4 boots. Those in the seats are simple because there are two
thousand of them, those one can walk up to are rounder."""
from kit import *

SHIRTS = [(150, 30, 36), (150, 30, 36), (166, 44, 44), (198, 194, 186), (206, 202, 196), (112, 114, 118), (38, 46, 78), (30, 31, 34), (118, 146, 176), (66, 88, 66), (176, 156, 106), (84, 66, 90)]
COATS = [(30, 31, 34), (30, 31, 34), (34, 36, 42), (48, 50, 54), (40, 48, 68), (40, 48, 68), (84, 86, 88), (62, 64, 50), (104, 82, 60), (112, 36, 40), (150, 134, 110), (176, 172, 164), (66, 88, 112)]
TROUSERS = [(56, 68, 92), (44, 52, 72), (138, 122, 98), (34, 34, 38), (96, 96, 98)]
SKIN = [(212, 172, 142), (190, 142, 110), (152, 104, 76), (112, 74, 54), (84, 56, 42), (68, 46, 36)]
HAIR = [(26, 22, 20), (26, 22, 20), (34, 28, 25), (52, 38, 28), (100, 74, 50), (128, 124, 120), (140, 28, 34), (140, 28, 34), (30, 36, 60)]
COAT, LEGS, BARE, TOP, BOOT = range(5)


class Body:
    """Collects the tubes a figure is made of."""

    def __init__(self):
        self.p, self.n, self.t, self.worn = [], [], [], []

    def limb(self, path, sides, end=False, turn=0.0, back=None):
        """A tube through (right, up, back, half width, half depth, worn). Two points at one place make a sharp edge between two
        colours. end: closes the far end. back: what is worn there on the half that looks backwards."""
        path = [tuple(q) for q in path]
        at = np.array([q[:3] for q in path], float)
        a = np.arange(sides) * 2 * np.pi / sides + turn
        first = sum(map(len, self.p))
        for k, (_, _, _, w, d, worn) in enumerate(path):
            before = next((at[i] for i in range(k, -1, -1) if np.linalg.norm(at[i] - at[k]) > 1e-6), at[k])
            after = next((at[i] for i in range(k, len(at)) if np.linalg.norm(at[i] - at[k]) > 1e-6), at[k])
            t = (after - before) / np.linalg.norm(after - before)
            s = np.array([1.0, 0, 0]) - t * t[0]
            s /= np.linalg.norm(s)
            v = np.cross(s, t)
            self.p.append(at[k] + np.outer(np.sin(a) * w, s) - np.outer(np.cos(a) * d, v))
            self.n.append(np.outer(np.sin(a) / w, s) - np.outer(np.cos(a) / d, v))
            self.worn.append([back if back is not None and k > 1 and -np.cos(q) > 0.3 else worn for q in a])
        for k in range(len(path) - 1):
            if np.linalg.norm(at[k + 1] - at[k]) < 1e-6 and path[k][3] >= path[k + 1][3]:
                continue  # nothing to see between a sleeve and the hand in it
            for i in range(sides):
                q = [first + k * sides + i, first + k * sides + (i + 1) % sides, first + (k + 1) * sides + (i + 1) % sides, first + (k + 1) * sides + i]
                self.t.extend([(q[0], q[1], q[2]), (q[0], q[2], q[3])])
        if end:
            top = first + len(path) * sides
            self.p.append(at[-1:] + t * min(path[-1][3], path[-1][4]) * 0.5), self.n.append(t[None]), self.worn.append([path[-1][5]])
            self.t.extend([(top - sides + i, top - sides + (i + 1) % sides, top) for i in range(sides)])

    def head(self, x, y, z, tall=1.0, sides=6):
        """Neck, face and hair or cap over a point between the shoulders."""
        if sides < 8:
            self.limb([(x, y, z, 0.05, 0.055, BARE), (x, y + 0.09 * tall, z + 0.01, 0.078, 0.096, BARE), (x, y + 0.19 * tall, z + 0.02, 0.076, 0.092, TOP)], sides, True, np.pi / 6)
            return
        h = lambda up_, back, w, d, worn: (x, y + up_ * tall, z + back, w, d, worn)
        self.limb([h(0, 0, 0.05, 0.055, BARE), h(0.07, -0.012, 0.056, 0.072, BARE), h(0.12, 0.0, 0.072, 0.09, BARE), h(0.17, 0.004, 0.076, 0.094, BARE)], sides, back=TOP)
        self.limb([h(0.155, 0.006, 0.084, 0.102, TOP), h(0.21, 0.01, 0.08, 0.098, TOP), h(0.255, 0.014, 0.052, 0.066, TOP)], sides, True)

    def leg(self, hip, knee, foot, sides=6):
        """From the hip down to a boot that points forward."""
        self.limb([(*hip, 0.095, 0.11, LEGS), (*knee, 0.066, 0.076, LEGS), (foot[0], foot[1] + 0.13, foot[2], 0.058, 0.066, LEGS), (foot[0], foot[1] + 0.13, foot[2], 0.05, 0.058, BOOT), (foot[0], foot[1] + 0.05, foot[2], 0.046, 0.056, BOOT)], sides)
        self.limb([(foot[0], foot[1] + 0.045, foot[2] + 0.075, 0.036, 0.04, BOOT), (foot[0], foot[1] + 0.055, foot[2] - 0.05, 0.046, 0.05, BOOT), (foot[0], foot[1] + 0.034, foot[2] - 0.17, 0.038, 0.03, BOOT)], 5, True)

    def arm(self, shoulder, elbow, hand, sides=5):
        w = np.asarray(elbow, float) + (np.asarray(hand, float) - elbow) * 0.86
        self.limb([(shoulder[0] * 0.72, shoulder[1] + 0.035, shoulder[2], 0.025, 0.03, COAT), (*shoulder, 0.058, 0.062, COAT), (*elbow, 0.05, 0.056, COAT), (*w, 0.044, 0.048, COAT), (*w, 0.03, 0.034, BARE), (*hand, 0.032, 0.04, BARE)], sides, True)

    def done(self):
        n = np.concatenate(self.n)
        return np.concatenate(self.p), n / np.linalg.norm(n, axis=1)[:, None], np.array(self.t)[:, ::-1], np.concatenate(self.worn)


def sitting(tall, side, forward):
    """Somebody on a folding seat. side and forward: how far the head leans, metres."""
    b, x, z = Body(), side, forward
    b.limb([(0, 0.44, 0.02, 0.17, 0.12, COAT), (x * 0.4, 0.78 * tall, 0.04 + z * 0.4, 0.19, 0.12, COAT), (x * 0.7, 0.97 * tall, 0.05 + z * 0.7, 0.2, 0.09, COAT), (x * 0.8, 1.05 * tall, 0.05 + z * 0.8, 0.06, 0.055, COAT)], 6)
    b.head(x, 1.06 * tall, 0.02 + z, tall)
    for e in (-0.1, 0.1):
        b.limb([(e * 1.4, 0.05, -0.46, 0.05, 0.08, LEGS), (e * 1.5, 0.47, -0.42, 0.075, 0.085, LEGS), (e, 0.5, 0.0, 0.1, 0.1, LEGS)], 4, turn=np.pi / 4)
    return b.done()


def resting(side=0.0, forward=0.0):
    """Somebody in a coat, leaning back in a low chair with the hands on their knees."""
    b, x, z = Body(), side, forward
    b.limb([(0, 0.40, 0.03, 0.19, 0.16, COAT), (0, 0.52, 0.06, 0.18, 0.15, COAT), (x * 0.4, 0.78, 0.13 + z * 0.4, 0.2, 0.14, COAT), (x * 0.7, 0.96, 0.17 + z * 0.7, 0.2, 0.115, COAT), (x * 0.8, 1.05, 0.18 + z * 0.8, 0.12, 0.085, COAT), (x * 0.9, 1.1, 0.18 + z * 0.9, 0.07, 0.065, COAT)], 8)
    b.head(x, 1.09, 0.17 + z, 1.0, 8)
    for e in (-1, 1):
        b.leg((0.1 * e, 0.46, 0.0), (0.13 * e, 0.55, -0.44), (0.14 * e, 0.12, -0.56))
        b.arm((0.2 * e + x * 0.7, 0.99, 0.16 + z * 0.7), (0.29 * e, 0.72, 0.1), (0.15 * e, 0.63, -0.3))
    return b.done()


def standing(step=0.0, reach=0.0):
    """Somebody on their feet in a winter coat. step: how far one foot is before the other; reach: how far a hand is held out."""
    b = Body()
    for e, s in ((-1, step), (1, -step)):
        b.leg((0.09 * e, 0.88, 0.0), (0.1 * e, 0.49, -0.05 - s * 0.3), (0.1 * e, 0.0, -s * 0.5))
    b.limb([(0, 0.68, 0.01, 0.2, 0.16, COAT), (0, 0.98, 0.0, 0.176, 0.136, COAT), (0, 1.2, 0.0, 0.2, 0.136, COAT), (0, 1.36, 0.0, 0.2, 0.115, COAT), (0, 1.45, 0.005, 0.125, 0.085, COAT), (0, 1.52, 0.0, 0.074, 0.072, COAT)], 8)
    for e, r, s in ((-1, reach, step), (1, 0.0, -step)):  # arms swing against the legs
        b.arm((0.205 * e, 1.4, 0.0), (0.27 * e, 1.13, 0.05 + s * 0.2 - 0.12 * r), (0.25 * e, 0.86 + 0.22 * r, -0.05 + s * 0.45 - 0.42 * r))
    b.head(0.0, 1.5, 0.0, 1.0, 8)
    return b.done()


HIP = 0.86  # metres above the ice


def leaning():
    """A skater without legs, which src/world/Skaters.ts moves by themselves: bent forward, arms held out for balance."""
    b = Body()
    b.limb([(0, 0.76, 0.05, 0.19, 0.155, COAT), (0, 0.9, 0.03, 0.18, 0.15, COAT), (0, 1.12, -0.05, 0.19, 0.135, COAT), (0, 1.32, -0.13, 0.2, 0.115, COAT), (0, 1.41, -0.16, 0.125, 0.085, COAT), (0, 1.48, -0.19, 0.074, 0.072, COAT)], 8)
    for e, f in ((-1, -0.3), (1, 0.16)):
        b.arm((0.205 * e, 1.36, -0.14), (0.35 * e, 1.14, -0.1 + 0.3 * f), (0.45 * e, 0.96, -0.16 + f))
    b.head(0.0, 1.46, -0.19, 1.0, 8)
    return b.done()


def striding():
    """One leg from the hip, which is its zero, to the skate."""
    b = Body()
    b.leg((0, 0.04, 0.0), (0, -0.38, -0.06), (0, 0.03 - HIP, 0.03))
    b.limb([(0, 0.012 - HIP, 0.13, 0.005, 0.02, 5), (0, 0.012 - HIP, -0.17, 0.005, 0.02, 5)], 4, True)
    return b.done()


def put(b, body, at, facing, y, colors, ao=0.85):
    """One figure into a mesh. at: plan point; facing: unit vector it looks along; colors: what is worn, by code."""
    p, n, t, worn = body
    o = -np.asarray(facing, float)
    r = np.array([-o[1], o[0]])
    here = lambda q: np.outer(q[:, 0], r) + np.outer(q[:, 2], o)
    a, d = here(p) + at, here(n)
    b.add(np.stack([a[:, 0], y + p[:, 1], -a[:, 1]], 1), np.stack([d[:, 0], n[:, 1], -d[:, 1]], 1), t, color=np.array(colors, float)[worn], ao=ao)
