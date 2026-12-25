"""The tall old building with its chimney at Florida Street, south of downtown.

Outline from the 0.3 m aerial picture of 10 June 2025 (USDA NAIP), heights from the 2017 laser survey. Storeys and windows follow the
frames that show in the leaning picture of its west wall; the material is assumed.
"""
import numpy as np
import shapely

from kit import DARK, PAINT, Works, boxes, level, shell
from north import BRICK, PALE, TAR


def florida():
    """A mill or store of nine floors, alone among low sheds, with a chimney 42 metres tall. It is seen from the bridges."""
    w = Works("industry.florida", -150, -2960, mid=None, fine=450)
    g = float(level(-150, -2965))
    frame, k = (150, 140, 128), {"mat": 11, "floor": g, "roof": TAR}
    big = (5.2, 3.75, 4.0, 2.3)
    w.hall([(-180, -2943.5), (-173, -2943.5), (-173, -2978), (-180, -2978)], 27.6, wall=frame, windows=big, **k)
    w.hall([(-132, -2943.5), (-125.5, -2943.5), (-125.5, -2978), (-132, -2978)], 27.8, wall=frame, windows=big, **k)
    w.hall([(-173, -2943.5), (-132, -2943.5), (-132, -2978), (-173, -2978)], 30.8, wall=frame, windows=big, **k)
    w.hall([(-161, -2943.2), (-144.5, -2943.2), (-144.5, -2957), (-161, -2957)], 39.4, wall=(142, 122, 106), windows=(4.2, 4.0, 1.6, 1.5), **k)
    w.hall([(-154, -2973), (-149, -2973), (-149, -2977.6), (-154, -2977.6)], 34.0, wall=(142, 122, 106), **k)
    for e, n in ((-167.5, -2944.6), (-159, -2954), (-157, -2966), (-137, -2952), (-137, -2960), (-137, -2967)):
        boxes(w.b, w.p(e, n, g + 31.6), (2.0, 1.2, 2.0), color=PALE)
    w.hall([(-182, -2978), (-124, -2978), (-124, -2986), (-182, -2985)], 5.4, wall=(186, 184, 176), roof=PALE, doors=6, floor=g)
    # Brick chimney, iron bands round it.
    at = w.p(-116.5, -2951.1, 0)
    shell(w.b, at, [(1.6, g - 0.6), (1.45, g + 12), (1.25, g + 27), (1.08, g + 40.2), (1.3, g + 40.6), (1.3, g + 41.6), (0.9, g + 41.6), (0.9, g + 39)], 16, color=(124, 74, 58), mat=BRICK, stain=0.06)
    for y in np.arange(5, 40, 5.0):
        r = 1.62 - 0.0135 * y
        shell(w.m, at, [(r + 0.03, g + y), (r + 0.03, g + y + 0.16)], 16, color=DARK, mat=PAINT)
    w.block(shapely.Point(-116.5, -2951.1).buffer(1.3), g + 41.6)
    boxes(w.f, w.p(-116.5, -2951.1, g + 20), (1.8, 41, 1.8), color=(124, 74, 58))
    w.place("florida-street", "Nine floors on Florida Street", "Concrete frames with wide windows, a tower on the roof and a brick chimney 42 metres tall. What was made here, we could not find out.",
            "Outlines from the aerial picture of June 2025, heights from the 2017 laser survey, address from the county's list. Storeys and windows after the frames visible in the picture; the material is assumed.",
            [(-180, -2943), (-114, -2943), (-114, -2986), (-182, -2986)], g + 41)
    return w


def build():
    return [florida()]
