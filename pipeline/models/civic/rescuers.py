"""The firefighters of the memorial in the Fire Museum's court, a relief of carved and fired brick larger than life.

After photographs of 2018: one salutes, two hold an injured comrade between them, one stands behind with a hose nozzle and
one sits with his head in his hand. Cut from the same soft shapes as the courthouse's statues (figures.py), in the same
measure: a person of 1.75 m who looks towards +z with +x at the left hand.
"""
import numpy as np

import figures
from figures import arms, ball, brick, head, limb, pleats, ramp, soft, spin


def helmet(p, at, turn):
    """A leather fire helmet: a ridged crown, a shield over the brow and a brim that runs out long behind."""
    q = (p - np.asarray(at, float)) @ turn
    x, y, z = q[..., 0], q[..., 1], q[..., 2]
    crown = np.maximum(ball(q, (0, 0.165, -0.008), (0.091, 0.106, 0.113)), 0.150 - y)
    crown = crown - 0.005 * np.cos(np.arctan2(x, z) * 8) * ramp(0.27, 0.16, y)
    crown = soft(crown, limb(q, (0, 0.263, 0.070), (0, 0.263, -0.090), 0.013, 0.013), 0.012)
    edge = (np.hypot(x / 0.74, z + 0.040) - 0.180) * 0.74
    brim = np.maximum(edge, np.abs(y - 0.152 + 0.32 * np.maximum(0, -z - 0.06)) - 0.009)
    shield = brick(q, (0, 0.216, 0.106), (0.036, 0.048, 0.010), 0.008, spin(0, -14, 0))
    return np.minimum(soft(crown, brim, 0.010), shield)


