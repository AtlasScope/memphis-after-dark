"""Where streets and creeks are cut below the rails although the map marks no bridge.

The surveyed ground along such a track has a hole, and a line smoothed over it sags by up to three metres and lies
buried on both sides. The survey's own bridge decks tell where the rails really are: straight across. At Riverside
Drive (E -640, N -2065) they lie 5 to 15 cm below the heads of rails levelled this way.
"""
import numpy as np
from scipy.ndimage import binary_dilation, distance_transform_edt, grey_closing, grey_opening

STEP = 2.0  # metres


def cuts(s, ground, rail=None, banks=0.0):
    """Where the ground says nothing about the rails. `s`: metres along the track, rising; `ground`: its height there, NaN
    where unknown. Returns two masks: holes below the rails, and all points to leave out, which adds the slopes of the
    holes and, within `banks` metres of one, the banks of roads that cross the track. With the height of the `rail` pits
    in a river bed do not count."""
    s, ground = np.asarray(s, float), np.asarray(ground, float)
    known = np.isfinite(ground)
    nothing = np.zeros(len(s), bool)
    q = np.arange(0, s[-1], STEP)
    if known.sum() < 10 or len(q) < 10:
        return nothing, nothing
    g = np.interp(q, s[known], ground[known])
    sure = np.interp(q, s, known.astype(float)) > 0.5
    filled = grey_closing(g, 45)  # no railway climbs a metre and falls again within 90 metres
    hole = sure & (filled - g > 1.0)
    if rail is not None:
        hole &= np.abs(filled - np.interp(q, s, rail) - 2.4) < 3.6
    if not hole.any():
        return nothing, nothing
    out = hole
    if banks:
        out = out | sure & (g - grey_opening(g, 35) > 1.5) & (distance_transform_edt(~hole) * STEP < banks)
    out = binary_dilation(out, iterations=3)
    if not (sure & ~out).any():  # a short track that begins and ends at the hole: its ends must do
        out = hole & (filled - g > 1.6)
        if not (sure & ~out).any():
            return nothing, nothing
    back = lambda m: np.interp(s, q, m.astype(float)) > 0.5
    return back(hole), back(out)
