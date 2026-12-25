"""Shapes and plumage. Lengths and spans are the usual ones of the kinds; the rest is drawn after them by eye.

Every kind gives its body as {station: (z, y, half width, height above the axis, height below)} in millimetres, flying and,
where it rests in the scene, standing. Colours are sRGB 0..255 as they look in even daylight.
"""
import numpy as np

import shape as S
from shape import HALFWAY, POINTED, ROUNDED, Plan

mix = lambda a, b, t: np.asarray(a, float) + (np.asarray(b, float) - np.asarray(a, float)) * np.clip(np.asarray(t, float), 0, 1)[..., None]
step = lambda a, b, x: np.clip((np.asarray(x, float) - a) / (b - a), 0, 1)

WHITE, SNOW, BLACK, SOOT = (226, 225, 220), (236, 235, 231), (24, 24, 26), (44, 42, 42)


class Kind:
    """One kind. Colours are functions: skin(k, side) with k the station and side 0 back to 1 belly; over(s, c) and
    under(s, c) for the wing with s along the span and c from the leading edge back; fan(t, r) for the tail."""

    rest = None
    legs = None
    stand = 0.0
    floats = 0.0  # how deep it lies in the water

    def __init__(self, name, **kw):
        self.name = name
        self.__dict__.update(kw)


def metres(points, k=1.0):
    return {i: tuple(np.array(v, float) / 1000 * k) for i, v in points.items()}


def plain(c):
    return lambda a, b: np.broadcast_to(np.asarray(c, float), np.broadcast(np.asarray(a), np.asarray(b)).shape + (3,))


def split(back, belly, at=0.5, soft=0.12, head=None, bill=None, neck=None):
    """Dark above and pale below, with a head, a neck and a bill of their own if given."""

    def f(k, v):
        c = mix(back, belly, step(at - soft, at + soft, v))
        if neck is not None:
            c = np.where((k < 11.5)[..., None], np.asarray(neck, float), c)
        if head is not None:
            c = np.where((k < 7.5)[..., None], np.asarray(head, float), c)
        if bill is not None:
            c = np.where((k < 3.5)[..., None], np.asarray(bill, float), c)
        return c

    return f


def tips(base, tip, at, soft=0.05):
    return lambda s, c: mix(base, tip, step(at - soft, at + soft, s))


KINDS = []
add = KINDS.append

# Ring-billed gull: 48 cm, wings 117 cm. Pale grey mantle, black wing tips with white spots, yellow bill with a ring.
grey, pale = (166, 172, 179), (214, 216, 216)
add(Kind(
    "gull",
    span=1.17,
    body=metres({0: (-205, -3, 1, 1, 1), 1: (-196, 0, 4, 5, 6), 2: (-178, 2, 5, 6, 7), 3: (-165, 3, 7, 8, 8), 4: (-161, 5, 15, 15, 14), 5: (-138, 8, 24, 24, 22), 6: (-112, 6, 26, 25, 25), 8: (-86, 2, 30, 28, 32), 11: (-48, -2, 45, 36, 46), 13: (18, -4, 50, 38, 48), 15: (90, 0, 38, 31, 36), 17: (150, 5, 20, 17, 18), 18: (175, 6, 14, 9, 10)}),
    wing=dict(at=0.036, wrist=0.42, hand=0.62, chord=(0.152, 0.146, 0.1), forward=0.062, back=0.165, tips=POINTED),
    tail=dict(length=0.13, wide=0.05, shape=0.04, spread=13),
    skin=lambda k, v: np.where((k < 3.5)[..., None], mix((226, 186, 60), BLACK, (np.abs(k - 1) < 0.5) * 0.95), np.where((k < 9)[..., None], np.asarray(SNOW, float), mix(grey, SNOW, step(0.2, 0.34, v) + step(15.5, 16.5, k)))),
    over=lambda s, c: mix(mix(grey, BLACK, step(0.7, 0.78, s + 0.06 * c)), SNOW, step(0.9, 0.93, s) * (1 - step(0.94, 0.97, s)) * 0.9 + (c > 0.93) * (s < 0.6) * 0.7),
    under=lambda s, c: mix(mix(SNOW, (190, 193, 196), step(0.45, 0.68, s)), BLACK, step(0.76, 0.82, s)),
    fan=plain(SNOW),
    legs=(214, 190, 80),
    eye=(200, 190, 120),
    stand=0.125,
    floats=0.03,
    rest=metres({0: (-222, 236, 1, 1, 1), 1: (-212, 240, 4, 5, 6), 2: (-194, 243, 5, 6, 7), 3: (-181, 245, 7, 8, 8), 4: (-177, 248, 15, 15, 14), 5: (-153, 252, 24, 24, 22), 6: (-130, 245, 26, 24, 26), 8: (-108, 216, 29, 27, 31), 11: (-66, 172, 47, 42, 44), 13: (10, 160, 52, 46, 42), 15: (90, 166, 39, 35, 30), 17: (152, 178, 20, 16, 15), 18: (180, 183, 14, 9, 9)}),
    fold=dict(front=10.6, rear=16.2, tip=0.17),
))

