"""Ground under and beside these buildings that the rasters get wrong, for pipeline/ground.py.

    z = settle(z, east, north)    z: NAVD88 metres, rows from the north; east, north: coordinates of its columns and rows

The survey of 2017 still shows the bluff as it was before the art museum: up to three metres above the terrace in the
museum's wide mouth, and up to four along its south side, where the sloping brick now runs down to the pavement of Union
Avenue. Here it is taken down to just below what artmuseum.py draws. And the tunnel that leads from the low car park below
Front Street to the halls (way 1535991162 of the map) keeps its cover: pipeline/roads/earthworks.py cuts it open like an
underpass, seven metres deep in front of the Cannon Center. Doing it twice changes nothing.
"""
import numpy as np
import shapely
from shapely import affinity

FLOOR = 82.2  # gallery floor of the museum, NAVD88
TURN, AT = np.radians(-18.3), (425.0, -85.7)  # as in area.py


def museum(shape):
    """From the museum's axes to the scene."""
    return affinity.translate(affinity.rotate(shape, TURN, origin=(0, 0), use_radians=True), *AT)


def axes(east, north):
    """From the scene to the museum's axes."""
    e, n = np.asarray(east) - AT[0], np.asarray(north) - AT[1]
    return e * np.cos(TURN) + n * np.sin(TURN), n * np.cos(TURN) - e * np.sin(TURN)


def union_avenue(east, north):
    """Height of the pavement along the museum's south side, and of the beds that rise from it to the wall."""
    u, v = axes(east, north)
    return FLOOR + np.interp(u, (-60, -27, -13, -1, 38, 48, 54), (-8.9, -6.4, -5.1, -4.2, -1.4, -0.5, -0.1)) + np.clip((v + 45) / 12, 0, 0.35)


def deliveries(east, north):
    """The level court before the shutters in the north west, and the ramp that leads down to it from the street."""
    u, v = axes(east, north)
    street = np.interp(u, (-43, -27, -10), (-9.6, -8.5, -6.8))
    return FLOOR + np.minimum(-9.1 + np.clip((v - 44.5) / 3.5, 0, 1) * (street + 9.1), street)


# (outline, height or function of east and north, whether the ground may stand no higher or no lower than that)
PLACES = [
    (museum(shapely.Polygon([(-45.0, -17.0), (-45.0, 17.0), (-27.0, 8.0), (-17.0, 7.5), (-17.0, -7.5), (-27.0, -8.0)])), FLOOR - 4.9, np.minimum),  # terrace, steps
    (museum(shapely.box(-38.0, -38.0, 41.5, 37.0)), FLOOR - 2.0, np.minimum),  # the rest of the house
    (museum(shapely.box(-46.0, -50.0, 46.0, -38.0)), union_avenue, np.minimum),
    (museum(shapely.box(-37.6, 37.0, -17.6, 48.0)), deliveries, np.minimum),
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
            ee, nn = np.meshgrid(east[i], north[j])
            wanted = limit(z[here], height(ee, nn) if callable(height) else height)
            z[here] = np.where(shapely.contains_xy(shape, ee, nn), wanted, z[here]).astype(z.dtype)
    return z
