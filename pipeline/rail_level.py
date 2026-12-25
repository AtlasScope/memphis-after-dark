"""Where the survey does not tell the height of the rails: streets and creeks cut below them although the map marks no
bridge, and bridges with something above their deck.

The surveyed ground along a track has a hole wherever something passes below it, and a line smoothed over it sags by up to
three metres and lies buried on both sides. On bridges the survey took trusses, wires and trees for the deck, and the line
climbs over them. The clean decks tell where the rails really are: straight across. At Riverside Drive (E -640, N -2065)
they lie 5 to 15 cm below the heads of rails levelled this way.
"""
import numpy as np
from scipy.ndimage import binary_dilation, distance_transform_edt, grey_closing, grey_opening

STEP = 2.0  # metres
SIDE = 6  # steps in which a railway cannot fall by a metre and a quarter


def runs(mask):
    """Beginning and end of every stretch of a mask."""
    c = np.flatnonzero(np.diff(np.r_[0, np.asarray(mask, int), 0]))
    return zip(c[::2], c[1::2])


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
    # The ground below a longer trestle lies between two banks that are too steep for any railway.
    over = grey_closing(g, 151)
    for a, b in runs(sure & (over - g > 1.25)):
        first = a == 0 or not sure[a - 1] or g[max(a - SIDE, 0)] - g[a:min(a + SIDE, b)].min() > 1.25
        last = b == len(g) or not sure[b] or g[min(b + SIDE, len(g)) - 1] - g[max(b - SIDE, a):b].min() > 1.25
        if first and last:
            hole[a:b] = True
            filled[a:b] = over[a:b]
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


def carried(s, h, bridge, steep=0.01):
    """Heights along a track without what stands or hangs above its bridges: trusses, wires, trees, which the survey took for
    the deck. A bridge lies near the straight line between the firm ground at its two ends, and the longer it is the less
    strictly: by half a metre and by `steep` for every metre from the nearer end. `bridge`: mask of the points on bridges.
    What does not fit becomes NaN."""
    h = np.array(h, float)
    firm = np.flatnonzero(~bridge & np.isfinite(h))
    for a, b in runs(bridge):
        k = np.searchsorted(firm, a)
        ends = [e for e in (firm[max(k - 10, 0):k], firm[k:k + 10]) if len(e) > 2]
        if not ends:
            continue
        line = np.interp(s[a:b], [s[e].mean() for e in ends], [np.median(h[e]) for e in ends])
        far = np.min([np.abs(s[a:b, None] - s[e]).min(1) for e in ends], 0)
        with np.errstate(invalid="ignore"):
            h[a:b][np.abs(h[a:b] - line) > 0.5 + steep * far] = np.nan
    return h


def flush(ties, paving):
    """Heights of rails set into a street, from the height of the ties as surveyed along the track: as high as the paving,
    unless that belongs to a lower street beside the track, which shows by more than a decimetre and a half."""
    off = ties - 0.04 - paving
    k = np.clip((np.abs(off) - 0.15) / 0.25, 0, 1)
    return paving + off * k * k * (3 - 2 * k)
