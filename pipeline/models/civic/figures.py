"""Stone figures as implicit surfaces.

Limbs, robes and hair are soft shapes that flow into one another the way carved marble does; folds are pressed into the
robes along the lines in which cloth really hangs. The surface is extracted once, thinned out where it is flat, and kept
as vertices with the true surface normal. Lengths are those of a person 1.75 m tall; callers scale them up.
A figure looks towards +z with +x at its left hand and stands or rests its feet on y = 0.
"""
import functools

import numpy as np


def soft(a, b, k):
    """Union of two distances that blends over about k metres."""
    h = np.clip(0.5 + 0.5 * (b - a) / k, 0, 1)
    return b * (1 - h) + a * h - k * h * (1 - h)


def limb(p, a, b, r0, r1, flat=(1, 1, 1)):
    """Round cone from a to b; flat squeezes it along the axes."""
    f = np.asarray(flat, float)
    q, a, b = p / f, np.asarray(a, float) / f, np.asarray(b, float) / f
    d = b - a
    t = np.clip(((q - a) @ d) / (d @ d), 0, 1)
    return (np.linalg.norm(q - a - t[..., None] * d, axis=-1) - (r0 + (r1 - r0) * t)) * f.min()


def ball(p, c, r, turn=None):
    """Ellipsoid with half axes r."""
    q = p - np.asarray(c, float)
    if turn is not None:
        q = q @ turn
    r = np.broadcast_to(np.asarray(r, float), (3,))
    k = np.linalg.norm(q / r, axis=-1)
    g = np.linalg.norm(q / r**2, axis=-1)
    return np.where(g > 1e-9, k * (k - 1) / np.maximum(g, 1e-9), -r.min())


def brick(p, c, half, r=0.02, turn=None):
    """Box with rounded edges."""
    q = p - np.asarray(c, float)
    if turn is not None:
        q = q @ turn
    d = np.abs(q) - (np.asarray(half, float) - r)
    return np.linalg.norm(np.maximum(d, 0), axis=-1) + np.minimum(d.max(-1), 0) - r


def spin(yaw=0.0, nod=0.0, tilt=0.0):
    """Rotation for heads and boxes, degrees: turning to the figure's left, nodding down, leaning to its left."""
    y, x, z = np.radians([yaw, nod, -tilt])
    ry = np.array([[np.cos(y), 0, np.sin(y)], [0, 1, 0], [-np.sin(y), 0, np.cos(y)]])
    rx = np.array([[1, 0, 0], [0, np.cos(x), -np.sin(x)], [0, np.sin(x), np.cos(x)]])
    rz = np.array([[np.cos(z), -np.sin(z), 0], [np.sin(z), np.cos(z), 0], [0, 0, 1]])
    return ry @ rx @ rz


