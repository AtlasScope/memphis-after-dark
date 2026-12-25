"""Where streets and creeks are cut below the rails although the map marks no bridge.

The surveyed ground along such a track has a hole, and a line smoothed over it sags by up to three metres and lies
buried on both sides. The survey's own bridge decks tell where the rails really are: straight across. At Riverside
Drive (E -640, N -2065) they lie 5 to 15 cm below the heads of rails levelled this way.
"""
import numpy as np
from scipy.ndimage import binary_dilation, grey_closing, grey_opening

STEP = 2.0  # metres


def cuts(s, ground, rail=None):
    """Where the ground says nothing about the rails. `s`: metres along the track, rising; `ground`: its height there, NaN
    where unknown. Returns two masks: holes below the rails, and all points to leave out, which adds the banks of roads
    that cross the track and the slopes of both. With the height of the `rail` pits in a river bed do not count."""
    s, ground = np.asarray(s, float), np.asarray(ground, float)
    known = np.isfinite(ground)
    nothing = np.zeros(len(s), bool)
    q = np.arange(0, s[-1], STEP)
    if known.sum() < 20 or len(q) < 20:
        return nothing, nothing
    g = np.interp(q, s[known], ground[known])
    sure = np.interp(q, s, known.astype(float)) > 0.5
    filled = grey_closing(g, 45)  # no railway climbs a metre and falls again within 90 metres
    hole = sure & (filled - g > 1.0)
    if rail is not None:
        hole &= np.abs(filled - np.interp(q, s, rail) - 2.4) < 3.6
    bank = sure & (g - grey_opening(g, 35) > 1.5)
    out = binary_dilation(hole | bank, iterations=3)
    back = lambda m: np.interp(s, q, m.astype(float)) > 0.5
    return (back(hole), back(out)) if hole.any() or bank.any() else (nothing, nothing)