# Double-crested cormorant: 80 cm, 118 cm. Black, long neck held a little kinked, orange skin at the bill.
add(Kind(
    "cormorant",
    span=1.18,
    body=metres({0: (-440, 26, 1, 1, 2), 1: (-420, 30, 4, 5, 5), 2: (-396, 31, 6, 7, 7), 3: (-375, 31, 9, 9, 11), 4: (-370, 32, 12, 13, 14), 5: (-342, 32, 19, 18, 19), 6: (-312, 27, 19, 18, 20), 8: (-240, 12, 20, 19, 21), 10: (-140, 2, 32, 28, 32), 11: (-90, -2, 48, 38, 44), 13: (20, -6, 58, 44, 50), 15: (130, -2, 44, 33, 38), 17: (210, 4, 22, 17, 19), 18: (240, 6, 15, 10, 11)}),
    wing=dict(at=0.04, wrist=0.4, hand=0.63, chord=(0.18, 0.165, 0.12), forward=0.04, back=0.1, tips=HALFWAY),
    tail=dict(length=0.17, wide=0.05, shape=0.18, spread=14),
    skin=lambda k, v: np.where((k < 3.5)[..., None], np.asarray((206, 128, 48), float), mix((30, 30, 33), (20, 20, 22), v)),
    over=lambda s, c: mix((58, 50, 44), (26, 26, 28), step(0.35, 0.6, s) + (c > 0.9) * 0.8),
    under=plain((36, 34, 34)),
    fan=plain((22, 22, 24)),
    legs=(24, 24, 26),
    eye=(60, 150, 150),
    floats=0.075,
    stand=0.06,
    rest=metres({0: (-196, 560, 1, 1, 2), 1: (-176, 563, 4, 5, 5), 2: (-152, 564, 6, 7, 7), 3: (-131, 563, 9, 9, 11), 4: (-126, 564, 12, 13, 14), 5: (-98, 562, 19, 18, 19), 6: (-72, 548, 19, 18, 20), 8: (-58, 470, 20, 19, 21), 10: (-52, 380, 30, 27, 31), 11: (-34, 330, 46, 40, 42), 13: (24, 236, 58, 48, 48), 15: (86, 146, 45, 37, 36), 17: (134, 76, 23, 18, 18), 18: (152, 48, 15, 10, 11)}),
    fold=dict(front=10.6, rear=16, tip=0.12),
))

# American white pelican: 155 cm, 270 cm. White, black flight feathers, a great orange bill resting on the breast.
bill = (222, 150, 66)
add(Kind(
    "pelican",
    span=2.7,
    body=metres({0: (-690, -18, 2, 2, 4), 1: (-590, -14, 13, 7, 22), 2: (-470, -6, 20, 9, 44), 3: (-385, 6, 24, 14, 58), 4: (-376, 14, 34, 28, 50), 5: (-335, 26, 46, 42, 44), 6: (-290, 26, 50, 46, 50), 7: (-255, 14, 56, 48, 74), 9: (-205, 0, 84, 64, 118), 11: (-120, -6, 122, 92, 132), 13: (60, -10, 134, 98, 128), 15: (270, 0, 98, 74, 88), 17: (420, 10, 50, 38, 42), 18: (470, 12, 34, 22, 24)}),
    wing=dict(at=0.1, wrist=0.46, hand=0.72, chord=(0.33, 0.35, 0.29), forward=0.1, back=0.2, tips=ROUNDED, slots=0.8),
    tail=dict(length=0.17, wide=0.13, shape=0.2, spread=16),
    skin=lambda k, v: np.where((k < 3.6)[..., None], mix(bill, (232, 172, 92), v), mix(SNOW, (240, 236, 220), v)),
    over=lambda s, c: mix(SNOW, BLACK, np.maximum(step(0.7, 0.74, s + 0.1 * c), step(0.52, 0.6, c) * step(0.16, 0.24, s))),
    under=lambda s, c: mix(SNOW, (30, 30, 32), np.maximum(step(0.7, 0.74, s + 0.06 * c), step(0.5, 0.58, c) * step(0.06, 0.12, s))),
    fan=plain(SNOW),
    legs=bill,
    eye=(60, 50, 40),
))

# Snow goose: 75 cm, 140 cm. White with black primaries, pink bill.
add(Kind(
    "snowGoose",
    span=1.42,
    body=metres({0: (-430, 14, 3, 4, 4), 1: (-420, 17, 10, 9, 9), 2: (-402, 20, 13, 15, 13), 3: (-384, 24, 15, 20, 16), 4: (-380, 26, 19, 23, 19), 5: (-350, 29, 27, 27, 26), 6: (-318, 24, 26, 25, 27), 8: (-240, 10, 25, 24, 27), 10: (-150, 0, 42, 36, 46), 11: (-105, -4, 62, 50, 66), 13: (25, -10, 74, 58, 74), 15: (150, -2, 56, 44, 54), 17: (240, 6, 28, 22, 24), 18: (268, 8, 19, 13, 14)}),
    wing=dict(at=0.052, wrist=0.42, hand=0.65, chord=(0.21, 0.19, 0.14), forward=0.055, back=0.15, tips=HALFWAY, slots=0.12),
    tail=dict(length=0.12, wide=0.07, shape=0.16, spread=15),
    skin=lambda k, v: np.where((k < 3.5)[..., None], np.asarray((214, 132, 126), float), mix(SNOW, (232, 224, 204), step(6.5, 4.5, k) * 0.6)),
    over=lambda s, c: mix(SNOW, BLACK, step(0.68, 0.72, s)),
    under=lambda s, c: mix((228, 228, 224), BLACK, step(0.68, 0.72, s)),
    fan=plain(SNOW),
    legs=(200, 120, 110),
    eye=(20, 18, 18),
))

