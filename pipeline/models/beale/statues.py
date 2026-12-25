"""Three bronzes of the street as soft shapes: a trumpeter, a singer with a guitar and a woman of the 1890s.

They stand where the statues of W. C. Handy, Elvis Presley and Ida B. Wells stand and have their size and bearing, but are
poses of our own: the real ones are the work of living sculptors or of their heirs. The tools come from the stone
figures of the courthouse.
"""
import functools
import importlib.util
from pathlib import Path

import numpy as np

from mesh_format import METAL

_spec = importlib.util.spec_from_file_location("stone_figures", Path(__file__).resolve().parents[1] / "civic" / "figures.py")
F = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(F)
soft, limb, ball, brick, spin, ramp = F.soft, F.limb, F.ball, F.brick, F.spin, F.ramp
BRONZE = (74, 60, 48)


def suited(p, knees, feet, arm, turn=(0, 0, 0), wide=1.0, hem=0.79, seed=0.0, hair="short", toes=(0.0, 0.0)):
    """A man in a jacket and wide trousers. knees, feet, arm: right first, then left."""
    x, y, z = p[..., 0], p[..., 1], p[..., 2]
    chest = soft(limb(p, (0, 1.02, 0), (0, 1.24, 0), 0.142, 0.158, (1.05, 1, 0.74)), limb(p, (0, 1.24, 0), (0, 1.37, -0.01), 0.16, 0.142, (1.16, 1, 0.74)), 0.05)
    chest = soft(chest, limb(p, (-0.155, 1.425, -0.015), (0.155, 1.425, -0.015), 0.064, 0.064), 0.05)
    skirt = limb(p, (0, 1.06, 0), (0, hem - 0.06, 0), 0.142, 0.178, (1.08, 1, 0.82)) - 0.008 * np.sin(x * 46 + 3 * np.sin(y * 9 + seed))
    coat = soft(chest, np.maximum(skirt, hem - y + 0.03 * np.abs(x)), 0.03)
    v = np.abs(x) - (y - 1.17) * 0.34  # the open collar with its lapels
    front = ramp(0.03, 0.07, z)
    coat = coat + 0.013 * (1 - ramp(-0.004, 0.004, v)) * front * ramp(1.16, 1.2, y)
    coat = coat - 0.009 * np.exp(-(((v - 0.026) / 0.018) ** 2)) * front * ramp(1.15, 1.2, y)
    coat = coat + 0.010 * np.exp(-((x / 0.007) ** 2)) * front * (1 - ramp(1.15, 1.18, y))
    coat = coat - 0.006 * np.sin((y * 0.8 + np.abs(x) * 0.7) * 58 + seed) * ramp(0.92, 1.0, y) * (1 - ramp(1.12, 1.2, y))
    legs = np.full(p.shape[:-1], 9.0)
    for s, k, f, toe in ((-1, *map(np.asarray, (knees[0], feet[0])), toes[0]), (1, *map(np.asarray, (knees[1], feet[1])), toes[1])):
        k, f = np.asarray(k, float), np.asarray(f, float)
        g = limb(p, (0.085 * s, 0.93, 0.0), k, 0.102, 0.082 * wide)
        g = soft(g, limb(p, k, f + [0, 0.09, 0], 0.08 * wide, 0.082 * wide), 0.05)
        run = np.clip((k[1] - y) / max(k[1], 0.1), 0, 1)
        g = g - 0.011 * np.sin((y + 0.5 * z) * 44 + seed + s) * (0.35 + 0.65 * run) - 0.006 * np.sin(np.arctan2(x - k[0], z - k[2]) * 7 + seed)
        g = np.maximum(g, f[1] + 0.055 - y + 0.25 * np.maximum(0, f[2] - z))
        a = np.radians(toe) * s
        d = np.array([np.sin(a), 0, np.cos(a)])
        shoe = soft(limb(p, f + [0, 0.045, -0.04], f + d * 0.15 + [0, 0.034, 0], 0.046, 0.036, (1, 0.9, 1)), brick(p, f + d * 0.05 + [0, 0.012, 0], (0.044, 0.012, 0.135), 0.01, spin(np.degrees(a))), 0.01)
        legs = np.minimum(legs, np.minimum(g, shoe))
    d = np.minimum(coat, soft(legs, limb(p, (0, 0.96, 0), (0, 0.9, 0), 0.12, 0.12), 0.05))
    d = soft(d, limb(p, (0, 1.42, -0.005), (0, 1.55, 0.012), 0.058, 0.05), 0.03)
    for sh, el, wr, tip in arm:
        a = soft(limb(p, sh, el, 0.068, 0.056), limb(p, el, wr, 0.055, 0.043), 0.03)
        t = (p - np.asarray(sh, float)) @ ((np.asarray(wr, float) - sh) / np.linalg.norm(np.asarray(wr, float) - sh))
        a = a - 0.005 * np.sin(t * 70 + seed)
        d = np.minimum(d, soft(d, a, 0.03))
        d = np.minimum(d, F.hand(p, wr, tip))
    return soft(d, F.head(p, (0, 1.545, 0.015), spin(*turn), hair=hair), 0.015)


