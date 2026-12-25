"""Tells the trees in a substation from its steel, for grid_steel.py.

Neither the colour of a photograph nor the scatter of the points parts them for certain: bare shrubs are grey and rust is
brown, and a lattice scatters light like a twig. Order does. Steel has a few levels, beams and buses, and next to nothing
between them, and seen from above most of a beam lies at one height. A crown has its tops at all heights and no levels.
"""
import numpy as np
from scipy.spatial import cKDTree

STEP, REACH = 2.0, 5.0  # metres: a disc every two metres, and how far it reaches
LEAVES, MAYBE, STEEL = 0.3, 0.5, 0.7  # order of a crown for certain, of a crown beside one, and of steel for certain


def order(p):
    """(middles of the discs, how orderly each is). The share of a disc whose top lies at the commonest height, times how
    much its points pile up at single levels: 0.02 to 0.3 in crowns, 0.6 to 5 in steel, NaN where the points are few."""
    p = p[p[:, 2] > 2.0]
    if len(p) < 40:
        return np.zeros((0, 2)), np.zeros(0)
    mid = (np.unique(np.floor(p[:, :2] / STEP).astype(int), axis=0) + 0.5) * STEP
    cell = np.floor(p[:, :2] / 0.75).astype(int) @ (100003, 1)
    out = np.full(len(mid), np.nan)
    for i, k in enumerate(cKDTree(p[:, :2]).query_ball_point(mid, REACH)):
        z, name = p[k, 2], cell[k]
        up = z[z > 4.5]
        if len(k) < 40 or len(up) < 25:
            continue
        by = np.lexsort((-z, name))
        top = z[by][np.r_[True, np.diff(name[by]) != 0]]
        h = np.histogram(top, bins=np.arange(1.5, z.max() + 0.61, 0.2))[0]
        level = np.convolve(h, (1, 1, 1)).max() / len(top)
        q = np.histogram(up, bins=np.arange(4.5, up.max() + 0.16, 0.15))[0].astype(float)
        out[i] = level * (q * (q - 1)).sum() / (len(up) * (len(up) - 1)) * len(q)
    return mid, out


def leafy(p):
    """Which points belong to crowns."""
    mid, how = order(p)
    known = np.isfinite(how)
    if not known.any():
        return np.zeros(len(p), bool)
    crown = np.nan_to_num(how, nan=9.0) < LEAVES
    for _ in range(3):  # the edge of a crown is less certain than its middle
        if crown.any():
            crown |= (np.nan_to_num(how, nan=9.0) < MAYBE) & (cKDTree(mid[crown]).query(mid)[0] < 4.5)
    if not known.all():  # few points go with their neighbours
        far, near = cKDTree(mid[known]).query(mid[~known])
        crown[~known] = crown[known][near] & (far < 4)
    out = crown[cKDTree(mid).query(p[:, :2])[1]]
    sure = np.nan_to_num(how, nan=0.0) > STEEL
    if sure.any():
        out &= cKDTree(mid[sure]).query(p[:, :2])[0] > 2.5
    return out
