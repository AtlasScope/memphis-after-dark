"""Street walls above the Cobblestone Landing, which a raster of the ground can only show as steep slopes.

Lines from OpenStreetMap, moved to the lidar, from north to south with the river on the right; next to each the street level
and the level at the foot, NAVD88 metres, read from the survey of 2017 every 14 metres. The old stair at Beale Street's end
of the walk was in the way of the survey and is left out of the levels.
"""
import numpy as np
import shapely

WALLS = [
    ([(430.4, 178.5), (421.4, 152.0), (401.1, 88.1), (384.3, 35.9), (373.3, 3.2)],
     [(0.0, 71.99, 70.59), (14.2, 71.98, 70.31), (28.4, 71.96, 69.87), (42.5, 71.96, 69.49), (56.7, 71.91, 68.86), (70.9, 71.85, 68.86), (85.1, 71.77, 68.98), (99.3, 71.68, 69.12), (113.5, 71.65, 69.16), (127.6, 71.61, 69.28), (141.8, 71.62, 69.36), (156.0, 71.63, 69.53), (170.2, 71.62, 70.63), (184.4, 71.66, 71.32)]),
    ([(363.8, -26.5), (352.1, -65.9), (339.6, -99.9), (337.4, -105.8)],
     [(0.0, 71.93, 71.3), (13.9, 72.08, 70.45), (27.9, 72.23, 69.76), (41.8, 72.37, 69.66), (55.7, 72.57, 69.75), (69.7, 72.73, 69.67), (83.6, 72.81, 69.71)]),
    ([(331.2, -120.2), (324.2, -136.3), (297.4, -189.3), (268.3, -245.5), (265.9, -250.0), (243.2, -292.5), (225.6, -327.7), (216.6, -345.0), (206.4, -362.7), (199.4, -373.0)],
     [(0.0, 73.15, 69.55), (14.3, 73.32, 69.61), (28.5, 73.33, 69.58), (42.8, 73.19, 69.45), (57.1, 72.92, 69.35), (71.3, 72.59, 69.22), (85.6, 72.28, 69.01), (99.8, 72.02, 68.78), (114.1, 71.77, 68.55), (128.4, 71.49, 68.17), (142.6, 71.3, 67.83), (156.9, 71.22, 67.48), (171.2, 71.18, 67.16), (185.4, 71.12, 66.93), (199.7, 71.04, 66.84), (213.9, 70.97, 66.91), (228.2, 70.87, 66.92), (242.5, 70.82, 66.91), (256.7, 70.74, 66.9), (271.0, 70.69, 66.82), (285.3, 70.75, 67.72)]),
]
BOX = (185.0, -385.0, 445.0, 192.0)
EDGE = 0.95  # the street ends this far on the river side of the mapped line
FALL = 0.09  # of the bank below the wall, metres per metre
FAR = 7.0


def levels(k, s):
    """Street level and foot level at metres s along wall k. The foot is meant 4 metres out from the line."""
    t = np.array(WALLS[k][1])
    return np.interp(s, t[:, 0], t[:, 1]), np.interp(s, t[:, 0], t[:, 2])


def cut(q, z):
    """Makes the step upright: the street runs level to its edge, the bank starts right below it."""
    z = np.array(z, float)
    pts = shapely.points(q)
    for k, (line, _) in enumerate(WALLS):
        g = shapely.LineString(line)
        near = np.flatnonzero(shapely.distance(g, pts) < FAR)
        s = shapely.line_locate_point(g, pts[near])
        inside = (s > 0.4) & (s < g.length - 0.4)
        near, s = near[inside], s[inside]
        a = shapely.get_coordinates(shapely.line_interpolate_point(g, np.maximum(s - 0.5, 0)))
        b = shapely.get_coordinates(shapely.line_interpolate_point(g, np.minimum(s + 0.5, g.length)))
        d = (b - a) / np.linalg.norm(b - a, axis=1, keepdims=True)
        v = q[near] - (a + b) / 2
        out = v[:, 0] * d[:, 1] - v[:, 1] * d[:, 0]
        top, foot = levels(k, s)
        up = (out > -1.0) & (out < EDGE)
        z[near[up]] = np.maximum(z[near[up]], top[up])
        low = out >= EDGE
        z[near[low]] = np.minimum(z[near[low]], (foot + (4.0 - out) * FALL)[low])
    return z