def guitar(p, at, along, face):
    """An acoustic guitar: `at` the middle of the sound hole, `along` towards the head, `face` where the strings look."""
    u = np.asarray(along, float) / np.linalg.norm(along)
    w = np.asarray(face, float)
    w = w - u * (w @ u)
    w /= np.linalg.norm(w)
    q = p - np.asarray(at, float)
    a, b, c = q @ u, q @ np.cross(w, u), q @ w
    body = soft(np.hypot((a + 0.20) / 0.92, b) - 0.198, np.hypot((a - 0.06) / 0.95, b) - 0.142, 0.05)
    d = np.hypot(np.maximum(body + 0.012, 0), np.maximum(np.abs(c) - 0.043, 0)) - 0.012
    d = np.maximum(d, -(np.maximum(np.hypot(a, b) - 0.045, np.abs(c - 0.055) - 0.03)))
    box = lambda ca, cb, cc, ha, hb, hc: np.maximum(np.maximum(np.abs(a - ca) - ha, np.abs(b - cb) - hb), np.abs(c - cc) - hc)
    d = np.minimum(d, box(0.34, 0, 0.062, 0.25, 0.027, 0.017))
    d = np.minimum(d, box(0.65, 0, 0.055, 0.075, 0.04, 0.012))
    d = np.minimum(d, box(-0.2, 0, 0.06, 0.014, 0.075, 0.012))
    return d


def trumpet(p, mouth, bell):
    """A trumpet from the mouthpiece to the rim of the bell."""
    m, e = np.asarray(mouth, float), np.asarray(bell, float)
    n = np.linalg.norm(e - m)
    u = (e - m) / n
    side = np.cross(u, [0, 1, 0])
    down = np.cross(side / np.linalg.norm(side), u)
    down = down if down[1] < 0 else -down
    q = p - m
    a = q @ u
    r = np.linalg.norm(q - a[..., None] * u, axis=-1)
    flare = 0.012 + 0.052 * ramp(n * 0.62, n, a) ** 2
    d = np.maximum(r - flare, np.abs(a - n / 2) - n / 2)
    at = lambda s, h: m + u * s * n + down * h
    d = np.minimum(d, limb(p, at(0.3, 0.1), at(0.8, 0.1), 0.011, 0.011))
    for s in (0.3, 0.8):
        c = at(s, 0.05)
        k = p - c
        ka, kd = k @ u, k @ down
        ks = np.linalg.norm(k - ka[..., None] * u - kd[..., None] * down, axis=-1)
        ring = np.hypot(np.hypot(ka, kd) - 0.05, ks) - 0.011
        d = np.minimum(d, np.maximum(ring, (-ka if s > 0.5 else ka) - 0.0))
    for s in (0.42, 0.51, 0.6):
        d = np.minimum(d, limb(p, at(s, 0.12), at(s, -0.045), 0.016, 0.016))
        d = np.minimum(d, limb(p, at(s, -0.045), at(s, -0.08), 0.008, 0.008))
    return d


def trumpeter(p):
    """Suit, horn held before the chest in both hands, looking down the street."""
    d = suited(p, ((-0.10, 0.50, 0.03), (0.12, 0.50, 0.06)), ((-0.11, 0.0, -0.02), (0.16, 0.0, 0.07)),
               (((-0.2, 1.41, -0.01), (-0.30, 1.13, 0.05), (-0.13, 1.13, 0.245), (-0.04, 1.17, 0.27)), ((0.2, 1.41, -0.01), (0.31, 1.15, 0.06), (0.16, 1.23, 0.255), (0.06, 1.245, 0.28))),
               turn=(-8, 2, 0), seed=0.7, toes=(16, 20))
    return np.minimum(d, trumpet(p, (-0.13, 1.33, 0.235), (0.29, 1.13, 0.36)))