# Canada goose: 95 cm, 160 cm. Black neck with a white chin strap, brown body, white under the tail.
def canada(k, v):
    c = mix((98, 84, 68), (176, 162, 142), step(0.32, 0.72, v))
    c = np.where((k > 15.6)[..., None], mix((70, 60, 52), SNOW, step(0.42, 0.52, v)), c)
    c = np.where((k < 10.4)[..., None], np.asarray(BLACK, float), c)
    c = np.where(((k > 4.6) & (k < 6.6) & (v > 0.42))[..., None], np.asarray(WHITE, float), c)
    return np.where((k < 3.5)[..., None], np.asarray((16, 16, 17), float), c)


add(Kind(
    "canadaGoose",
    span=1.62,
    body=metres({0: (-590, 14, 3, 4, 4), 1: (-578, 17, 10, 9, 9), 2: (-556, 20, 14, 15, 13), 3: (-534, 25, 16, 21, 17), 4: (-530, 27, 20, 24, 20), 5: (-496, 31, 29, 29, 28), 6: (-458, 26, 27, 26, 28), 8: (-340, 12, 25, 24, 27), 10: (-190, 0, 44, 38, 48), 11: (-135, -4, 70, 56, 74), 13: (25, -12, 86, 66, 86), 15: (180, -2, 64, 50, 62), 17: (285, 6, 32, 25, 28), 18: (318, 8, 22, 14, 16)}),
    wing=dict(at=0.06, wrist=0.42, hand=0.65, chord=(0.25, 0.225, 0.165), forward=0.06, back=0.17, tips=HALFWAY, slots=0.15),
    tail=dict(length=0.14, wide=0.08, shape=0.15, spread=15),
    skin=canada,
    over=lambda s, c: mix((104, 90, 74), (52, 46, 42), step(0.55, 0.75, s) + step(0.55, 0.62, c) * 0.8),
    under=lambda s, c: mix((122, 110, 96), (84, 76, 68), step(0.5, 0.6, c) + step(0.6, 0.7, s)),
    fan=lambda t, r: mix((226, 224, 218), BLACK, step(0.3, 0.42, t)),
    legs=(28, 28, 30),
    eye=(12, 12, 12),
    stand=0.2,
    floats=0.07,
    rest=metres({0: (-292, 742, 3, 4, 4), 1: (-280, 746, 10, 9, 9), 2: (-258, 750, 14, 15, 13), 3: (-236, 756, 16, 21, 17), 4: (-232, 758, 20, 24, 20), 5: (-198, 762, 29, 29, 28), 6: (-168, 740, 27, 26, 28), 8: (-156, 620, 25, 24, 27), 10: (-170, 440, 44, 38, 48), 11: (-140, 360, 70, 62, 70), 13: (10, 318, 88, 76, 82), 15: (170, 326, 66, 58, 58), 17: (275, 346, 33, 26, 27), 18: (308, 354, 22, 14, 16)}),
    fold=dict(front=10.8, rear=16.2, tip=0.16),
))

# Sandhill crane: 120 cm, 200 cm. Grey, red crown, neck and legs stretched out.
add(Kind(
    "crane",
    span=2.0,
    body=metres({0: (-790, 8, 1, 2, 2), 1: (-750, 11, 5, 6, 6), 2: (-700, 13, 8, 9, 9), 3: (-660, 15, 11, 12, 13), 4: (-655, 16, 14, 15, 15), 5: (-620, 18, 21, 21, 21), 6: (-585, 15, 21, 20, 22), 8: (-420, 6, 21, 20, 22), 10: (-200, -2, 42, 36, 44), 11: (-135, -4, 66, 54, 68), 13: (30, -10, 80, 62, 78), 15: (180, -2, 60, 48, 56), 17: (280, 6, 32, 26, 28), 18: (310, 8, 22, 15, 16)}),
    wing=dict(at=0.056, wrist=0.44, hand=0.7, chord=(0.3, 0.29, 0.23), forward=0.05, back=0.12, tips=ROUNDED, slots=0.85),
    tail=dict(length=0.15, wide=0.09, shape=0.1, spread=12),
    skin=lambda k, v: np.where((k < 3.5)[..., None], np.asarray((62, 60, 56), float), np.where(((k < 5.6) & (v < 0.4))[..., None], np.asarray((150, 40, 34), float), mix((150, 148, 144), (170, 168, 164), v))),
    over=lambda s, c: mix((146, 142, 136), (70, 68, 68), step(0.62, 0.76, s) + step(0.72, 0.8, c) * 0.5),
    under=lambda s, c: mix((172, 170, 166), (78, 76, 76), step(0.66, 0.78, s) + step(0.72, 0.8, c) * 0.35),
    fan=plain((128, 126, 124)),
    legs=(34, 34, 36),
    trail=0.3,
    eye=(190, 120, 40),
))

# Great blue heron: 120 cm, 185 cm. Slate grey, neck folded in flight, black plume over the eye.
def heron(k, v):
    c = mix((112, 124, 138), (90, 96, 104), step(0.5, 0.9, v))
    c = np.where((k < 11)[..., None], mix((148, 140, 140), (206, 202, 196), step(0.55, 0.8, v)), c)
    c = np.where(((k > 4.4) & (k < 6.6) & (v < 0.42))[..., None], mix(WHITE, (26, 28, 36), step(0.12, 0.2, v)), c)
    c = np.where(((k > 3.5) & (k < 6.6) & (v >= 0.42))[..., None], np.asarray(WHITE, float), c)
    return np.where((k < 3.5)[..., None], mix((120, 108, 84), (206, 176, 84), step(0.3, 0.6, v)), c)


