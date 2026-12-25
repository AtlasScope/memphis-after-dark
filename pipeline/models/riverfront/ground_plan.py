"""Ground under and beside these buildings that the rasters get wrong, for pipeline/ground.py.

    z = settle(z, east, north)    z: NAVD88 metres, rows from the north; east, north: coordinates of its columns and rows

The old bluff still stands in the survey of 2017, up to three metres above the terrace in the museum's wide mouth. Here it
is taken down to just below the floors that artmuseum.py draws. And the tunnel that leads from the low car park below Front
Street to the halls (way 1535991162 of the map) keeps its cover: pipeline/roads/earthworks.py cuts it open like an
underpass, seven metres deep in front of the Cannon Center. Doing it twice changes nothing.
"""
import numpy as np
import shapely
from shapely import affinity

FLOOR = 82.2  # gallery floor of the museum, NAVD88


def museum(shape):
    """From the museum's axes, as in area.py, to the scene."""
    return affinity.translate(affinity.rotate(shape, -18.3, origin=(0, 0)), 425.0, -85.7)


# (outline, height, whether the ground may stand no higher or no lower than that)
PLACES = [
    (museum(shapely.Polygon([(-45.6, -17.0), (-45.6, 17.0), (-27.0, 8.0), (-17.0, 7.5), (-17.0, -7.5), (-27.0, -8.0)])), FLOOR - 4.9, np.minimum),  # terrace, steps
    (museum(shapely.box(-40.5, -40.0, 42.5, 40.0)), FLOOR - 1.3, np.minimum),  # the rest of the house
    (shapely.Polygon([(735.8, 698.0), (738.8, 711.0), (741.0, 726.0), (777.0, 712.0), (773.0, 697.0)]), 80.6, np.maximum),  # Front Street and the forecourt
]


def settle(z, east, north):
    east, north = np.asarray(east, float), np.asarray(north, float)
    z = np.array(z)
    for shape, height, limit in PLACES:
        x0, y0, x1, y1 = shape.bounds
        i, j = np.flatnonzero((east > x0) & (east < x1)), np.flatnonzero((north > y0) & (north < y1))
        if len(i) and len(j):
            here = np.ix_(j, i)
            inside = shapely.contains_xy(shape, *np.meshgrid(east[i], north[j]))
            z[here] = np.where(inside, limit(z[here], height), z[here]).astype(z.dtype)
    return z
