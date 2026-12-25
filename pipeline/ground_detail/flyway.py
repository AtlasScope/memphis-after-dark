"""The Memphis Flyway of June 2026 and the ground below it, measured in photographs.

No survey is as young as the Flyway, and the line in OpenStreetMap lies some twenty metres too far north. Two press pictures
of 2026 show it whole, with eight piers of the three bridges behind it. The piers are known to the decimetre, so they give
the place, height and lens of both cameras; the footings open in the aerial picture of June 2025 fix the scale. The rails
traced in one picture meet those of the other within half a metre, and the old path beside it lands on the aerial picture
within a metre. A third picture, taken from much closer and found only afterwards, was used as a check: the plan drawn into it
fits within two decimetres. It also shows the girders, the heads of the columns and the bars of the rail.

Metres east and north; heights NAVD88. The rails are the middles of their timber caps.
"""
import numpy as np
import shapely

from shapes import Plan

START, END = 78.64, 78.09  # height of the deck where it leaves the path, and round the loop, 13 metres above the clearing
LEAN = 0.10  # the bars lean out by this much, so the deck is narrower than the caps are apart
JOINTS = (15.7, 36.7, 57.7)  # stouter posts where two lengths of rail meet, metres from the street
LEFT = [(-623.4, -1474.2), (-625.1, -1473.5), (-626.9, -1472.9), (-628.7, -1472.5), (-630.5, -1472.2), (-632.3, -1472.0), (-634.1, -1471.9), (-636.0, -1471.9), (-637.8, -1472.1), (-639.6, -1472.4), (-641.5, -1472.9), (-643.2, -1473.4), (-645.0, -1474.0), (-646.8, -1474.7), (-648.5, -1475.3), (-650.3, -1475.9), (-652.0, -1476.5), (-653.8, -1476.9), (-655.6, -1477.2), (-657.4, -1477.4), (-659.2, -1477.4), (-661.0, -1477.3), (-662.8, -1477.2), (-664.6, -1476.9), (-666.3, -1476.6), (-668.1, -1476.3), (-669.9, -1475.9), (-671.6, -1475.6), (-673.4, -1475.3), (-675.2, -1475.2), (-677.0, -1475.4), (-678.8, -1475.7), (-680.6, -1476.2), (-682.5, -1476.7), (-684.3, -1477.2), (-685.6, -1477.4)]
RIGHT = [(-623.4, -1471.1), (-625.2, -1470.5), (-626.9, -1470.1), (-628.7, -1469.7), (-630.5, -1469.4), (-632.4, -1469.2), (-634.2, -1469.1), (-636.0, -1469.1), (-637.9, -1469.2), (-639.7, -1469.4), (-641.5, -1469.8), (-643.2, -1470.2), (-645.0, -1470.7), (-646.7, -1471.3), (-648.5, -1471.9), (-650.2, -1472.6), (-651.9, -1473.1), (-653.7, -1473.6), (-655.5, -1474.0), (-657.3, -1474.2), (-659.1, -1474.3), (-660.9, -1474.3), (-662.8, -1474.1), (-664.6, -1473.8), (-666.4, -1473.4), (-668.1, -1472.9), (-669.7, -1472.1), (-671.2, -1471.1), (-672.3, -1469.8), (-673.4, -1468.7), (-674.5, -1467.6), (-675.3, -1466.2), (-676.3, -1464.8), (-677.2, -1463.4), (-678.1, -1462.0), (-679.0, -1460.8)]
FRONT = [(-686.3, -1477.1), (-686.8, -1476.4), (-687.2, -1475.1), (-687.5, -1473.7), (-687.5, -1472.3), (-687.5, -1470.9), (-687.2, -1469.5), (-686.9, -1468.1), (-686.3, -1466.8), (-685.6, -1465.6), (-684.8, -1464.5), (-683.8, -1463.4), (-682.8, -1462.4), (-681.6, -1461.6), (-680.4, -1460.9), (-679.5, -1460.5)]
VOID = [(-682.9, -1473.5), (-683.3, -1473.2), (-683.5, -1472.4), (-683.2, -1470.9), (-682.7, -1469.3), (-682.0, -1467.8), (-681.1, -1466.4), (-680.3, -1465.5), (-679.7, -1465.3), (-678.6, -1466.5), (-677.7, -1467.8), (-676.8, -1469.1), (-675.8, -1470.3), (-675.2, -1471.4), (-675.3, -1471.9), (-676.0, -1472.2), (-677.9, -1472.5), (-680.2, -1472.9)]
# Three bundles of columns: pads of June 2025 under the walk, two pedestals on one long beam under the loop
PADS = [(-636.0, -1470.3), (-659.0, -1475.5), (-682.4, -1473.5), (-678.3, -1464.8)]
# At the river two columns meet under the fork of the walk and one stands under either end of the loop: foot, height over the
# ground there, head. All four are seen in two or three pictures, the heads fit within 0.2 metres.
COLUMNS = [(-682.7, -1474.9, 0.40, -671.6, -1473.7), (-682.3, -1473.1, 1.20, -683.7, -1463.6), (-678.7, -1465.2, 1.20, -671.6, -1473.6), (-678.9, -1465.0, 1.20, -686.7, -1474.0)]
# From the two other pads one column to either girder and one to the middle: how far east the heads stand. One column of each
# bundle is seen (the first at the first pad, the last at the second), the others are hidden and follow from it.
BUNDLES = [(PADS[0], -632.6, -632.6, -640.0), (PADS[1], -655.0, -655.0, -660.7)]
# Trunks laid down and set upright for the birds, and posts with nest boxes: (east, north, east, north, thickness), (east, north, height)
LOGS = [(-670.2, -1462.6, -665.6, -1455.2, 0.23), (-679.9, -1463.1, -679.6, -1458.9, 0.20), (-688.0, -1462.8, -685.6, -1459.1, 0.17), (-692.8, -1457.3, -688.1, -1454.6, 0.18), (-675.0, -1458.2, -674.5, -1455.0, 0.16), (-683.7, -1455.8, -685.0, -1450.7, 0.17), (-679.1, -1451.6, -679.3, -1448.9, 0.13), (-681.8, -1487.6, -683.2, -1485.5, 0.17), (-677.7, -1487.4, -677.8, -1482.3, 0.18)]
SNAGS = [(-676.7, -1455.6, 2.7), (-684.7, -1452.8, 3.5), (-671.1, -1460.9, 4.4), (-676.4, -1485.0, 4.9)]
BOXES = [(-673.7, -1455.1, 6.3), (-684.5, -1453.1, 6.6), (-682.4, -1487.6, 5.1)]