def singer(p):
    """A young man in the middle of a stride, the guitar slung low, one arm swinging behind him."""
    d = suited(p, ((-0.12, 0.53, 0.20), (0.13, 0.50, -0.13)), ((-0.15, 0.0, 0.30), (0.17, 0.03, -0.40)),
               (((-0.2, 1.41, -0.01), (-0.33, 1.14, -0.05), (-0.36, 0.90, 0.10), (-0.34, 0.80, 0.14)), ((0.2, 1.41, 0.0), (0.36, 1.16, 0.08), (0.43, 1.27, 0.29), (0.38, 1.32, 0.34))),
               turn=(24, 12, 6), wide=1.22, hem=0.77, seed=2.1, toes=(6, 24))
    g = guitar(p, (0.03, 1.04, 0.245), (0.86, 0.50, 0.08), (0.05, 0.12, 1.0))
    strap = limb(p, (0.40, 1.24, 0.25), (0.13, 1.47, 0.03), 0.012, 0.016)
    return np.minimum(np.minimum(d, g), strap)


def lady(p):
    """High collar, sleeves of the 1890s, hands together at the waist, a long skirt in deep folds."""
    x, y, z = p[..., 0], p[..., 1], p[..., 2]
    d = soft(limb(p, (0, 1.05, 0), (0, 1.24, 0), 0.105, 0.132, (1.05, 1, 0.8)), limb(p, (0, 1.24, 0), (0, 1.36, 0), 0.135, 0.125, (1.1, 1, 0.76)), 0.05)
    for s in (-1, 1):
        d = soft(d, ball(p, (0.066 * s, 1.27, 0.075), (0.062, 0.06, 0.05)), 0.03)
    d = d - 0.005 * np.sin(x * 120) * ramp(1.08, 1.14, y) * (1 - ramp(1.36, 1.4, y)) * ramp(0.0, 0.05, z)
    d = soft(d, limb(p, (-0.13, 1.415, -0.01), (0.13, 1.415, -0.01), 0.056, 0.056), 0.04)
    d = soft(d, limb(p, (0, 1.42, 0), (0, 1.55, 0.012), 0.056, 0.048), 0.02)
    d = soft(d, np.maximum(np.abs(np.hypot(x, z - 0.005) - 0.052) - 0.010, np.abs(y - 1.50) - 0.035), 0.01)
    low = np.clip((1.05 - y) / 1.05, 0, 1)
    r = 0.115 + 0.055 * ramp(0.0, 0.16, low) + 0.20 * low**1.15
    a = np.arctan2(x, z + 0.03 + 0.05 * low)
    fold = 0.034 * ramp(0.04, 0.8, low) * (np.abs(np.sin(a * 6.5 + 0.7 * np.sin(low * 3.2))) - 0.6)
    skirt = (np.hypot(x, (z + 0.055 * low) / 1.04) - r - fold) * 0.86
    skirt = np.maximum(skirt, np.maximum(y - 1.07, 0.004 - y))
    d = soft(d, skirt, 0.02)
    d = np.minimum(d, np.maximum(np.abs(np.hypot(x / 1.05, z / 0.86) - 0.118) - 0.012, np.abs(y - 1.065) - 0.024))
    for s in (-1, 1):
        puff = ball(p, (0.225 * s, 1.335, -0.005), (0.098, 0.128, 0.105)) - 0.007 * np.sin(np.arctan2(z, x - 0.225 * s) * 9 + y * 20)
        d = soft(d, puff, 0.02)
        d = np.minimum(d, soft(limb(p, (0.245 * s, 1.25, 0.0), (0.262 * s, 1.09, 0.03), 0.06, 0.047), limb(p, (0.262 * s, 1.09, 0.03), (0.062 * s, 1.04, 0.185), 0.045, 0.031), 0.02))
        d = np.minimum(d, F.hand(p, (0.055 * s, 1.04, 0.19), (-0.03 * s, 1.015 - 0.012 * s, 0.215), 0.028))
    turn = spin(14, -2, 0)
    d = soft(d, F.head(p, (0, 1.548, 0.015), turn, hair="short"), 0.012)
    q = (p - np.array([0, 1.548, 0.015])) @ turn
    knot = soft(ball(q, (0, 0.16, -0.045), (0.088, 0.078, 0.078)), ball(q, (0, 0.248, -0.03), (0.047, 0.04, 0.047)), 0.02) - 0.004 * np.sin(q[..., 0] * 130 + q[..., 1] * 60)
    return soft(d, np.maximum(knot, q[..., 2] - 0.045), 0.012)