neck = {0: (-470, -2, 1, 2, 2), 1: (-420, 0, 6, 7, 7), 2: (-375, 2, 9, 10, 10), 3: (-330, 4, 12, 13, 14), 4: (-325, 6, 14, 15, 15), 5: (-290, 12, 22, 22, 22), 6: (-255, 10, 22, 21, 24), 7: (-262, -28, 22, 20, 26), 8: (-248, -66, 26, 24, 26), 9: (-205, -62, 36, 40, 32), 10: (-160, -32, 48, 50, 46)}
add(Kind(
    "heron",
    span=1.85,
    body=metres(neck | {11: (-110, -14, 62, 54, 62), 13: (30, -10, 72, 58, 70), 15: (170, -2, 54, 44, 50), 17: (260, 6, 30, 24, 26), 18: (290, 8, 21, 14, 15)}),
    wing=dict(at=0.05, wrist=0.45, hand=0.7, chord=(0.31, 0.3, 0.24), forward=0.05, back=0.13, tips=ROUNDED, slots=0.35, camber=0.14),
    tail=dict(length=0.15, wide=0.08, shape=0.1, spread=12),
    skin=heron,
    over=lambda s, c: mix((120, 132, 146), (46, 50, 58), step(0.5, 0.62, s + 0.1 * c) + step(0.5, 0.6, c) * step(0.02, 0.1, s)),
    under=lambda s, c: mix((132, 138, 146), (62, 66, 74), step(0.6, 0.72, s) + step(0.55, 0.65, c) * 0.85),
    fan=plain((104, 114, 126)),
    legs=(96, 88, 66),
    trail=0.32,
    eye=(214, 186, 60),
    stand=0.44,
    rest=metres({0: (-338, 1040, 1, 2, 2), 1: (-288, 1044, 6, 7, 7), 2: (-243, 1047, 9, 10, 10), 3: (-198, 1050, 12, 13, 14), 4: (-193, 1052, 14, 15, 15), 5: (-158, 1056, 22, 22, 22), 6: (-128, 1040, 21, 20, 23), 7: (-122, 985, 19, 18, 21), 8: (-150, 890, 19, 18, 21), 9: (-128, 780, 21, 20, 23), 10: (-112, 690, 34, 31, 38), 11: (-88, 632, 58, 54, 56), 13: (0, 540, 72, 64, 64), 15: (100, 470, 55, 48, 46), 17: (172, 426, 30, 24, 24), 18: (196, 410, 21, 14, 15)}),
    fold=dict(front=10.5, rear=16.4, tip=0.12),
))

# Great egret: 100 cm, 140 cm. The same build, white and slimmer, yellow bill, black legs.
slim = {k: tuple(np.array(v, float) * [0.86, 0.86, 0.72, 0.72, 0.72]) for k, v in neck.items()}
add(Kind(
    "egret",
    span=1.42,
    body=metres(slim | {11: (-92, -12, 46, 40, 46), 13: (22, -8, 53, 43, 52), 15: (138, -2, 40, 33, 38), 17: (214, 5, 22, 18, 20), 18: (238, 7, 16, 11, 12)}),
    wing=dict(at=0.04, wrist=0.45, hand=0.7, chord=(0.25, 0.24, 0.19), forward=0.04, back=0.11, tips=ROUNDED, slots=0.2, camber=0.14),
    tail=dict(length=0.12, wide=0.06, shape=0.1, spread=12),
    skin=lambda k, v: np.where((k < 3.5)[..., None], np.asarray((226, 178, 56), float), np.asarray(SNOW, float)),
    over=plain(SNOW),
    under=plain((230, 230, 226)),
    fan=plain(SNOW),
    legs=(24, 24, 24),
    trail=0.27,
    eye=(214, 190, 70),
    stand=0.4,
    rest=metres({0: (-272, 916, 1, 2, 2), 1: (-234, 919, 4, 5, 5), 2: (-200, 921, 7, 7, 7), 3: (-166, 923, 9, 9, 10), 4: (-162, 925, 11, 11, 11), 5: (-136, 928, 16, 16, 16), 6: (-112, 914, 15, 14, 16), 7: (-104, 862, 13, 12, 14), 8: (-128, 780, 13, 12, 14), 9: (-114, 680, 15, 14, 16), 10: (-96, 600, 24, 22, 27), 11: (-76, 550, 43, 40, 42), 13: (0, 476, 53, 47, 47), 15: (84, 418, 41, 36, 34), 17: (144, 382, 22, 18, 18), 18: (164, 368, 16, 11, 12)}),
    fold=dict(front=10.5, rear=16.4, tip=0.1),
))