# Floor between the path along the street and the deck: south edge, north edge, back again
APPROACH = [(-619.6, -1474.3), (-619.6, -1471.0), (-623.5, -1471.0), (-623.5, -1474.3)]
PANEL = (-658.4, -1476.85, 180.0)  # board about the birds: place, and which way its reader looks, degrees

SHAPES = Plan()
ribbon, area = SHAPES.ribbon, SHAPES.area
# The path along the street, poured anew after the works: line of OpenStreetMap between the ends the aerial picture shows
ribbon("flyway path", "pale", [(-601.2, -1441.8), (-606.5, -1448.8), (-611.1, -1458.2), (-615.6, -1468.9), (-619.3, -1475.2), (-624.5, -1481.2), (-631.2, -1487.0)], [4.8, 4.2, 3.6, 3.6, 3.4, 2.6, 2.4], snap=0.0)
area("flyway threshold", "pale", [(-617.0, -1466.6), (-620.3, -1469.6, "*"), (-620.3, -1475.7, "*"), (-621.6, -1478.0), (-618.6, -1474.0), (-616.6, -1470.0)], snap=0.0)
STONES = [
    [(-682.4, -1449.6), (-679.9, -1450.9), (-678.3, -1453.5), (-675.8, -1455.4), (-672.1, -1455.9), (-672.0, -1458.2), (-672.7, -1460.5), (-672.2, -1463.9), (-673.2, -1467.0), (-673.4, -1470.0), (-674.2, -1474.0), (-673.6, -1478.0), (-674.8, -1481.2), (-676.5, -1483.0), (-678.0, -1484.8), (-678.9, -1486.7), (-682.1, -1487.4), (-684.5, -1485.7), (-686.8, -1484.0), (-688.4, -1481.0), (-691.0, -1477.3), (-691.6, -1474.0), (-690.8, -1471.5), (-688.6, -1469.0), (-687.8, -1466.0), (-687.4, -1462.8), (-685.8, -1460.7), (-683.7, -1458.4), (-682.9, -1455.7), (-683.1, -1453.0), (-684.1, -1451.0)],
    [(-660.1, -1452.3), (-655.9, -1451.3), (-651.7, -1450.7), (-648.6, -1450.2), (-646.0, -1451.4), (-642.5, -1457.7), (-640.2, -1461.7), (-640.0, -1465.0), (-638.6, -1468.0), (-636.4, -1470.8), (-638.8, -1474.2), (-643.6, -1476.2), (-649.0, -1478.6), (-655.0, -1480.4), (-660.6, -1480.2), (-664.2, -1477.4), (-664.4, -1473.6), (-660.4, -1470.2), (-656.4, -1467.0), (-653.7, -1463.6), (-654.2, -1461.2), (-656.7, -1457.8), (-659.2, -1454.9)],
]
for k, ring in enumerate(STONES):
    area(f"flyway stones {k}", "limestone", ring, snap=0.0)
