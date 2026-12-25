"""From the colour a photograph shows to what the surface reflects.

All colours of this package were read from pictures taken in the sun. The daylight print of the renderer
(src/render/shaders/composite.frag.glsl) brightens a sunlit wall and deepens its colour, as film does. `reflectance`
takes both out again, so that a wall in the sun ends up on the screen in the colour that was read.
"""
from functools import lru_cache

import numpy as np
from scipy.optimize import least_squares

SUN, SKY = 1.35, 2.1  # exposed light on a wall that faces the sun and on level ground, measured in stills of the app
LUMA = np.array([0.2126, 0.7152, 0.0722])


def _curve(x):
    a, m, line, toe = 1.05, 0.22, 0.4, 1.35
    l0 = (1 - m) * line / a
    s0, s1 = m + l0, m + a * l0
    t = np.clip(x / m, 0, 1)
    w0, w2 = 1 - t * t * (3 - 2 * t), x >= s0
    return m * (x / m) ** toe * w0 + (m + a * (x - m)) * (1 - w0 - w2) + (1 - (1 - s1) * np.exp(-a / (1 - s1) * (x - s0))) * w2


def _print(c):
    luma = (c @ LUMA)[:, None]
    t = _curve(luma)
    hue = c / np.maximum(luma, 1e-6) * t
    top = hue.max(1, keepdims=True)
    hue = np.where(top > 1, t + (hue - t) * np.clip((1 - t) / np.maximum(top - t, 1e-6), 0, 1), hue)
    o = _curve(c) * 0.65 + hue * 0.35
    g = (o @ LUMA)[:, None]
    return np.clip(g + 1.18 * (o - g), 0, 1)


def _linear(c):
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def _srgb(c):
    return np.where(c <= 0.0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - 0.055)


@lru_cache(maxsize=None)
def _solve(r, g, b):
    """The light that prints as this colour, 0..255. Colours too strong for the print end as near to it as they can.

    Kept, because a building uses the same few colours in hundreds of parts.
    """
    want = np.clip(_linear(np.array([r, g, b]) / 255), 2e-3, 0.93)
    miss = lambda x: np.concatenate([_print(np.exp(x)[None])[0] - want, 0.002 * (x - np.log(want))])
    return np.exp(least_squares(miss, np.log(want)).x)


def reflectance(rgb, up=0.0):
    """(n, 3) sRGB 0..255 as a photograph shows them in the sun, to sRGB 0..255 of the bare surface.

    up: how far each surface looks to the sky, 0 for walls to 1 for roofs and paving.
    """
    known, back = np.unique(np.round(np.asarray(rgb, float).reshape(-1, 3)), axis=0, return_inverse=True)
    light = np.array([_solve(*(int(v) for v in c)) for c in known])
    gain = SUN + (SKY - SUN) * np.clip(np.broadcast_to(up, len(back.reshape(-1))), 0, 1)
    return _srgb(np.minimum(light[back.reshape(-1)] / gain[:, None], 0.88)) * 255
