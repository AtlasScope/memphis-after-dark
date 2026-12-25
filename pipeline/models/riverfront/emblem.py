"""The emblem of Mud Island River Park: a steamboat seen from the bow whose decks are the words MUD ISLAND.

Drawn by hand after photographs of the sign on Front Street. Units: the width of the hull is 1, the origin lies in the
middle of the lower edge of RIVER PARK.
"""
import numpy as np
import shapely
from shapely.geometry import Polygon

from .kit import word

CX, BASE, SPAN = 656.0, 1305.0, 1012.0  # the drawing sheet: x to the right, y down


def _on(points):
    return Polygon([((x - CX) / SPAN, (BASE - y) / SPAN) for x, y in points])


def _bar(x0, y0, x1, y1):
    return _on([(x0, y1), (x1, y1), (x1, y0), (x0, y0)])


def _block(x0, y0, x1, y1, tl=0, tr=0, br=0, bl=0):
    """A letter's body: a rectangle with some corners rounded."""
    out = []
    for cx, cy, r, a in ((x0 + tl, y0 + tl, tl, 180), (x1 - tr, y0 + tr, tr, 270), (x1 - br, y1 - br, br, 0), (x0 + bl, y1 - bl, bl, 90)):
        for d in np.linspace(0, 90, 5 if r else 1):
            t = np.radians(a + d)
            out.append((cx + r * np.cos(t), cy + r * np.sin(t)))
    return _on(out)


def hull():
    return _on([(150, 1085), (1162, 1085), (1156, 1118), (1130, 1134), (1092, 1140), (1072, 1166), (722, 1166), (690, 1182), (663, 1218), (638, 1182), (608, 1166), (252, 1166), (222, 1140), (182, 1132), (156, 1112)])


def boat():
    """Upper deck, pilot house and the two stacks with their crowns."""
    deck = _on([(350, 592), (943, 592), (940, 566), (918, 540), (882, 528), (412, 528), (376, 540), (353, 566)])
    parts = [deck, _bar(530, 318, 768, 350)]
    for x in (502, 788):
        parts.append(_on([(x - 37, 530), (x + 37, 530), (x + 37, 205), (x + 46, 178), (x + 34, 160), (x + 46, 128), (x + 22, 146), (x + 10, 126), (x, 146), (x - 10, 126), (x - 22, 146), (x - 46, 128), (x - 34, 160), (x - 46, 178), (x - 37, 205)]))
    house = _on([(584, 530), (716, 530), (716, 418), (740, 386), (560, 386), (584, 418)]).difference(_bar(600, 425, 696, 455))
    return shapely.union_all(parts + [house])


def words():
    """MUD and ISLAND in block letters with slits for counters."""
    m = _block(365, 625, 612, 830, tr=42).difference(shapely.union_all([_bar(455, 692, 470, 832), _bar(533, 692, 548, 832), _bar(360, 662, 374, 806), _bar(604, 664, 616, 806)]))
    u = _block(618, 625, 782, 830, bl=40, br=40).difference(_bar(700, 620, 714, 780))
    d = _block(790, 625, 940, 830, tr=48, br=48).difference(_block(856, 672, 872, 784, tr=8, br=8))
    i = _bar(218, 848, 274, 1068).union(_bar(205, 848, 286, 872)).union(_bar(205, 1044, 286, 1068))
    s = _block(300, 848, 446, 1068, tl=44, tr=38, br=44, bl=38).difference(_on([(366, 898), (366, 926), (450, 966), (450, 925), (384, 896)])).difference(_on([(296, 962), (296, 992), (364, 1020), (384, 1018), (384, 1000)]))
    l = shapely.union_all([_bar(462, 848, 546, 872), _bar(474, 860, 534, 1068), _on([(462, 1068), (612, 1068), (612, 962), (546, 938), (534, 938), (534, 1044), (462, 1044)])])
    a = _block(620, 848, 776, 1068, tr=44).difference(shapely.union_all([_block(692, 898, 706, 962, tr=6), _bar(692, 1002, 706, 1070)]))
    n = _block(786, 848, 940, 1068, tr=44).difference(_bar(862, 902, 877, 1070))
    d2 = _block(950, 848, 1106, 1068, tr=48, br=48).difference(_block(1018, 896, 1034, 1022, tr=8, br=8))
    return shapely.union_all([m, u, d, i, s, l, a, n, d2])


def park():
    """RIVER PARK under the hull."""
    x = lambda v: (v - CX) / SPAN
    return shapely.union_all(word("RIVER", "cinzel", 800, x(222), x(640), 0.0, 0.094) + word("PARK", "cinzel", 800, x(708), x(1090), 0.0, 0.094))


def whole():
    return shapely.union_all([hull(), boat(), words(), park()])