# Everything the works laid bare in 2025 lies under shredded bark now, set with shrubs and young trees
area("flyway mulch", "mulch", [(-607.4, -1444.6), (-612.0, -1443.5), (-620.0, -1443.0), (-631.0, -1443.6), (-642.9, -1444.5), (-658.6, -1446.6), (-671.0, -1447.6), (-683.6, -1448.6), (-688.5, -1452.5), (-693.5, -1457.5), (-694.5, -1464.0), (-697.5, -1470.0), (-700.5, -1476.0), (-698.5, -1481.5), (-692.9, -1485.7), (-684.0, -1489.0), (-677.0, -1489.0), (-668.0, -1484.5), (-661.4, -1482.0), (-651.0, -1481.2), (-642.0, -1479.8), (-634.0, -1478.0), (-627.0, -1478.6), (-622.6, -1477.0), (-620.5, -1470.0), (-616.4, -1460.5), (-612.0, -1451.0)], snap=0.0)
area("flyway street bed", "mulch", [(-601.6, -1445.0), (-604.9, -1449.4), (-609.3, -1458.9), (-612.9, -1466.4), (-615.8, -1472.8), (-614.4, -1474.4), (-610.8, -1466.6), (-606.9, -1457.0), (-603.4, -1449.4)], snap=0.0)


def deck():
    """Outline of the floor with the opening in the loop."""
    outline = shapely.Polygon([*LEFT, *FRONT, *RIGHT[::-1]]).buffer(0)
    opening = shapely.Polygon(VOID).buffer(LEAN * 0.4)
    street = shapely.box(-623.45, -1480, -610, -1465)  # square end at the threshold
    return shapely.union(outline.buffer(-LEAN), shapely.intersection(outline.buffer(-LEAN), street)).difference(opening)


def level(p):
    """NAVD88 height of the deck at points (n, 2): down a little to the loop, level from there."""
    return START + (END - START) * np.clip((-623.4 - np.atleast_2d(p)[:, 0]) / 41.0, 0, 1)


def approach_level(p, ground):
    """Scene height of that floor at points (n, 2): from the path to the deck, but never under the ground beside it."""
    p = np.atleast_2d(p)
    t = np.clip((-619.6 - p[:, 0]) / 3.85, 0, 1)
    start = np.ravel(ground(np.stack([np.full(len(p), -619.6), p[:, 1]], 1))) + 0.045
    return np.maximum(start * (1 - t) + (START - 56.092) * t, np.ravel(ground(p)) + 0.045)


def girders():
    """Webs of the three girders: one inside either edge of the walk, the northern one as seen, and one along the river."""
    def inside(line, side, s, d):
        g = shapely.LineString(line)
        t = np.arange(s[0], s[-1] + 0.01, 0.8)
        a, b = (shapely.get_coordinates(shapely.line_interpolate_point(g, t + k)) for k in (-0.2, 0.2))
        w = (b - a) / np.linalg.norm(b - a, axis=1, keepdims=True)
        return (a + b) / 2 + np.stack([-w[:, 1], w[:, 0]], 1) * side * np.interp(t, s, d)[:, None]
    north = inside(RIGHT, 1, [0.4, 45.5, 48.8, 55.0, 58.2, 61.4], [0.55, 0.62, 1.0, 1.12, 0.72, 0.60])
    south = inside(LEFT, -1, [0.4, 63.0], [0.60, 0.60])
    river = inside(FRONT, -1, [1.2, 16.6], [0.75, 0.75])
    return north, south, river


def rails():
    """The caps as two lines with the open side on the left: once round the outside from the street and back, and round the opening."""
    outer = np.array([*LEFT, *FRONT, *RIGHT[::-1]], float)
    inner = np.array(VOID, float)
    return outer, inner if shapely.Polygon(inner).exterior.is_ccw else inner[::-1]


def lamps():
    """Small lamps under the caps, every four metres or so: east, north, height in the scene, and the way along the rail there."""
    out = []
    for line, closed in zip(rails(), (False, True)):
        g = shapely.LineString(line if not closed else [*line, line[0]])
        s = np.arange(1.9, g.length - 1.0, 4.1)
        a, b = (shapely.get_coordinates(shapely.line_interpolate_point(g, s + d)) for d in (-0.2, 0.2))
        d = (b - a) / np.linalg.norm(b - a, axis=1, keepdims=True)
        p = (a + b) / 2 + np.stack([d[:, 1], -d[:, 0]], 1) * 0.10
        out += [(*q, y - 56.092 + 0.99, *w) for q, y, w in zip(p, level(p), d)]
    return out
