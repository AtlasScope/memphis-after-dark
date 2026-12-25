"""Goods packed in the contractor yard of Colossus 1: rows of wrapped boxes, timber crates and tarpaulins.

Laid out from the company's photograph of mid-September 2026: the foot of every row was projected to the ground through
the camera found for that picture, good to about two metres. What is inside the boxes is not known.
"""
import numpy as np

from . import plan
from .halls import shade
from .heights import ground_at
from .kit import BOARDS, WRAPPED, container
from arch import up
from mesh_format import MATTE, PAINT

TURN = np.radians(5.7)
WEST, NORTH = np.array([-np.cos(TURN), np.sin(TURN)]), np.array([np.sin(TURN), np.cos(TURN)])

WRAP, GREY, CREAM, TIMBER, TIMBER_TOP, BLUE, TARP, GREEN = (220, 225, 228), (170, 174, 173), (212, 203, 172), (146, 102, 72), (104, 108, 118), (40, 66, 134), (44, 86, 160), (60, 66, 54)
PLANKS = [(154, 128, 98), (122, 96, 72), (186, 170, 138), (94, 78, 64)]
WOODEN = [TIMBER, GREEN, *PLANKS]


def level(p):
    return plan.y(float(ground_at(p[0], p[1])))


def row(m, foot, count, size, h, side, lid=None, gap=0.08, seed=1, miss=0.0, wander=0.05, vary=0.03):
    """Boxes one behind the other, going west from the foot of the row; size: (along the row, across). side: one colour or several."""
    rng = np.random.default_rng(seed + int(abs(foot[0]) * 13 + abs(foot[1]) * 7))
    side = side if isinstance(side, list) else [side]
    foot = np.asarray(foot, float)
    y = level(foot)
    for k in range(count):
        gone, hh, dn, tone, which = rng.random(), h * (1 + vary * rng.normal()), rng.normal(0, wander), rng.uniform(0.93, 1.05), int(rng.integers(len(side)))
        if gone < miss:
            continue
        p = foot + WEST * (k + 0.5) * (size[0] + gap) + NORTH * dn
        yaw = float(TURN + rng.normal(0, 0.008))
        shut = lambda q: np.clip(0.5 + 0.5 * (q[:, 1] - y) / 1.5, 0, 1)
        m.box(up(p, y + hh / 2), (size[0], hh, size[1]), yaw=yaw, color=shade(side[which], tone), mat=BOARDS if side[which] in WOODEN else WRAPPED, skip=("-y", "+y") if lid else ("-y",), ao=shut)
        if lid:
            m.box(up(p, y + hh + 0.02), (size[0] * 1.01, 0.06, size[1] * 1.01), yaw=yaw, color=shade(lid, tone), mat=MATTE, skip=("-y", "-x", "+x", "-z", "+z"))