# Bald eagle: 85 cm, 205 cm. White head and tail, dark brown wings like planks with open fingers.
add(Kind(
    "eagle",
    span=2.05,
    body=metres({0: (-330, -16, 3, 4, 4), 1: (-324, 0, 8, 10, 12), 2: (-302, 8, 12, 15, 17), 3: (-282, 10, 16, 18, 20), 4: (-277, 10, 24, 25, 25), 5: (-240, 14, 42, 38, 40), 6: (-200, 10, 50, 42, 48), 8: (-155, 2, 62, 50, 62), 11: (-90, -6, 84, 62, 80), 13: (40, -10, 90, 64, 80), 15: (170, 0, 64, 48, 56), 17: (260, 8, 40, 28, 32), 18: (290, 10, 32, 18, 20)}),
    wing=dict(at=0.07, wrist=0.44, hand=0.7, chord=(0.37, 0.37, 0.32), forward=0.06, back=0.11, tips=ROUNDED, slots=1.0),
    tail=dict(length=0.26, wide=0.16, shape=0.12, spread=16),
    skin=lambda k, v: np.where((k < 3.5)[..., None], np.asarray((222, 178, 60), float), np.where((k < 9.2)[..., None], np.asarray(WHITE, float), np.where((k > 16.6)[..., None], np.asarray(WHITE, float), np.asarray((62, 48, 38), float)))),
    over=lambda s, c: mix((78, 61, 48), (38, 31, 27), step(0.45, 0.6, c) + step(0.62, 0.72, s)),
    under=lambda s, c: mix((54, 43, 35), (74, 66, 58), step(0.45, 0.6, c) + step(0.62, 0.74, s)),
    fan=plain(WHITE),
    legs=(214, 170, 60),
    eye=(230, 200, 90),
))

# Turkey vulture: 70 cm, 175 cm. Blackish, silver flight feathers from below, small red head.
add(Kind(
    "vulture",
    span=1.75,
    body=metres({0: (-232, -14, 3, 3, 3), 1: (-227, -4, 7, 8, 9), 2: (-210, 2, 10, 12, 13), 3: (-195, 3, 13, 14, 16), 4: (-190, 3, 16, 17, 18), 5: (-168, 4, 24, 22, 24), 6: (-142, 2, 28, 24, 28), 8: (-112, -2, 46, 38, 48), 11: (-60, -6, 68, 50, 66), 13: (50, -8, 72, 52, 66), 15: (160, 0, 50, 38, 44), 17: (240, 6, 34, 23, 27), 18: (268, 8, 27, 15, 17)}),
    wing=dict(at=0.056, wrist=0.43, hand=0.69, chord=(0.33, 0.33, 0.28), forward=0.07, back=0.12, tips=ROUNDED, slots=0.95),
    tail=dict(length=0.27, wide=0.12, shape=0.14, spread=9),
    skin=lambda k, v: np.where((k < 1.8)[..., None], np.asarray((216, 200, 170), float), np.where((k < 6.5)[..., None], np.asarray((150, 62, 52), float), np.asarray((40, 33, 29), float))),
    over=lambda s, c: mix((56, 45, 37), (38, 33, 30), step(0.5, 0.6, c)),
    under=lambda s, c: mix((36, 31, 28), (136, 132, 128), step(0.44, 0.5, c) + step(0.6, 0.72, s)),
    fan=plain((84, 78, 74)),
    legs=(190, 160, 150),
    eye=(20, 20, 20),
))

# Mississippi kite: 36 cm, 91 cm. Grey, black tail, long pointed wings.
add(Kind(
    "kite",
    span=0.91,
    body=metres({0: (-134, -6, 1, 1, 2), 1: (-131, -1, 3, 4, 5), 2: (-124, 3, 5, 6, 7), 3: (-117, 4, 8, 8, 9), 4: (-115, 4, 12, 12, 12), 5: (-98, 6, 20, 19, 19), 6: (-80, 4, 22, 19, 22), 8: (-58, 0, 27, 22, 27), 11: (-30, -2, 34, 26, 33), 13: (24, -3, 35, 26, 32), 15: (82, 1, 24, 19, 22), 17: (120, 4, 15, 11, 12), 18: (134, 5, 12, 7, 8)}),
    wing=dict(at=0.027, wrist=0.38, hand=0.62, chord=(0.13, 0.125, 0.095), forward=0.055, back=0.13, tips=POINTED, slots=0.1),
    tail=dict(length=0.16, wide=0.05, shape=-0.06, spread=9),
    skin=split((104, 108, 114), (150, 153, 157), head=(188, 190, 192), bill=(28, 28, 30)),
    over=lambda s, c: mix((92, 96, 102), (44, 44, 48), step(0.6, 0.76, s) - step(0.72, 0.8, c) * step(0.6, 0.4, s) * 0.9),
    under=lambda s, c: mix((142, 145, 149), (62, 62, 66), step(0.6, 0.76, s)),
    fan=plain((22, 22, 24)),
    legs=(200, 150, 60),
    eye=(150, 30, 24),
))