def ramp(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def head(p, at, turn, hair="short", beard=False, crown=None):
    """A head about 0.23 m high whose neck ends at `at`."""
    q = (p - np.asarray(at, float)) @ turn
    d = ball(q, (0, 0.125, 0.0), (0.076, 0.102, 0.092))
    d = soft(d, ball(q, (0, 0.062, 0.03), (0.052, 0.052, 0.056)), 0.03)
    d = soft(d, limb(q, (0, 0.128, 0.088), (0, 0.092, 0.110), 0.009, 0.013), 0.012)  # nose
    d = soft(d, limb(q, (-0.04, 0.142, 0.078), (0.04, 0.142, 0.078), 0.011, 0.011), 0.014)  # brow
    for s in (-1, 1):
        d = -soft(-d, ball(q, (0.032 * s, 0.122, 0.094), (0.017, 0.010, 0.012)), 0.012)  # eye sockets
    d = soft(d, limb(q, (-0.02, 0.064, 0.086), (0.02, 0.064, 0.086), 0.009, 0.009), 0.01)
    d = -soft(-d, limb(q, (-0.018, 0.071, 0.098), (0.018, 0.071, 0.098), 0.004, 0.004), 0.006)
    if hair == "short":
        curl = 0.007 * np.sin(q[..., 0] * 90) * np.sin(q[..., 1] * 80 + 1) * np.sin(q[..., 2] * 85)
        cap = ball(q, (0, 0.142, -0.016), (0.086, 0.098, 0.098)) + curl
        d = soft(d, np.maximum(cap, q[..., 2] * 0.8 - 0.045 - np.maximum(0, q[..., 1] - 0.18) * 1.2), 0.012)
    elif hair == "long":
        wave = 0.005 * np.sin(q[..., 1] * 95 + np.abs(q[..., 0]) * 60)
        cap = ball(q, (0, 0.14, -0.012), (0.090, 0.098, 0.104)) + wave
        cap = soft(cap, ball(q, (0, 0.075, -0.075), (0.066, 0.075, 0.056)) + wave, 0.03)  # knot at the nape
        d = soft(d, np.maximum(cap, q[..., 2] * 0.75 - 0.040 - np.maximum(0, q[..., 1] - 0.175) * 1.1), 0.012)
    elif hair == "bald":
        ring = ball(q, (0, 0.10, -0.028), (0.086, 0.052, 0.080)) + 0.006 * np.sin(q[..., 1] * 120 + q[..., 0] * 70)
        d = soft(d, np.maximum(ring, q[..., 2] - 0.022), 0.012)
    if beard:
        b = ball(q, (0, 0.028, 0.052), (0.052, 0.068, 0.044)) + 0.006 * np.sin(q[..., 0] * 150 + q[..., 1] * 40)
        d = soft(d, b, 0.018)
    if crown == "helmet":
        d = soft(d, np.maximum(ball(q, (0, 0.15, -0.01), (0.094, 0.110, 0.112)), 0.135 - q[..., 1]), 0.006)
        d = soft(d, brick(q, (0, 0.255, -0.02), (0.012, 0.045, 0.10), 0.01), 0.012)
    elif crown == "mural":  # the little walled crown of a city's goddess
        band = np.abs(np.hypot(q[..., 0], q[..., 2] + 0.012) - 0.086) - 0.013
        tooth = 0.013 * np.sign(np.sin(np.arctan2(q[..., 0], q[..., 2]) * 5))
        d = soft(d, np.maximum(band, np.abs(q[..., 1] - 0.225) - 0.036 - tooth), 0.006)
    elif crown == "wreath":
        band = np.hypot(np.hypot(q[..., 0] / 0.95, q[..., 2] + 0.012) - 0.090, q[..., 1] - 0.188 - 0.2 * q[..., 2]) - 0.015 - 0.006 * np.sin(np.arctan2(q[..., 0], q[..., 2]) * 16)
        d = soft(d, band, 0.006)
    return d


def hand(p, wrist, tip, r=0.034):
    """A resting hand: a flat mitten with a thumb is all that shows from below."""
    w, t = np.asarray(wrist, float), np.asarray(tip, float)
    d = limb(p, w, w * 0.45 + t * 0.55, r * 0.95, r * 1.05, (1, 0.72, 1))
    side = np.cross(t - w, (0, 1, 0))
    side = side / max(np.linalg.norm(side), 1e-6)
    for k in (-0.021, -0.007, 0.007, 0.021):
        d = soft(d, limb(p, w * 0.45 + t * 0.55 + side * k, t + side * k * 1.05, 0.0105, 0.0085), 0.010)
    return d


def arms(p, pose, sleeve=0.0):
    """Both arms from shoulder over elbow to wrist and finger tips; sleeve thickens the upper arm with cloth."""
    d = np.full(p.shape[:-1], 9.0)
    for sh, el, wr, tip in pose:
        a = soft(limb(p, sh, el, 0.064 + sleeve, 0.050 + sleeve), limb(p, el, wr, 0.050, 0.031), 0.025)
        d = np.minimum(d, soft(a, hand(p, wr, tip), 0.02))
    return d


def pleats(t):
    """Section across hanging cloth: round ridges, narrow deep valleys. Runs from -0.64 to 0.36."""
    return np.abs(np.sin(t)) - 0.64


def seated(p, knees=((-0.15, 0.50, 0.43), (0.15, 0.50, 0.43)), feet=((-0.13, 0.0, 0.42), (0.13, 0.0, 0.42)), arm=(), bare=False, lean=0.0, turn=(0, 0, 0), sleeve=0.012, mantle=0.0, sash=1.0, toga=False, seed=0.0, **face):
    """A seated figure in a long robe. knees and feet: right, then left. mantle: a cloak over the shoulders falling back."""
    x, y, z = p[..., 0], p[..., 1], p[..., 2]
    neck = np.array([0.0, 1.04, -0.02 + lean])
    chest = soft(limb(p, (0, 0.60, -0.04), (0, 0.80, -0.03 + lean * 0.5), 0.162, 0.148, (1, 1, 0.80)), limb(p, (0, 0.80, -0.03 + lean * 0.5), (0, 0.94, -0.03 + lean), 0.150, 0.165, (1.08, 1, 0.76)), 0.05)
    chest = soft(chest, limb(p, (-0.17, 0.98, -0.03 + lean), (0.17, 0.98, -0.03 + lean), 0.076, 0.076), 0.06)
    if bare:
        for s in (-1, 1):
            chest = soft(chest, brick(p, (0.076 * s, 0.915, 0.084 + lean), (0.074, 0.046, 0.022), 0.020, spin(18 * s, -10, 6 * s)), 0.022)
            for k in range(3):
                chest = soft(chest, ball(p, (0.034 * s, 0.80 - 0.062 * k, 0.094 + lean * 0.5), (0.030, 0.027, 0.020)), 0.016)
            chest = soft(chest, limb(p, (0.11 * s, 0.99, 0.0 + lean), (0.03 * s, 1.03, 0.0 + lean), 0.036, 0.03), 0.03)
    elif not face.get("beard"):
        for s in (-1, 1):
            chest = soft(chest, ball(p, (0.072 * s, 0.875, 0.082 + lean), (0.060, 0.056, 0.052)), 0.03)
    body = soft(chest, limb(p, (0, 1.0, -0.03 + lean), neck + [0, 0.05, 0.012], 0.062, 0.052), 0.05)
    body = soft(body, ball(p, (0, 0.56, -0.05), (0.21, 0.12, 0.17)), 0.06)
    drift = 0.35 * np.sin(y * 11 + seed) + 0.25 * np.sin(x * 17 + 2 * seed)
    if toga:  # broad folds from the left shoulder round the right hip
        body = body - 0.014 * pleats((y * 0.80 - x * 0.75) * 48 + drift * 2) * ramp(0.52, 0.64, y) * (1 - ramp(0.99, 1.05, y))
    elif not bare:
        # Tunic: fine upright pleats gathered under the breast by a girdle.
        body = body - 0.011 * pleats(x * 74 + drift * 2) * ramp(0.50, 0.62, y) * (1 - ramp(0.99, 1.05, y))
        body = soft(body, np.hypot(np.hypot(x / 1.12, (z + 0.03 - lean * 0.4) / 0.80) - 0.154, (y - 0.765) / 0.9) - 0.017, 0.012)
    body = soft(body, arms(p, arm, 0.0 if bare else sleeve), 0.03)

    # The robe over the legs: thighs, shins and the cloth stretched between them.
    k0, k1 = (np.asarray(k, float) for k in knees)
    f0, f1 = (np.asarray(k, float) for k in feet)
    legs = np.full(p.shape[:-1], 9.0)
    for s, k, foot in ((-1, k0, f0), (1, k1, f1)):
        legs = soft(legs, limb(p, (0.10 * s, 0.555, 0.0), k, 0.108, 0.082), 0.05)
        legs = soft(legs, limb(p, k, foot + [0, 0.10, 0.0], 0.080, 0.066), 0.05)
    mid = (k0 + k1) / 2
    legs = soft(legs, limb(p, (0, 0.53, 0.05), mid - [0, 0.055, 0.03], 0.09, 0.055, (1.2, 1, 1)), 0.09)
    for t in (0.12, 0.5, 0.88):
        a, b = k0 * (1 - t) + k1 * t, f0 * (1 - t) + f1 * t
        legs = soft(legs, limb(p, a - [0, 0.06, 0.04], b + [0, 0.04, 0.005], 0.050, 0.092), 0.07)
    for s, k, foot in ((-1, k0, f0), (1, k1, f1)):  # the hem spreads over the floor beside and behind the feet
        legs = soft(legs, limb(p, (0.20 * s, 0.50, 0.12), foot + [0.09 * s, 0.03, -0.12], 0.060, 0.085), 0.07)
        legs = soft(legs, limb(p, k + [0.03 * s, -0.08, -0.03], foot + [0.07 * s, 0.03, -0.02], 0.055, 0.085), 0.06)
    legs = np.maximum(legs, 0.004 - y)

    # Folds: falling from either knee to the hem, swags between the knees, diagonals over the thighs.
    low = np.clip((mid[1] - y) / mid[1], 0, 1)
    centre = (k0[0] + k1[0]) / 2 * (1 - low) + (f0[0] + f1[0]) / 2 * low
    half = (k1[0] - k0[0]) / 2 * (1 - low) + (f1[0] - f0[0]) / 2 * low + 0.10
    across = (x - centre) / half  # -1 to 1 from the right to the left edge of the robe
    fall = pleats(across * 7.2 * (1 + 0.25 * low) + 0.9 * np.sin(low * 3.0 + seed) * across + drift + seed)
    fold = 0.030 * fall * ramp(0.12, 0.75, low) * ramp(0.10, 0.22, z)
    knee = np.minimum(np.hypot(x - k0[0], y - k0[1]), np.hypot(x - k1[0], y - k1[1]))
    fold *= ramp(0.05, 0.17, knee)
    sag = (x - mid[0]) ** 2 * 4.0
    swag = np.exp(-(((x - mid[0]) / 0.105) ** 2)) * ramp(0.08, 0.20, z) * ramp(0.22, 0.38, y)
    fold = fold * (1 - 0.8 * swag) + 0.024 * swag * pleats((y - sag) * 40 + z * 16 + drift + seed)
    for s, k in ((-1, k0), (1, k1)):
        over = ramp(0.02, 0.10, z) * (1 - ramp(k[2] - 0.12, k[2] - 0.02, z)) * ramp(0.42, 0.50, y) * np.exp(-(((x - k[0] * 0.85) / 0.13) ** 4))
        fold = fold + 0.016 * over * pleats(z * 31 + (x - k[0]) * 21 * s + drift * 1.5)
    legs = legs - fold
    for foot in (f0, f1):
        out = np.array([np.sign(foot[0]) * 0.035, 0, 0.115])
        toe = limb(p, foot + [0, 0.052, 0.050], foot + [0, 0.030, 0.055] + out, 0.046, 0.034, (1.05, 0.85, 1))
        toe = soft(toe, brick(p, foot + [0, 0.011, 0.045] + out * 0.55, (0.046, 0.012, 0.105), 0.01), 0.008)
        for k in (-0.026, -0.009, 0.008, 0.024):
            toe = soft(toe, ball(p, foot + [k, 0.030, 0.086 - 0.3 * abs(k - 0.01)] + out, (0.0095, 0.012, 0.016)), 0.006)
        legs = np.minimum(legs, toe)
    d = soft(legs, body, 0.05)
    if sash:  # the bunched edge of the mantle across the lap
        roll = limb(p, (-0.21, 0.63, -0.03), (0.02, 0.655, 0.12), 0.040, 0.046)
        roll = soft(roll, limb(p, (0.02, 0.655, 0.12), (0.235, 0.60, 0.02), 0.046, 0.052), 0.04)
        d = soft(d, roll - 0.012 * pleats((x * 0.35 + y + z * 0.6) * 62 + seed), 0.03)
    if mantle:  # over the shoulders and down on to the arms of the chair
        for s in (-1, 1):
            m = limb(p, (0.12 * s, 1.04, -0.08 + lean), (0.25 * s, 0.92, -0.13), 0.052, 0.082)
            m = soft(m, limb(p, (0.25 * s, 0.92, -0.13), (0.34 * s, 0.70, -0.13), 0.085, 0.092), 0.06)
            m = soft(m, limb(p, (0.34 * s, 0.70, -0.13), (0.40 * s, 0.68 - 0.60 * mantle, 0.0), 0.085, 0.045, (0.8, 1, 1.25)), 0.06)
            m = m - 0.022 * pleats(np.arctan2(x * s - 0.06, 1.12 - y) * 15 + drift + seed + s) * ramp(1.04, 0.92, y)
            d = soft(d, m, 0.035)
    return soft(d, head(p, neck + [0, 0.035, 0.012], spin(*turn), **face), 0.02)


def standing(p, arm=(), turn=(0, 0, 0), step=0.05, mantle=1.0, seed=0.0, **face):
    """A standing figure in a robe that falls to the feet, the weight on one leg."""
    x, y, z = p[..., 0], p[..., 1], p[..., 2]
    d = soft(limb(p, (0, 0.98, 0), (0, 1.22, 0), 0.140, 0.125, (1.05, 1, 0.76)), limb(p, (0, 1.22, 0), (0, 1.38, 0), 0.128, 0.140, (1.1, 1, 0.74)), 0.05)
    for s in (-1, 1):
        d = soft(d, limb(p, (0.03 * s, 1.445, -0.01), (0.155 * s, 1.415, -0.01), 0.062, 0.064), 0.05)
    d = soft(d, limb(p, (0, 1.44, 0), (0, 1.53, 0.01), 0.060, 0.052), 0.05)
    for s, k in ((-1, step), (1, -step * 0.4)):
        d = soft(d, limb(p, (0.085 * s, 0.95, 0.0), (0.10 * s, 0.50, 0.05 + k), 0.115, 0.085), 0.06)
        d = soft(d, limb(p, (0.10 * s, 0.50, 0.05 + k), (0.115 * s, 0.05, k * 0.4), 0.088, 0.105), 0.06)
    d = soft(d, limb(p, (0, 0.8, 0.0), (0, 0.06, 0.0), 0.10, 0.13), 0.08)
    d = np.maximum(d, -y + 0.004)
    fold = 0.016 * np.sin(np.arctan2(x, z + 0.25) * 34 + 1.6 * np.sin(y * 5 + seed) + seed) * (1 - ramp(0.55, 0.98, y))
    fold += 0.007 * np.sin(x * 95 + 2 * np.sin(y * 8 + seed)) * ramp(0.95, 1.05, y) * (1 - ramp(1.36, 1.42, y))
    fold += 0.013 * np.sin((y + 0.55 * x) * 46 + 1.5 * np.sin(x * 11 + seed)) * ramp(0.62, 0.78, y) * (1 - ramp(0.98, 1.06, y))
    d = d - fold
    d = soft(d, arms(p, arm, 0.016), 0.025)
    if mantle:
        m = limb(p, (0.17, 1.44, -0.03), (-0.13, 1.02, 0.09), 0.050, 0.062)
        m = soft(m, limb(p, (0.18, 1.42, -0.05), (0.25, 0.55, -0.05), 0.065, 0.075), 0.05)
        d = soft(d, m - 0.011 * np.sin((x * 0.8 + y) * 70 + seed), 0.03)
    return soft(d, head(p, (0, 1.545, 0.015), spin(*turn), **face), 0.02)


def lying(p, hip, chest, crown, knee, foot, other, bend, elbow, wrist):
    """A reclining nude in relief, drawn in the plane z = 0: hip, chest and head, both legs and the arm that shows."""
    v = lambda q, z=0.0: np.array([q[0], q[1], q[2] if len(q) > 2 else z], float)
    hip, chest, crown, knee, foot, other, bend, elbow, wrist = (v(q) for q in (hip, chest, crown, knee, foot, other, bend, elbow, wrist))
    d = soft(limb(p, hip, (hip + chest) / 2, 0.145, 0.125), limb(p, (hip + chest) / 2, chest, 0.125, 0.155), 0.06)
    d = soft(d, limb(p, chest, crown, 0.075, 0.055), 0.05)
    d = soft(d, ball(p, crown + (crown - chest) * 0.30, (0.095, 0.115, 0.095)), 0.03)
    for k, e in ((knee, foot), (other, bend)):
        d = soft(d, limb(p, hip, k, 0.120, 0.075), 0.05)
        d = soft(d, limb(p, k, e, 0.075, 0.042), 0.03)
        d = soft(d, limb(p, e, e + np.array([np.sign(e[0] - k[0]) * 0.13, -0.02, 0.0]), 0.042, 0.028), 0.03)
    d = soft(d, limb(p, chest + [0, 0.05, 0.06], elbow, 0.062, 0.050), 0.03)
    return soft(d, limb(p, elbow, wrist, 0.048, 0.034), 0.02)


def pediment(p):
    """The relief of a gable: a standing group in the middle, a reclining figure either side, small ones in the corners."""
    x, y, z = p[..., 0], p[..., 1], p[..., 2]
    s = np.where(x < 0, -1.0, 1.0)
    q = np.stack([np.abs(x), y, z], -1)
    d = lying(q, (1.10, 0.20), (0.86, 0.74, 0.04), (0.92, 1.00, 0.06), (1.72, 0.52, 0.02), (2.12, 0.10), (1.66, 0.22, 0.10), (2.36, 0.10, 0.08), (1.22, 0.62, 0.14), (1.62, 0.60, 0.14))
    d = np.minimum(d, lying(q, (3.05, 0.13), (2.80, 0.36, 0.03), (2.78, 0.54, 0.05), (3.42, 0.24), (3.72, 0.07), (3.38, 0.13, 0.06), (3.80, 0.07, 0.05), (2.98, 0.30, 0.10), (3.16, 0.20, 0.10)))
    cloth = limb(q, (1.05, 0.10, 0.0), (2.70, 0.06, 0.0), 0.10, 0.06) - 0.018 * pleats(x * 21 + y * 14)
    d = soft(d, cloth, 0.04)
    for c, h, seed in ((0.0, 1.0, 0.0), (0.36, 0.90, 1.0)):
        r = np.stack([(q[..., 0] if c else x) - c, y, z], -1) / h
        g = soft(limb(r, (0, 0.80, 0), (0, 1.18, 0), 0.11, 0.135, (1, 1, 0.8)), limb(r, (0, 0.85, 0), (0, 0.04, 0), 0.125, 0.155), 0.06)
        g = g - 0.020 * pleats(r[..., 0] * 42 + seed + s * 0.4) * (1 - ramp(0.85, 1.1, r[..., 1]))
        g = soft(g, limb(r, (0, 1.2, 0), (0, 1.34, 0.01), 0.055, 0.05), 0.04)
        g = soft(g, ball(r, (0, 1.42, 0.02), (0.075, 0.10, 0.085)), 0.03)
        for k in (-1, 1):
            g = soft(g, limb(r, (0.13 * k, 1.17, 0.0), (0.20 * k, 0.92, 0.08), 0.055, 0.046), 0.03)
            g = soft(g, limb(r, (0.20 * k, 0.92, 0.08), (0.10 * k, 0.86 + 0.12 * k, 0.17), 0.044, 0.032), 0.02)
        d = np.minimum(d, g * h)
    return np.maximum(d, -z - 0.023)  # not on a plane of the sampling grid, which would yield empty triangles


def surface(shape, lo, hi, step=0.018, coarse=5):
    """Vertices and triangles of the zero level of a distance function, looked at closely only where the surface runs."""
    from skimage.measure import marching_cubes

    n = np.ceil((np.asarray(hi, float) - lo) / (step * coarse)).astype(int)
    big = step * coarse
    middle = np.stack(np.meshgrid(*[np.arange(k) + 0.5 for k in n], indexing="ij"), -1) * big + lo - step / 2
    rough = shape(middle.reshape(-1, 3)).reshape(n)
    field = np.repeat(np.repeat(np.repeat(rough, coarse, 0), coarse, 1), coarse, 2)
    inner = np.stack(np.meshgrid(*[np.arange(coarse)] * 3, indexing="ij"), -1).reshape(-1, 3)
    near = np.argwhere(np.abs(rough) < big * 1.15 + 0.03)
    for part in np.array_split(near, max(1, len(near) // 400)):
        i = (part[:, None] * coarse + inner[None]).reshape(-1, 3)
        field[i[:, 0], i[:, 1], i[:, 2]] = shape(i * step + lo)
    v, t, _, _ = marching_cubes(field, 0.0, spacing=(step,) * 3)
    return v + np.asarray(lo, float), t


def thinned(v, t, count):
    """Takes triangles away where the surface is flat until about `count` are left."""
    import bpy

    if len(t) <= count:
        return v, t
    mesh = bpy.data.meshes.new("figure")
    mesh.from_pydata(v.tolist(), [], t.tolist())
    o = bpy.data.objects.new("figure", mesh)
    bpy.context.scene.collection.objects.link(o)
    mod = o.modifiers.new("less", "DECIMATE")
    mod.ratio = count / len(t)
    e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
    e.calc_loop_triangles()
    v2 = np.array([p.co[:] for p in e.vertices])
    t2 = np.array([q.vertices[:] for q in e.loop_triangles])
    bpy.data.objects.remove(o, do_unlink=True)
    bpy.data.meshes.remove(mesh)
    return v2, t2


def helmeted(p):
    """The helmeted head that crowns every gable of the courthouse."""
    return soft(head(p, (0, 0, 0), np.eye(3), hair="long", crown="helmet"), limb(p, (0, -0.07, -0.01), (0, 0.03, 0.0), 0.065, 0.052), 0.03)


def normals(shape, v, e=0.006):
    n = np.stack([shape(v + np.eye(3)[k] * e) - shape(v - np.eye(3)[k] * e) for k in range(3)], -1)
    return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)


@functools.lru_cache(maxsize=None)
def rough(name):
    """One of the figures below as cut out of the block: its distance function and a dense surface."""
    kind, args = FIGURES[name]
    shape = lambda p: kind(p, **args)
    lo, hi, step = {seated: ((-0.52, -0.01, -0.36), (0.52, 1.44, 0.80), 0.012), standing: ((-0.48, -0.01, -0.34), (0.48, 1.90, 0.42), 0.017), pediment: ((-4.1, -0.04, -0.05), (4.1, 1.62, 0.32), 0.015), helmeted: ((-0.17, -0.08, -0.17), (0.17, 0.36, 0.17), 0.009)}[kind]
    return shape, *surface(shape, np.array(lo), hi, step)


@functools.lru_cache(maxsize=None)
def carved(name, count):
    """The same figure with about `count` triangles, as vertices, normals and triangles."""
    shape, v, t = rough(name)
    v, t = thinned(v, t, count)
    n = normals(shape, v)
    # Marching cubes and the thinning may leave the triangles facing inwards: the normals decide.
    f = np.einsum("ij,ij->i", np.cross(v[t[:, 1]] - v[t[:, 0]], v[t[:, 2]] - v[t[:, 0]]), n[t].sum(1))
    return v, n, np.where((f < 0)[:, None], t[:, ::-1], t)


def place(b, name, at, facing, scale, count=4000, shrink=0.0, **kw):
    """Sets a figure into a mesh. at: (u, v, height) of its feet; facing: plan direction (du, dv) it looks along.

    shrink: how far the surface is drawn inwards, so that a plain version can stand unseen inside a finer one.
    """
    v, n, t = carved(name, count)
    v = v - n * shrink
    z = np.array([facing[0], -facing[1]], float)
    z /= np.linalg.norm(z)
    x = np.array([z[1], -z[0]])
    turn = lambda q: np.stack([q[:, 0] * x[0] + q[:, 2] * z[0], q[:, 1], q[:, 0] * x[1] + q[:, 2] * z[1]], 1)
    # Deep folds and the underside of arms see less of the sky.
    b.add(turn(v) * scale + [at[0], at[2], -at[1]], turn(n), t, ao=np.clip(0.72 + 0.28 * n[:, 1], 0.5, 1.0), uv=v[:, :2] * scale, **kw)
    return b


def place_both(m, f, name, at, facing, scale, far, close, **kw):
    """A plain figure for the view from afar and, around it, a finely cut one for those who come near."""
    place(m, name, at, facing, scale, far, shrink=0.012, **kw)
    return place(f, name, at, facing, scale, close, **kw)


R, L = -1, 1
FIGURES = {
    # Adams Avenue, west stair, left: a bare-chested man, a scroll in the hand on his knee.
    "authority": (seated, dict(bare=True, turn=(38, 2, 0), hair="short", knees=((-0.16, 0.50, 0.45), (0.19, 0.49, 0.43)), feet=((-0.13, 0, 0.44), (0.24, 0, 0.33)), sash=1.0, mantle=0.0, seed=0.4,
                               arm=(((-0.205, 0.98, -0.03), (-0.29, 0.74, 0.02), (-0.18, 0.62, 0.24), (-0.10, 0.60, 0.36)), ((0.205, 0.98, -0.03), (0.32, 0.76, 0.08), (0.27, 0.60, 0.32), (0.24, 0.575, 0.44))))),
    # Adams Avenue, west stair, right: a woman looking down the street, one hand at her breast.
    "liberty": (seated, dict(turn=(52, 0, 0), hair="long", crown="wreath", knees=((-0.12, 0.50, 0.44), (0.17, 0.49, 0.46)), feet=((-0.13, 0, 0.36), (0.20, 0, 0.46)), mantle=0.6, seed=1.3,
                             arm=(((-0.20, 0.98, -0.03), (-0.27, 0.74, 0.05), (-0.09, 0.80, 0.17), (0.0, 0.85, 0.17)), ((0.20, 0.98, -0.03), (0.30, 0.75, 0.10), (0.22, 0.60, 0.36), (0.19, 0.57, 0.47))))),
    # Adams Avenue, east stair, left: a crowned woman enthroned, her arms on the rests.
    "justice": (seated, dict(turn=(0, 3, 0), hair="long", crown="mural", knees=((-0.13, 0.51, 0.45), (0.15, 0.50, 0.43)), feet=((-0.05, 0, 0.45), (0.16, 0, 0.37)), mantle=1.0, seed=2.2,
                             arm=(((-0.205, 0.98, -0.03), (-0.31, 0.74, 0.0), (-0.31, 0.70, 0.24), (-0.30, 0.685, 0.35)), ((0.205, 0.98, -0.03), (0.31, 0.74, 0.02), (0.31, 0.69, 0.25), (0.30, 0.665, 0.36))))),
    # Adams Avenue, east stair, right: a bearded lawgiver, one hand on the tablet in his lap, the other holding a staff.
    "wisdom": (seated, dict(turn=(22, 5, 0), hair="bald", beard=True, toga=True, knees=((-0.15, 0.50, 0.43), (0.15, 0.51, 0.47)), feet=((-0.15, 0, 0.37), (0.12, 0, 0.48)), mantle=0.3, sleeve=0.026, seed=3.1,
                            arm=(((-0.205, 0.98, -0.03), (-0.30, 0.74, 0.02), (-0.12, 0.65, 0.22), (-0.02, 0.645, 0.27)), ((0.205, 0.98, -0.03), (0.34, 0.80, 0.06), (0.38, 0.92, 0.22), (0.38, 0.99, 0.24))))),
    # Second Street, right and left: two women, one leaning forward with her chin on her hand.
    "peace": (seated, dict(turn=(-4, 6, 0), lean=0.03, hair="long", knees=((-0.12, 0.50, 0.45), (0.13, 0.50, 0.42)), feet=((-0.12, 0, 0.44), (0.15, 0, 0.30)), mantle=0.8, seed=4.4,
                           arm=(((-0.20, 0.98, 0.0), (-0.27, 0.74, 0.08), (-0.10, 0.70, 0.25), (-0.01, 0.70, 0.29)), ((0.20, 0.98, 0.0), (0.29, 0.75, 0.05), (0.26, 0.66, 0.28), (0.22, 0.64, 0.39))))),
    "prosperity": (seated, dict(turn=(8, 8, 0), lean=0.06, hair="long", crown="wreath", knees=((-0.13, 0.52, 0.43), (0.13, 0.49, 0.45)), feet=((-0.10, 0, 0.36), (0.13, 0, 0.44)), mantle=0.6, seed=5.0,
                                arm=(((-0.20, 0.98, 0.02), (-0.18, 0.72, 0.24), (-0.07, 0.94, 0.20), (-0.03, 1.00, 0.17)), ((0.20, 0.98, 0.02), (0.29, 0.74, 0.08), (0.12, 0.66, 0.26), (0.02, 0.66, 0.30))))),
    # The six virtues over the north front, 3.5 m tall and seen from far below.
    "virtue-a": (standing, dict(hair="long", seed=0.3, arm=(((-0.19, 1.42, 0), (-0.26, 1.16, 0.04), (-0.10, 1.12, 0.18), (0.0, 1.13, 0.19)), ((0.19, 1.42, 0), (0.25, 1.15, 0.0), (0.24, 0.92, 0.10), (0.23, 0.82, 0.12))))),
    "virtue-b": (standing, dict(hair="short", beard=True, seed=1.7, turn=(-14, 2, 0), arm=(((-0.19, 1.42, 0), (-0.25, 1.15, 0.0), (-0.24, 0.92, 0.08), (-0.23, 0.82, 0.10)), ((0.19, 1.42, 0), (0.28, 1.17, 0.05), (0.14, 1.20, 0.19), (0.04, 1.23, 0.19))))),
    "virtue-c": (standing, dict(hair="long", crown="wreath", seed=2.9, turn=(12, 3, 0), step=0.07, arm=(((-0.19, 1.42, 0), (-0.27, 1.16, 0.06), (-0.16, 1.24, 0.20), (-0.09, 1.30, 0.20)), ((0.19, 1.42, 0), (0.28, 1.16, 0.03), (0.12, 1.08, 0.18), (0.02, 1.07, 0.19))))),
    "pediment": (pediment, {}),
    "helmet": (helmeted, {}),
}