SIZES = {"trumpeter": ((-0.46, -0.01, -0.30), (0.46, 1.86, 0.52)), "singer": ((-0.56, -0.01, -0.62), (0.86, 1.86, 0.62)), "lady": ((-0.46, -0.01, -0.50), (0.46, 1.90, 0.46))}


@functools.lru_cache(maxsize=None)
def cast(name, count):
    shape = globals()[name]
    lo, hi = SIZES[name]
    v, t = F.surface(shape, np.array(lo), hi, 0.0095)
    v, t = F.thinned(v, t, count)
    n = F.normals(shape, v, 0.004)
    f = np.einsum("ij,ij->i", np.cross(v[t[:, 1]] - v[t[:, 0]], v[t[:, 2]] - v[t[:, 0]]), n[t].sum(1))
    return v, n, np.where((f < 0)[:, None], t[:, ::-1], t)


def stand(b, name, at, facing, scale, count=2600, color=BRONZE):
    """Sets a bronze into a mesh. at: (e, n, height of its feet) in the block; facing: plan direction it looks along."""
    v, n, t = cast(name, count)
    z = np.array([facing[0], -facing[1]], float)
    z /= np.linalg.norm(z)
    x = np.array([z[1], -z[0]])
    turn = lambda q: np.stack([q[:, 0] * x[0] + q[:, 2] * z[0], q[:, 1], q[:, 0] * x[1] + q[:, 2] * z[1]], 1)
    uv = (v[:, :2] - v[:, :2].min(0)) * scale
    b.add(turn(v) * scale + [at[0], at[2], -at[1]], turn(n), t, color=color, mat=METAL, ao=np.clip(0.7 + 0.3 * n[:, 1], 0.45, 1.0), uv=uv)
    return b


if __name__ == "__main__":  # python statues.py out.png: the three from the front and from the side
    import sys

    from PIL import Image

    pics = []
    for name in SIZES:
        v, n, t = cast(name, 5000)
        for a in (0, 50, 180, 270):
            r = np.radians(a)
            m = np.array([[np.cos(r), 0, -np.sin(r)], [0, 1, 0], [np.sin(r), 0, np.cos(r)]])
            q, k = v @ m.T, n @ m.T
            S = 300
            im, zb = np.zeros((580, 330)), np.full((580, 330), -9.0)
            for tri in t:
                p = np.stack([q[tri, 0] * S + 165, 565 - q[tri, 1] * S], 1)
                x0, y0 = np.floor(p.min(0)).astype(int)
                x1, y1 = np.ceil(p.max(0)).astype(int)
                gx, gy = np.meshgrid(np.arange(max(x0, 0), min(x1 + 1, 330)), np.arange(max(y0, 0), min(y1 + 1, 580)))
                e = lambda i, j: (p[j, 0] - p[i, 0]) * (gy - p[i, 1]) - (p[j, 1] - p[i, 1]) * (gx - p[i, 0])
                w = np.stack([e(1, 2), e(2, 0), e(0, 1)], -1)
                area = w.sum(-1)
                with np.errstate(all="ignore"):
                    w = w / area[..., None]
                ok = (w >= -1e-6).all(-1) & (np.abs(area) > 1e-9)
                zz = (w * q[tri, 2]).sum(-1)
                ok &= zz > zb[gy, gx]
                nn = (w[..., None] * k[tri]).sum(-2)
                light = np.clip(nn @ np.array([-0.45, 0.6, 0.66]), 0, 1) * 0.85 + 0.12 * (nn[..., 1] + 1) / 2 + 0.05
                zb[gy[ok], gx[ok]] = zz[ok]
                im[gy[ok], gx[ok]] = light[ok]
            pics.append(im)
    sheet = np.concatenate([np.concatenate(pics[i:i + 4], 1) for i in range(0, len(pics), 4)], 0)
    Image.fromarray((np.clip(sheet, 0, 1) ** 0.6 * 255).astype(np.uint8)).save(sys.argv[1])
