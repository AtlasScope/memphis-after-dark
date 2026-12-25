"""Beale Street Landing in numbers: roof, terrace, planted islands and long steps, for the ground and for the models.

Measured in the half-metre relief of 2017. The lawn roof is an even arch along the axis u (32.5 degrees east of north, from
the lift tower at u = v = 0); v runs across it to the street. Heights are NAVD88 metres.
"""
import numpy as np

ORIGIN = np.array([46.0, -524.0])
U = np.array([0.538, 0.843])
V = np.array([0.843, -0.538])
FLOOR = 71.85

# u, edge towards the river, edge towards the street, height of the lawn
ROOF = [(-78, -28.6, 9.9, 72.48), (-66, -28.3, 7.9, 73.9), (-54, -27.3, 7.05, 75.27), (-45, -26.0, 6.6, 76.28), (-36, -24.1, 6.2, 77.32), (-27, -22.0, 6.0, 78.38), (-21, -20.6, 5.85, 78.95), (-15, -19.5, 5.8, 79.38), (-9, -18.3, 5.85, 79.56),
        (-3, -16.9, 6.0, 79.6), (3, -15.9, 6.15, 79.4), (9, -14.8, 6.35, 78.86), (15, -13.45, 6.7, 78.24), (21, -12.25, 7.2, 77.47), (27, -10.9, 7.75, 76.7), (36, -8.9, 8.5, 75.63), (45, -6.7, 9.45, 74.5), (54, -4.1, 10.2, 73.35), (63, -1.0, 10.8, 72.2)]
# The open hall under the northern part of the roof, and how far the recesses run on both long sides
HALL = (3.6, 35.5)
STREET_SIDE = (-26.0, 7.5)
RIVER_SIDE = (-38.0, 7.5)
DEEP = 4.6

# Foot of the terrace wall over the bank, from the bridge southwards, and the bank below it
WALL = [(21.9, -500.4), (20.6, -505.0), (18.1, -508.6), (15.3, -512.2), (12.6, -516.8), (10.3, -520.6), (8.2, -524.6), (5.9, -528.6), (3.4, -532.8), (0.9, -536.4), (-1.4, -540.4), (-3.9, -544.6), (-6.4, -548.8), (-9.4, -552.8), (-12.6, -556.6), (-16.0, -560.4)]
BANK = [66.4, 66.9, 67.1, 67.6, 68.0, 68.4, 68.8, 69.0, 69.1, 69.1, 69.2, 69.4, 69.3, 69.5, 69.8, 70.0]
# North side of the terrace, over the lower promenade
CORNER = [(41.4, -497.3), (36.0, -495.6), (31.0, -494.2), (26.4, -493.5), (24.9, -494.6), (24.4, -500.0)]

# Outer edges of the two raised islands of 2014, and the level people walk on
SOUTH_ISLAND = [(88.8, -438.3), (88.3, -430), (89.2, -420.8), (92.5, -415), (98.3, -411.7), (105, -410.4), (113.3, -411.7), (120.4, -414.2), (122.1, -416.7), (121.3, -420), (113.3, -426.3), (102.9, -435), (95, -441.3), (92.5, -442.5), (89.6, -440.8)]
NORTH_ISLAND = [(140, -406.7), (138.8, -400), (139.2, -391.7), (141.3, -381.7), (145, -375), (150.8, -371.3), (160, -370.8), (170, -372.5), (178.3, -375.8), (180.8, -379.2), (180, -383.3), (171.7, -390), (162.5, -397.5), (151.7, -405.4), (145.8, -409.2), (142.1, -409.6)]
SOUTH_LEVEL, NORTH_LEVEL = 69.12, 70.4

# Bottom edge of the long steps between the two promenades, six rows of 0.31 by 0.62 m
STEPS = [(48.6, -485.0), (56.9, -479.0), (63.2, -473.6), (70.8, -467.2), (78.4, -460.7), (86.0, -454.3), (94.1, -448.4), (102.3, -442.4), (110.6, -436.8), (119.0, -431.2), (127.5, -425.8), (136.1, -420.4), (143.0, -416.0)]
STEP_ROWS, RISE, RUN = 6, 0.31, 0.62


def at(u, v):
    """Metres east and north of a place in the axes of the roof."""
    p = ORIGIN + np.multiply.outer(np.asarray(u, float), U) + np.multiply.outer(np.asarray(v, float), V)
    return p


def edges(u):
    """Edge towards the river, edge towards the street and height of the lawn at u."""
    t = np.array(ROOF)
    return tuple(np.interp(u, t[:, 0], t[:, k]) for k in (1, 2, 3))


def beside(side, u):
    """Level of the paving along the roof. side: 0 river, 1 street."""
    return float(np.interp(u, [-78, -60, -50, 6, 21, 36, 60], [72.1, 72.1, 72.0, 71.85, 71.75, 71.6, 71.4] if side else [71.0, 71.55, 71.85, 71.85, 71.7, 71.5, 71.2]))


def rim(side):
    """Edge of the roof on one side as points (u, east, north) where it stands clear of the paving."""
    u = np.linspace(-72, 60, 67)
    return np.array([(x, *at(x, edges(x)[side])) for x in u])


def smoothed(ring, rounds=2):
    """A closed outline with its corners rounded."""
    p = np.asarray(ring, float)
    for _ in range(rounds):
        q = np.roll(p, -1, 0)
        p = np.stack([p * 0.75 + q * 0.25, p * 0.25 + q * 0.75], 1).reshape(-1, 2)
    return p


def _strip(u0, u1, inner, outer):
    u = np.linspace(u0, u1, 24)
    return np.concatenate([[at(x, inner(x)) for x in u], [at(x, outer(x)) for x in u[::-1]]])


def cuts():
    """Plans of what is hollow under the roof: the open hall and the recess along either side."""
    r, s = lambda x: edges(x)[0], lambda x: edges(x)[1]
    return [_strip(*HALL, lambda x: r(x) - 1.6, lambda x: s(x) + 1.6), _strip(*STREET_SIDE, lambda x: s(x) - DEEP, lambda x: s(x) + 1.6), _strip(*RIVER_SIDE, lambda x: r(x) - 1.6, lambda x: r(x) + DEEP)]


def terrace():
    """The terrace between the river side of the hall and the wall over the bank."""
    side = [at(x, edges(x)[0] - 0.4) for x in np.linspace(-62, 24, 20)]
    return np.concatenate([np.array(WALL)[::-1], np.array(CORNER)[::-1], np.array(side)[::-1]])