def laydown(m):
    # South of the visitors' lot: flat timber packs, six files of boxes, one large block under film
    for i, n in enumerate((-9478.4, -9475.2, -9472.0)):
        row(m, (-8553.0 + i * 0.3, n), 21, (3.2, 2.7), 1.5, PLANKS, miss=0.12, vary=0.28, wander=0.15, seed=3)
    for k, n in enumerate((-9466.4, -9462.9, -9459.3, -9456.2, -9452.8, -9449.7)):
        front = 24 if k > 1 else 4
        if k < 2:
            row(m, (-8546.4, n), 3, (1.72, 2.35), 2.2, GREEN, lid=CREAM, seed=5)
        at = np.array([-8546.3 + 0.32 * k, n]) + WEST * (0 if k > 1 else 5.4)
        row(m, at, front, (1.72, 2.35), 2.35, WRAP, seed=6)
        row(m, at + WEST * front * 1.8, (33 if k < 2 else 13), (1.72, 2.35), 2.2, [CREAM, (184, 168, 136), (150, 132, 104)], seed=7, miss=0.05, vary=0.06)
    for k in range(4):
        row(m, (-8543.9 + 0.23 * k, -9446.5 + 2.32 * k), 17, (1.76, 2.3), 2.4, WRAP, gap=0.0, wander=0.0, vary=0.0, seed=8)
    for k, n in enumerate((-9441.8, -9437.9, -9434.4)):
        row(m, (-8577.0, n), 11, (1.75, 2.9), 2.0, WRAP, miss=0.25, vary=0.1, wander=0.2, seed=9)
    for n in (-9435.2, -9432.6):
        row(m, (-8543.4, n), 4, (3.5, 2.5), 2.45, TIMBER, lid=(172, 142, 108), seed=10)
    for n, e, c in ((-9430.0, -8542.8, 6), (-9427.6, -8543.0, 5), (-9425.0, -8548.0, 3)):
        row(m, (e, n), c, (1.7, 2.1), 1.9, WRAP, vary=0.08, seed=11)
    for k in range(6):
        row(m, (-8548.6 - 0.45 * k, -9418.0 + 1.9 * k), 2, (1.8, 1.8), 1.6, WRAP, vary=0.1, seed=12)
    # One long rank of cream lids behind the green strip
    for k in range(21):
        t = k / 20
        row(m, (-8526.0 + 6.0 * t, -9476.2 + 69.8 * t), 4, (2.6, 2.55), 2.05, GREEN if k in (7, 12) else GREY, lid=CREAM, gap=0.1, seed=13)
    # Tarpaulins lying low along the lane
    rng = np.random.default_rng(77)
    for k in range(46):
        p = np.array([rng.uniform(-8512.6, -8506.8), -9481 + 60.5 * (k + rng.uniform(0, 0.8)) / 46])
        h = rng.uniform(0.35, 0.95)
        m.box(up(p, level(p) + h / 2), (rng.uniform(1.8, 4.6), h, rng.uniform(1.1, 2.3)), yaw=float(TURN + rng.normal(0, 0.12)), color=shade(TARP if rng.random() < 0.78 else (166, 176, 182), rng.uniform(0.75, 1.05)), mat=WRAPPED, skip=("-y",))
    # Along the road fence: (north, front, rows deep, length, width, colour, lid)
    for n, e, count, L, w, col, lid in (
        (-9476.0, -8482.0, 1, 2.6, 3.8, (120, 128, 124), None), (-9472.9, -8480.0, 5, 2.6, 2.1, (200, 200, 190), CREAM), (-9468.5, -8479.6, 2, 3.2, 5.2, (66, 70, 132), None), (-9463.0, -8479.2, 7, 2.7, 3.8, WRAP, None),
        (-9458.3, -8478.6, 7, 2.7, 4.0, WRAP, None), (-9453.9, -8478.2, 7, 2.7, 3.7, WRAP, None), (-9449.5, -8477.8, 7, 2.7, 3.2, WRAP, None), (-9444.8, -8477.4, 2, 3.0, 5.2, (66, 70, 132), None),
        (-9438.9, -8476.9, 3, 3.1, 5.3, (56, 70, 134), None), (-9433.3, -8476.5, 9, 2.7, 3.7, WRAP, None), (-9428.4, -8476.0, 8, 2.1, 2.3, GREY, CREAM), (-9425.0, -8475.8, 5, 2.1, 2.2, GREY, CREAM),
        (-9421.6, -8475.4, 11, 2.2, 2.6, (94, 98, 84), CREAM), (-9417.9, -8475.0, 11, 2.2, 2.6, (150, 146, 134), CREAM), (-9414.4, -8474.7, 11, 2.2, 2.5, (150, 146, 134), CREAM), (-9411.2, -8474.4, 9, 2.2, 2.4, (150, 146, 134), CREAM)):
        row(m, (e, n), count, (L, w), 2.35, col, lid=lid, seed=14, vary=0.05)
    for e, n in ((-8489.7, -9396.9), (-8490.6, -9393.9)):
        y = level((e, n))
        on = lambda s, h=1.02: up(np.array([e, n]) + WEST * s, y + h)
        # Drums two metres across, their dark red heads towards the road
        m.tube([on(-1.05), on(-1.0), on(1.0), on(1.05)], [0.97, 1.02, 1.02, 0.97], sides=20, caps=False, color=(214, 186, 172), mat=PAINT)
        m.tube([on(-1.12), on(-1.05)], [0.72, 0.97], sides=20, color=(116, 32, 28), mat=PAINT)
        m.tube([on(1.05), on(1.1)], [0.97, 0.8], sides=20, color=(202, 176, 164), mat=PAINT)
        for s in (-0.45, 0.45):
            m.tube([on(s - 0.03), on(s + 0.03)], 1.035, sides=20, caps=False, color=(168, 142, 130), mat=PAINT)
        for s in (-0.7, 0.7):
            m.box(on(s, 0.1), (0.2, 0.2, 1.3), yaw=TURN, color=(96, 78, 60), mat=MATTE, skip=("-y",))
    # Beside the office lane: two tall shapes under white film, three green containers, a rank of white boxes
    for e, n in ((-8629.8, -9411.4), (-8628.9, -9406.9)):
        y = level((e, n))
        m.lathe([(2.1, 0), (1.9, 1.6), (1.35, 3.9), (1.2, 4.7), (0.02, 5.0)], center=up((e, n), y), sides=8, color=(226, 230, 234), mat=PAINT)
    for e, n in ((-8631.6, -9403.2), (-8631.2, -9399.5), (-8631.4, -9396.0)):
        container(m, (e, n), (6.06, 2.44, 2.6), TURN + np.pi / 2 + np.pi, level((e, n)), (54, 96, 72))
    for k in range(8):
        row(m, (-8621.6 - 0.2 * k, -9379.6 - 1.75 * k), 4 if k < 5 else 6, (2.1, 1.65), 1.9, WRAP if k < 5 else (196, 192, 176), seed=15, vary=0.06)
    m.box(up((-8539.4, -9390.0), level((-8539.4, -9390.0)) + 1.25), (2.4, 2.5, 2.3), yaw=TURN, color=(36, 40, 36), mat=PAINT, skip=("-y",))
    # North of the staff gate: timber crates with dark lids, blue containers, four white files, two dark ones
    for n, e, count, w in ((-9357.4, -8473.4, 3, 3.6), (-9351.2, -8478.2, 2, 3.0), (-9346.3, -8476.6, 5, 4.2), (-9340.9, -8476.4, 5, 3.7), (-9335.9, -8476.6, 5, 3.0), (-9331.6, -8476.2, 4, 2.8), (-9326.4, -8475.6, 5, 2.7)):
        row(m, (e, n), count, (3.3, w), 2.55, TIMBER, lid=TIMBER_TOP, seed=16, gap=0.15, vary=0.07)
    row(m, (-8473.8, -9361.6), 4, (3.2, 3.2), 2.3, (178, 160, 126), lid=TARP, seed=17)
    for n in (-9333.4, -9329.9, -9326.6):
        row(m, (-8501.6, n), 3, (3.0, 2.7), 2.65, BLUE, lid=(52, 80, 146), seed=18)
    for e, n, col in ((-8500.2, -9338.0, CREAM), (-8499.6, -9335.7, (200, 178, 128)), (-8508.4, -9345.7, TIMBER), (-8507.2, -9341.8, TIMBER), (-8532.8, -9325.4, TIMBER)):
        row(m, (e, n), 1, (2.6, 2.0 if col is not TIMBER else 3.0), 2.4, col, lid=TIMBER_TOP if col is TIMBER else None, seed=19)
    for k in range(4):
        row(m, (-8471.6 + 1.0 * k, -9308.0 + 2.75 * k), 21, (1.76, 2.5), 2.35, WRAP, gap=0.0, wander=0.02, vary=0.0, seed=20)
    for k, n in enumerate((-9295.6, -9292.6, -9289.4)):
        row(m, (-8469.2, n), 14, (2.6, 2.2), 2.1, GREEN, lid=CREAM, miss=0.14 + 0.1 * k, seed=21)