# Peregrine falcon: 43 cm, 102 cm. Slate above, barred below, dark hood, wings like a bent bow.
add(Kind(
    "peregrine",
    span=1.02,
    body=metres({0: (-172, -8, 2, 2, 3), 1: (-168, -1, 5, 6, 7), 2: (-158, 4, 7, 9, 10), 3: (-149, 5, 11, 12, 12), 4: (-146, 5, 17, 17, 17), 5: (-124, 7, 27, 25, 26), 6: (-100, 4, 32, 27, 32), 8: (-74, 0, 40, 32, 41), 11: (-38, -3, 50, 37, 50), 13: (32, -4, 50, 36, 46), 15: (102, 1, 33, 25, 30), 17: (150, 5, 20, 14, 16), 18: (166, 6, 16, 9, 10)}),
    wing=dict(at=0.037, wrist=0.38, hand=0.6, chord=(0.17, 0.16, 0.115), forward=0.07, back=0.17, tips=POINTED),
    tail=dict(length=0.16, wide=0.05, shape=0.05, spread=8),
    skin=lambda k, v: np.where((k < 3.5)[..., None], mix((70, 76, 86), (214, 178, 70), k > 2.5), np.where((k < 6.8)[..., None], mix((34, 36, 42), WHITE, step(0.62, 0.72, v)), mix((84, 92, 104), (206, 200, 190), step(0.4, 0.56, v)))),
    over=lambda s, c: mix((88, 96, 108), (48, 52, 60), step(0.55, 0.8, s) + step(0.6, 0.9, c) * 0.5),
    under=lambda s, c: mix((176, 172, 166), (122, 120, 118), step(0.4, 0.9, s)),
    fan=lambda t, r: mix((96, 104, 114), (52, 56, 62), t),
    legs=(214, 178, 70),
    eye=(20, 16, 14),
))

# Least tern: 22 cm, 50 cm. White and pale grey, black cap, yellow bill, forked tail.
add(Kind(
    "tern",
    span=0.51,
    body=metres({0: (-104, 1, 0.5, 0.6, 0.6), 1: (-94, 2, 1.8, 2.2, 2.4), 2: (-84, 3, 2.6, 3, 3.2), 3: (-76, 3, 3.6, 4, 4), 4: (-74, 3, 6, 6, 6), 5: (-63, 4, 10, 10, 9), 6: (-51, 3, 11, 10, 11), 8: (-38, 1, 13, 11, 13), 11: (-18, -1, 17, 14, 17), 13: (12, -2, 18, 14, 17), 15: (44, 0, 12, 10, 12), 17: (66, 2, 7, 6, 6), 18: (74, 3, 5, 3, 4)}),
    wing=dict(at=0.014, wrist=0.38, hand=0.6, chord=(0.062, 0.058, 0.041), forward=0.03, back=0.085, tips=POINTED),
    tail=dict(length=0.05, wide=0.016, shape=-0.7, spread=15),
    skin=lambda k, v: np.where((k < 3.5)[..., None], np.asarray((236, 190, 50), float), np.where(((k < 7) & (v < 0.4) & (k > 4.2))[..., None], np.asarray(BLACK, float), mix((186, 192, 198), SNOW, step(0.25, 0.4, v)))),
    over=lambda s, c: mix((184, 190, 196), (52, 54, 58), step(0.88, 0.94, s) * (1 - c * 0.3)),
    under=plain(SNOW),
    fan=plain(SNOW),
    legs=(230, 180, 60),
    eye=(16, 16, 16),
))

# Chimney swift: 13.5 cm, 30 cm. A cigar with sickles.
add(Kind(
    "swift",
    span=0.31,
    body=metres({0: (-58, 0, 0.6, 0.6, 0.6), 1: (-56, 0, 2, 2, 2), 2: (-54, 0.5, 3, 3, 3), 3: (-52, 1, 5, 5, 5), 4: (-50, 1, 7, 7, 7), 5: (-42, 1.5, 10.5, 10, 10), 6: (-34, 1, 11.5, 10.5, 11.5), 8: (-24, 0, 12.5, 11, 12.5), 11: (-10, 0, 13.5, 11.5, 13.5), 13: (14, 0, 13, 11, 12.5), 15: (38, 1, 9, 8, 8.5), 17: (54, 2, 5.5, 5, 5), 18: (60, 2, 4.5, 3, 3.5)}),
    wing=dict(at=0.009, wrist=0.24, hand=0.48, chord=(0.036, 0.036, 0.03), forward=0.014, back=0.062, tips=POINTED, bend=1.35),
    tail=dict(length=0.03, wide=0.013, shape=0.02, spread=9),
    skin=lambda k, v: mix((62, 56, 52), (96, 88, 80), step(12, 5, k) * step(0.5, 0.8, v)),
    over=lambda s, c: mix((54, 49, 46), (36, 33, 32), s),
    under=plain((60, 54, 50)),
    fan=plain((50, 46, 43)),
    legs=(40, 36, 34),
    eye=(12, 12, 12),
))

# Purple martin: 20 cm, 40 cm. Glossy blue black, broad triangular wings, notched tail.
add(Kind(
    "martin",
    span=0.4,
    body=metres({0: (-82, 0, 0.8, 0.8, 0.8), 1: (-79, 0, 3, 3, 3), 2: (-75, 1, 5, 4.5, 4.5), 3: (-71, 1, 7, 6, 6), 4: (-69, 1, 9, 9, 9), 5: (-58, 2, 14, 13, 13), 6: (-46, 1, 16, 14, 16), 8: (-33, 0, 18, 15, 18), 11: (-15, -1, 21, 16, 21), 13: (16, -1, 20, 15, 19), 15: (48, 1, 13, 11, 12), 17: (70, 2, 8, 6, 7), 18: (78, 3, 6, 4, 4)}),
    wing=dict(at=0.014, wrist=0.32, hand=0.55, chord=(0.066, 0.06, 0.043), forward=0.02, back=0.07, tips=POINTED),
    tail=dict(length=0.055, wide=0.022, shape=-0.32, spread=11),
    skin=plain((36, 38, 62)),
    over=lambda s, c: mix((34, 36, 58), (30, 29, 33), step(0.3, 0.5, c) + step(0.4, 0.6, s)),
    under=plain((40, 38, 42)),
    fan=plain((30, 30, 36)),
    legs=(30, 28, 28),
    eye=(10, 10, 10),
))