def rescuer(p, arm=(), turn=(0, 0, 0), hip=(0, 0.93, 0), chest=(0, 1.28, 0), neck=(0, 1.47, 0), knees=((-0.12, 0.50, 0.04), (0.12, 0.50, 0.04)), feet=((-0.14, 0, 0.0), (0.14, 0, 0.0)), coat=True, bare=False, tool=False, seed=0.0):
    """A man in a bunker coat, wide trousers and boots. bare: no helmet and the coat hanging open. tool: a nozzle and a coil of
    hose in the left arm."""
    x, y, z = p[..., 0], p[..., 1], p[..., 2]
    hip, chest, neck = (np.asarray(q, float) for q in (hip, chest, neck))
    rise = (chest - hip) / np.linalg.norm(chest - hip)
    waist, high = (hip + chest) / 2, chest + rise * 0.115
    along = (p - hip) @ rise
    drift = 0.4 * np.sin(y * 13 + seed) + 0.3 * np.sin(x * 15 + 2 * seed)
    d = soft(limb(p, hip, waist, 0.150, 0.146, (1.05, 1, 0.80)), limb(p, waist, chest, 0.146, 0.162, (1.1, 1, 0.78)), 0.05)
    d = soft(d, limb(p, high - [0.165, 0, 0], high + [0.165, 0, 0], 0.080, 0.080), 0.06)
    d = d - 0.017 * pleats((along * 0.8 + np.abs(x) * 0.55) * 26 + drift * 2.4) * ramp(-0.02, 0.08, along) * ramp(0.52, 0.42, along)
    if coat:
        tail = hip - rise * 0.15
        skirt = limb(p, hip + rise * 0.05, tail, 0.162, 0.198, (1.05, 1, 0.88)) - 0.013 * pleats(x * 26 + 1.57 + drift * 0.6)
        d = soft(d, np.maximum(skirt, (tail - p) @ rise), 0.02)
        for h in (-0.11, 0.27):  # bands of tape round the coat
            d = d - 0.014 * ramp(0.040, 0.028, np.abs(along - h))
        if not bare:  # the flap over its buttons, the pockets and the open collar
            d = d - 0.016 * ramp(0.042, 0.030, np.abs(x - 0.02)) * ramp(0.0, 0.05, z)
            for s in (-1, 1):
                d = soft(d, brick(p, hip + rise * 0.02 + [0.105 * s, 0, 0.148], (0.048, 0.058, 0.016), 0.010, spin(26 * s)), 0.006)
                d = soft(d, limb(p, neck + [0.075 * s, 0.045, 0.045], neck + [0.035 * s, -0.115, 0.125], 0.030, 0.020, (1, 1, 0.8)), 0.006)
    if bare:  # the coat hangs open over a shirt
        gap = limb(p, neck + [0, -0.03, 0.125], hip + [0, -0.12, 0.175], 0.040, 0.085)
        d = -soft(-d, gap, 0.012)
        d = soft(d, limb(p, neck + [0, -0.08, 0.02], hip + [0, -0.05, 0.03], 0.085, 0.095) - 0.006 * pleats(y * 40 + drift * 3), 0.010)
    q = p - (neck - rise * 0.02)
    d = soft(d, np.hypot(np.hypot(q[..., 0] / 1.05, q[..., 2]) - 0.092, q[..., 1] * 0.55) - 0.027, 0.008)  # the collar
    d = soft(d, limb(p, high + rise * 0.02, neck + [0, 0.05, 0.012], 0.060, 0.053), 0.03)

    legs = np.full(p.shape[:-1], 9.0)
    for s, k, foot in ((-1, *(np.asarray(q[0], float) for q in (knees, feet))), (1, *(np.asarray(q[1], float) for q in (knees, feet)))):
        leg = soft(limb(p, hip + [0.095 * s, -0.03, 0], k, 0.112, 0.088), limb(p, k, foot + [0, 0.13, 0], 0.087, 0.074), 0.03)
        leg = leg - 0.013 * pleats(y * 32 + z * 20 + 2.4 * np.sin(x * 22 + seed + s))
        leg = leg - 0.012 * ramp(0.040, 0.028, np.abs(y - foot[1] - 0.24))
        leg = soft(leg, brick(p, (hip + k) / 2 + [0.146 * s, -0.03, 0.015], (0.024, 0.075, 0.062), 0.012), 0.010)
        boot = limb(p, foot + [0, 0.17, -0.005], foot + [0, 0.06, 0.0], 0.070, 0.058)
        boot = soft(boot, limb(p, foot + [0, 0.046, 0.02], foot + [0.03 * s, 0.040, 0.155], 0.054, 0.047, (1, 0.9, 1)), 0.02)
        boot = np.minimum(boot, brick(p, foot + [0.015 * s, 0.011, 0.065], (0.054, 0.013, 0.130), 0.008, spin(10 * s)))
        legs = soft(legs, soft(leg, boot, 0.008), 0.012)
    d = soft(legs, d, 0.010)

    sleeves = arms(p, arm, 0.020)
    d = soft(d, sleeves - 0.015 * pleats((x * 0.7 + y + z * 0.4) * 36 + drift) * ramp(0.10, 0.17, np.min([np.linalg.norm(p - np.asarray(a[2], float), axis=-1) for a in arm], 0)), 0.014)
    if tool:
        d = np.minimum(d, limb(p, (0.43, 1.02, 0.215), (0.445, 1.60, 0.185), 0.032, 0.021))
        d = soft(d, ball(p, (0.446, 1.63, 0.184), (0.036, 0.030, 0.036)), 0.008)
        for r in (0.15, 0.085):
            d = np.minimum(d, np.hypot(np.hypot(x - 0.34, (y - 0.90) * 0.72) - r, z - 0.205) - 0.030)
    top = neck + [0, 0.035, 0.012]
    d = soft(d, head(p, top, spin(*turn), hair="short"), 0.010)
    return d if bare else np.minimum(d, helmet(p, top, spin(*turn)))


def upper(p, **pose):
    """The man behind the seated one, of whom only the upper half shows."""
    return rescuer(p, **pose)


