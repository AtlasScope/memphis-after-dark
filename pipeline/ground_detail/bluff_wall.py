"""The low wall on the uphill side of the Bluff Walk, read from the lidar of 2017: where the ground steps up beside the walk.

The picture is no guide here, because the wall throws a shadow over the paving at its foot. In the lidar the walk is level
right up to the wall, 2.6 metres wide in the middle of all readings.
"""
import numpy as np
import shapely

FACES = {
    "bluff walk middle": [
        [(-34.8, -721.0), (-37.9, -726.1), (-40.9, -731.3), (-44.0, -736.4), (-47.2, -741.5), (-50.2, -746.7), (-53.3, -751.8), (-56.4, -757.0), (-59.4, -762.2), (-62.6, -767.3), (-65.6, -772.5), (-68.6, -777.7), (-71.4, -782.9), (-74.1, -788.3), (-77.0, -793.5), (-79.9, -798.7),
         (-82.9, -804.0), (-86.0, -809.2), (-89.0, -814.3), (-92.1, -819.5), (-95.2, -824.7), (-98.3, -829.8), (-101.3, -835.0), (-104.5, -840.1), (-107.6, -845.2), (-110.6, -850.4), (-113.7, -855.5), (-116.8, -860.6), (-120.0, -865.7), (-123.1, -870.9), (-126.0, -876.0), (-127.9, -879.5)],
        [(-132.6, -887.2), (-135.2, -892.6), (-137.7, -898.1), (-140.5, -903.5), (-143.3, -908.7), (-146.2, -914.0), (-149.2, -919.2), (-152.3, -924.4), (-155.2, -929.6), (-158.2, -934.8), (-161.2, -940.0), (-164.2, -945.2), (-167.2, -950.4), (-170.2, -955.6), (-173.1, -960.8), (-176.1, -966.0),
         (-179.1, -971.2), (-182.1, -976.5), (-184.9, -981.7), (-185.9, -983.5)]],
    "bluff walk south": [
        [(-296.3, -1142.0), (-301.2, -1145.5), (-306.0, -1148.9), (-310.8, -1152.4), (-315.4, -1156.1), (-319.4, -1160.3), (-323.0, -1165.0), (-326.6, -1169.8), (-330.2, -1174.6), (-333.9, -1179.3), (-337.6, -1184.1), (-341.2, -1188.9), (-344.8, -1193.7), (-348.5, -1198.4), (-352.2, -1203.2),
         (-355.8, -1207.9), (-359.4, -1212.7), (-363.0, -1217.5), (-366.7, -1222.3), (-370.3, -1227.1), (-374.0, -1231.8), (-377.7, -1236.5), (-381.3, -1241.3), (-385.0, -1246.1), (-388.7, -1250.8), (-392.3, -1255.6), (-395.9, -1260.4), (-399.6, -1265.1), (-403.2, -1269.9), (-406.9, -1274.6),
         (-410.5, -1279.4), (-414.0, -1284.2), (-417.4, -1289.1), (-420.9, -1294.0), (-424.4, -1298.9), (-425.0, -1299.7)]],
}
FRONT = 0.15  # the wall is drawn this much nearer to the walk, to hide where the coarse land climbs towards it
WIDE = 2.42  # the paving, from the foot of the wall to its edge above the slope
LEVEL = 1.25  # from here to the wall the walk keeps its height
PAST = 1.5  # beyond the ends of a wall all this fades out


def aside(line, d):
    """Every point of a line moved d metres to the left of somebody walking along it: uphill, for these."""
    p = np.asarray(line, float)
    t = np.gradient(p, axis=0)
    t /= np.linalg.norm(t, axis=1, keepdims=True)
    return p + np.stack([-t[:, 1], t[:, 0]], 1) * d


def middle(face, step=2):
    """Middle of the walk along one stretch of the wall, for the plan."""
    return [(round(float(e), 1), round(float(n), 1)) for e, n in aside(face, -(FRONT - 0.02 + WIDE / 2))[::step]]


LINES = [shapely.LineString(f) for faces in FACES.values() for f in faces]


def near(p):
    """For points (n, 2): how far they lie before the wall (negative behind it, infinite away from it), the way out from it, and
    a weight that fades beyond the ends, so that the paving gets no step where a wall stops."""
    p = np.atleast_2d(np.asarray(p, float))
    far, out, weight = np.full(len(p), np.inf), np.zeros((len(p), 2)), np.zeros(len(p))
    for line in LINES:
        q = shapely.points(p)
        k = np.flatnonzero(shapely.dwithin(line, q, 3.0))
        if not len(k):
            continue
        s = shapely.line_locate_point(line, q[k])
        at = lambda u: shapely.get_coordinates(shapely.line_interpolate_point(line, np.clip(u, 0, line.length)))
        foot, t = at(s), at(s + 0.5) - at(s - 0.5)
        t /= np.linalg.norm(t, axis=1, keepdims=True)
        way = np.stack([t[:, 1], -t[:, 0]], 1)  # to the river
        past = np.abs(((p[k] - foot) * t).sum(1)) * ((s < 0.01) | (s > line.length - 0.01))
        w = np.clip(1 - past / PAST, 0, 1)
        k, foot, way, w = (v[w > 0] for v in (k, foot, way, w))
        far[k], out[k], weight[k] = ((p[k] - foot) * way).sum(1), way, w
    return far, out, weight


def before(p):
    """The same points, but none nearer to the wall than the level part of the walk: where to read the height of the paving."""
    p = np.atleast_2d(np.asarray(p, float))
    d, out, w = near(p)
    return p + out * np.where(d > -0.5, np.maximum(LEVEL - d, 0) * w, 0.0)[:, None]


def tops(p, out, d, height):
    """Height of the cap above the walk for points d metres before the wall: it follows the ground behind it, knee to chest high."""
    foot = p - out * d[:, None]
    behind = np.maximum(height(foot - out * 0.6), height(foot - out * 0.3))
    return np.clip(behind - height(foot + out * LEVEL) + 0.08, 0.60, 1.35)


def pull(p, height):
    """Metres by which the paving pretends to lie higher in depth: the land, drawn from posts 1.25 m apart, climbs before the
    wall. Less than the wall is high, so that from above the walk never shows through the cap. height: of points (n, 2)."""
    p = np.atleast_2d(np.asarray(p, float))
    d, out, w = near(p)
    up = np.zeros(len(p))
    k = np.flatnonzero((d > -0.5) & (d < 1.5))
    if len(k):
        t = np.clip((1.5 - np.maximum(d[k], 0)) / 1.1, 0, 1)
        up[k] = (tops(p[k], out[k], d[k], height) - 0.22) * t * t * (3 - 2 * t) * w[k]
    return up