# Common nighthawk: 23 cm, 55 cm. Mottled, long bent wings with a white bar across the hand.
bar = lambda s: step(0.68, 0.7, s) * (1 - step(0.76, 0.78, s))
add(Kind(
    "nighthawk",
    span=0.56,
    body=metres({0: (-93, 0, 1, 1, 1), 1: (-91, 0, 4, 3, 3), 2: (-87, 1, 7, 6, 6), 3: (-83, 1, 10, 8, 8), 4: (-81, 2, 13, 11, 10), 5: (-67, 3, 17, 15, 14), 6: (-52, 2, 18, 15, 16), 8: (-36, 0, 20, 16, 18), 11: (-15, -1, 22, 17, 20), 13: (22, -1, 21, 16, 19), 15: (60, 1, 14, 11, 12), 17: (86, 3, 9, 7, 7), 18: (94, 3, 7, 4, 5)}),
    wing=dict(at=0.017, wrist=0.36, hand=0.58, chord=(0.074, 0.068, 0.05), forward=0.045, back=0.11, tips=POINTED),
    tail=dict(length=0.1, wide=0.03, shape=-0.12, spread=8),
    skin=lambda k, v: mix(mix((86, 78, 70), (120, 110, 98), step(0.4, 0.7, v)), WHITE, ((k > 5.4) & (k < 7.6) & (v > 0.75)) * 0.9),
    over=lambda s, c: mix(mix((92, 84, 74), (48, 44, 42), step(0.42, 0.62, s)), WHITE, bar(s) * 0.95),
    under=lambda s, c: mix(mix((112, 104, 94), (54, 50, 48), step(0.45, 0.62, s)), WHITE, bar(s)),
    fan=lambda t, r: mix((92, 84, 76), WHITE, step(0.7, 0.75, t) * (1 - step(0.84, 0.9, t)) * 0.8),
    legs=(70, 62, 56),
    eye=(16, 14, 12),
))

# Rock pigeon: 33 cm, 66 cm. Blue grey, two black bars, green neck, white rump.
def pigeon(k, v):
    c = mix((108, 115, 125), (122, 128, 137), v)
    c = np.where(((k > 14.6) & (k < 17.2) & (v < 0.42))[..., None], np.asarray((206, 207, 207), float), c)
    c = np.where((k < 11.2)[..., None], mix((62, 84, 80), (88, 78, 94), step(0.3, 0.8, v)), c)
    c = np.where((k < 7.5)[..., None], np.asarray((78, 86, 98), float), c)
    return np.where((k < 3.5)[..., None], mix((40, 40, 42), (206, 204, 200), step(2.4, 2.9, k)), c)


add(Kind(
    "pigeon",
    span=0.67,
    body=metres({0: (-148, 2, 1, 1, 1), 1: (-142, 4, 2.5, 3, 3), 2: (-135, 5, 3.5, 4, 4), 3: (-128, 7, 5, 6, 5), 4: (-126, 8, 10, 10, 9), 5: (-111, 10, 16, 15, 14), 6: (-95, 7, 18, 16, 18), 8: (-76, 1, 26, 21, 28), 11: (-40, -4, 44, 32, 46), 13: (20, -4, 45, 32, 42), 15: (76, 1, 31, 23, 27), 17: (118, 4, 20, 13, 15), 18: (132, 5, 16, 8, 9)}),
    wing=dict(at=0.032, wrist=0.38, hand=0.62, chord=(0.13, 0.125, 0.095), forward=0.045, back=0.1, tips=HALFWAY, slots=0.12),
    tail=dict(length=0.12, wide=0.05, shape=0.12, spread=15),
    skin=pigeon,
    over=lambda s, c: mix(mix((141, 147, 155), (84, 90, 99), step(0.6, 0.85, s)), (40, 42, 48), np.maximum((np.abs(c - 0.66) < 0.07), (np.abs(c - 0.93) < 0.09)) * step(0.5, 0.36, s)),
    under=lambda s, c: mix((212, 214, 216), (146, 150, 156), step(0.7, 0.95, s)),
    fan=lambda t, r: mix((116, 123, 133), (48, 50, 56), step(0.74, 0.8, t)),
    legs=(146, 70, 66),
    eye=(196, 92, 44),
    stand=0.062,
    rest=metres({0: (-118, 268, 1, 1, 1), 1: (-112, 270, 2.5, 3, 3), 2: (-105, 271, 3.5, 4, 4), 3: (-98, 273, 5, 6, 5), 4: (-96, 274, 10, 10, 9), 5: (-81, 276, 16, 15, 14), 6: (-66, 264, 17, 15, 18), 8: (-62, 226, 25, 22, 28), 10: (-58, 180, 42, 36, 42), 11: (-46, 156, 47, 40, 44), 13: (14, 120, 48, 40, 38), 15: (76, 100, 32, 26, 25), 17: (122, 88, 20, 13, 14), 18: (138, 84, 16, 8, 9)}),
    fold=dict(front=9.9, rear=16.4, tip=0.09),
))