def mourner(p, yaw=-68.0, **pose):
    """The seated one, turned to the side."""
    return rescuer(p @ spin(yaw), coat=False, **pose)


def dropped(p):
    """A helmet lying on its side in the rubble, its crown towards the viewer."""
    return helmet(p, (0, 0.06, -0.13), spin(-25, 70, 0))


figures.GRID.update({
    rescuer: ((-0.66, -0.015, -0.10), (0.66, 1.92, 0.44), 1.50, 0.0125, 0.0090),
    upper: ((-0.55, 0.62, -0.10), (0.62, 1.92, 0.44), 1.50, 0.0125, 0.0090),
    mourner: ((-1.02, -0.015, -0.42), (0.36, 1.24, 0.66), None, 0.0115, None),
    dropped: ((-0.24, -0.08, -0.22), (0.24, 0.38, 0.22), None, 0.0085, None),
})
figures.FIGURES.update({
    "salute": (rescuer, dict(turn=(10, 2, -3), seed=0.7, feet=((-0.15, 0, 0.0), (0.13, 0, 0.05)),
                             arm=(((-0.20, 1.395, 0), (-0.42, 1.46, 0.10), (-0.215, 1.655, 0.15), (-0.085, 1.72, 0.135), (-0.3, 0.7, 0.6)), ((0.20, 1.395, 0), (0.40, 1.27, 0.0), (0.56, 1.22, -0.02), (0.64, 1.20, -0.01))))),
    "carried": (rescuer, dict(turn=(-16, 24, 8), bare=True, seed=1.9, hip=(0, 0.90, 0), neck=(0.0, 1.455, 0.025), knees=((-0.11, 0.47, 0.11), (0.10, 0.46, 0.08)), feet=((-0.13, 0, 0.0), (0.10, 0, -0.02)),
                              arm=(((-0.20, 1.395, 0), (-0.42, 1.44, 0.03), (-0.56, 1.33, 0.09), (-0.57, 1.21, 0.115)), ((0.20, 1.395, 0), (0.42, 1.45, 0.03), (0.56, 1.35, 0.09), (0.57, 1.23, 0.115))))),
    "bearer": (rescuer, dict(turn=(14, -4, 3), seed=2.8, feet=((-0.13, 0, 0.04), (0.16, 0, 0.0)),
                             arm=(((-0.20, 1.395, 0), (-0.40, 1.25, 0.0), (-0.56, 1.19, -0.02), (-0.64, 1.17, -0.01)), ((0.20, 1.395, 0), (0.43, 1.24, 0.08), (0.28, 1.43, 0.17), (0.17, 1.47, 0.17), (0.2, 0.2, 1.0))))),
    "nozzle": (upper, dict(turn=(-8, 6, 0), seed=3.6, tool=True,
                           arm=(((-0.20, 1.395, 0), (-0.36, 1.16, 0.10), (-0.10, 1.08, 0.215), (0.02, 1.10, 0.225), (0, 0.3, 1.0)), ((0.20, 1.395, 0), (0.43, 1.20, 0.09), (0.40, 1.36, 0.215), (0.40, 1.46, 0.205), (-0.4, 0.0, 1.0))))),
    "mourner": (mourner, dict(turn=(-2, 68, 3), bare=True, seed=4.4, hip=(0, 0.51, -0.02), chest=(0, 0.78, 0.205), neck=(0, 0.89, 0.365), knees=((-0.17, 0.54, 0.46), (0.16, 0.53, 0.45)), feet=((-0.19, 0, 0.74), (0.18, 0, 0.42)),
                              arm=(((-0.19, 0.865, 0.275), (-0.27, 0.65, 0.43), (-0.17, 0.655, 0.65), (-0.155, 0.54, 0.75)), ((0.19, 0.865, 0.275), (0.19, 0.645, 0.47), (0.095, 0.82, 0.66), (0.02, 0.935, 0.655), (-0.3, 0.2, -1.0))))),
    "dropped": (dropped, {}),
})