# American crow: 47 cm, 93 cm. Black, broad fingered wings, fan tail.
add(Kind(
    "crow",
    span=0.94,
    body=metres({0: (-206, -2, 1, 2, 2), 1: (-190, 2, 5, 7, 7), 2: (-172, 4, 8, 10, 10), 3: (-156, 5, 11, 12, 13), 4: (-153, 5, 15, 15, 15), 5: (-130, 8, 25, 23, 22), 6: (-104, 5, 28, 24, 28), 8: (-78, 0, 36, 29, 38), 11: (-38, -4, 49, 36, 50), 13: (30, -4, 50, 36, 46), 15: (98, 1, 34, 26, 30), 17: (146, 5, 22, 15, 17), 18: (162, 6, 18, 9, 11)}),
    wing=dict(at=0.037, wrist=0.4, hand=0.64, chord=(0.2, 0.2, 0.165), forward=0.05, back=0.105, tips=ROUNDED, slots=0.6),
    tail=dict(length=0.18, wide=0.07, shape=0.14, spread=16),
    skin=plain((27, 27, 32)),
    over=lambda s, c: mix((30, 30, 37), (24, 24, 28), s),
    under=lambda s, c: mix((28, 28, 32), (44, 43, 46), step(0.4, 0.7, c)),
    fan=plain((25, 25, 30)),
    legs=(20, 20, 22),
    eye=(12, 10, 10),
))

# European starling: 21.5 cm, 37 cm. Triangles for wings and a short tail.
add(Kind(
    "starling",
    span=0.375,
    body=metres({0: (-98, 0, 0.6, 0.6, 0.6), 1: (-90, 1, 2, 2, 2), 2: (-81, 2, 3, 3.5, 3.5), 3: (-73, 2, 4.5, 5, 5), 4: (-71, 2, 7, 7, 7), 5: (-60, 4, 12, 12, 11), 6: (-48, 2, 14, 13, 15), 8: (-34, 0, 19, 16, 20), 11: (-14, -2, 25, 19, 26), 13: (18, -2, 25, 18, 24), 15: (48, 1, 17, 13, 15), 17: (68, 3, 11, 8, 9), 18: (76, 3, 9, 5, 6)}),
    wing=dict(at=0.018, wrist=0.34, hand=0.6, chord=(0.078, 0.07, 0.05), forward=0.02, back=0.058, tips=POINTED, slots=0.05),
    tail=dict(length=0.062, wide=0.028, shape=0.02, spread=10),
    skin=lambda k, v: np.where((k < 3.5)[..., None], np.asarray((52, 46, 40), float), mix((46, 44, 46), (62, 58, 56), v)),
    over=lambda s, c: mix((56, 48, 42), (44, 40, 38), s),
    under=plain((74, 68, 62)),
    fan=plain((50, 45, 42)),
    legs=(150, 80, 60),
    eye=(10, 10, 10),
))

# A bat the size of the evening bat: 10 cm, 28 cm. Skin between fingers instead of feathers.
add(Kind(
    "bat",
    span=0.28,
    body=metres({0: (-42, 0, 1, 1, 1), 1: (-41, 0.5, 3, 3, 3), 2: (-39, 1, 5, 4, 4), 3: (-37, 1, 6, 5, 5), 4: (-35, 2, 7, 8, 6), 5: (-29, 2, 8.5, 9, 8), 6: (-22, 1, 8, 7.5, 8), 8: (-15, 0, 10, 9, 10), 11: (-4, 0, 12.5, 10, 12), 13: (12, 0, 11.5, 9, 11), 15: (28, 1, 8, 6, 7), 17: (38, 1, 4, 3, 4), 18: (42, 1, 3, 2, 2)}),
    wing=dict(at=0.009, wrist=0.4, hand=0.62, chord=(0.062, 0.058, 0.05), forward=0.02, back=0.03, tips=([0.2, 0.42, 0.6, 0.74, 0.86, 0.95, 1.0], [1.0, 0.72, 0.9, 0.55, 0.7, 0.35, 0.0]), camber=0.16, thick=0.04),
    tail=dict(length=0.036, wide=0.02, shape=0.5, spread=26),
    skin=plain((84, 62, 46)),
    over=plain((44, 37, 34)),
    under=plain((56, 46, 41)),
    fan=plain((44, 37, 34)),
    legs=(40, 34, 32),
    eye=(8, 8, 8),
))

# Silver carp: 70 cm. The fins take the place of the wings.
add(Kind(
    "carp",
    span=0.3,
    body=metres({0: (-330, -6, 4, 4, 6), 1: (-318, -3, 16, 14, 18), 2: (-296, 0, 26, 24, 30), 3: (-270, 2, 33, 34, 40), 4: (-240, 3, 38, 44, 52), 6: (-180, 4, 44, 60, 72), 8: (-110, 4, 46, 72, 86), 11: (0, 4, 45, 76, 88), 13: (90, 4, 37, 64, 70), 15: (190, 4, 23, 42, 44), 17: (270, 4, 11, 25, 26), 18: (300, 4, 6, 24, 25)}),
    wing=dict(at=0.034, wrist=0.4, hand=0.65, chord=(0.055, 0.06, 0.05), forward=0.0, back=0.09, tips=ROUNDED, camber=0.0, thick=0.05),
    tail=None,
    skin=lambda k, v: mix((78, 86, 88), (206, 210, 208), step(0.16, 0.42, v)),
    over=plain((110, 114, 112)),
    under=plain((150, 152, 148)),
    fan=plain((84, 88, 88)),
    legs=(150, 152, 148),
    eye=(20, 20, 18),
))


def wing_plan(kind):
    w = dict(kind.wing)
    return Plan(half=kind.span / 2 - w["at"], **w)
