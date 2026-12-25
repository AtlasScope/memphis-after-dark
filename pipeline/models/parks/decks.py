"""Floors of the parks that lie above the ground: the lawn roof, ramps, bridges, stairs, the dock. The terrain knows nothing of
them, so whoever walks asks Riverside.deckAt, which reads this table out of parks.moving.json.

A row is a way with a middle line [east, north, height] and half its width (one for all or one for every point), or a level
floor with its outline. Heights are those of the scene; where `rides` is set they count from the water.
"""
from . import cobbles, landing
from .kit import *
import flyway  # noqa: E402
import hall  # noqa: E402


def table():
    rows = []

    def way(points, half, **more):
        halves = [round(float(h), 1) for h in half] if np.ndim(half) else round(float(half), 2)
        rows.append({"line": [[round(float(v), k) for v, k in zip(p, (1, 1, 2))] for p in points], "half": halves} | more)

    def floor(ring, y):
        rows.append({"ring": [[round(float(e), 1), round(float(n), 1)] for e, n in ring], "y": round(float(y), 2)})

    # Beale Street Landing: the lawn where it is hollow below, terrace, islands, the trough and the ramp in the drum
    us = np.arange(-45, 46, 5)
    rim = [hall.edges(u) for u in us]
    way([(*hall.at(u, (r + v) / 2), h + 0.05 - NAVD) for u, (r, v, h) in zip(us, rim)], [(v - r) / 2 - 0.2 for r, v, _ in rim])
    floor(shapely.get_coordinates(shapely.Polygon(hall.terrace()).buffer(0).simplify(0.3))[:-1], hall.FLOOR - NAVD)
    for ring, level in ((hall.SOUTH_ISLAND, hall.SOUTH_LEVEL), (hall.NORTH_ISLAND, hall.NORTH_LEVEL)):
        floor(shapely.get_coordinates(shapely.Polygon(hall.smoothed(ring)).simplify(0.2))[:-1], level - NAVD)
    way([(e, n, y - NAVD) for e, n, y in landing.TROUGH], 1.7)
    e, n, r0, r1, turns, fall, start = landing.DRUM
    for turn in range(int(np.ceil(turns))):  # one way for each turn, because they lie on top of one another
        a = np.radians(np.arange(turn * 360, min(turn + 1, turns) * 360 + 1, 30))
        way([(e + (r0 + r1 - 0.1) / 2 * np.cos(t), n + (r0 + r1 - 0.1) / 2 * np.sin(t), start - fall * t / (2 * np.pi) - NAVD) for t in a], (r1 - r0 - 0.2) / 2)
    from .moving import DOCK

    t = np.radians(DOCK["heading"])
    ends = [np.array([DOCK["east"], DOCK["north"]]) + s * (DOCK["length"] - DOCK["width"]) / 2 * np.array([np.sin(t), np.cos(t)]) for s in (-1, 1)]
    way([(*p, DOCK["deck"]) for p in ends], DOCK["width"] / 2, rides=True)
    # Cobblestone Landing: the overlook and the stairs beside it
    (e0, n0), r = cobbles.RIM
    floor([(e0 + r * np.sin(np.radians(x)), n0 + r * np.cos(np.radians(x))) for x in range(240, 347, 12)] + [(338.2, -105.4), (331.8, -120.6)], cobbles.LEVEL - NAVD)
    for top, foot, y1 in cobbles.FLIGHTS:
        way([(*top, y1), (*foot, ground(foot))], 1.25)
    # Tom Lee Park and the bluff
    way([(-429.2, -1169.6, 73.32 - NAVD), (-411.4, -1164.5, 73.32 - NAVD)], 1.55)
    # Memphis Flyway: the walk, then the loop in two pieces, because a floor in this table has no holes
    left, right = np.array(flyway.LEFT[:-1:3]), np.array(flyway.RIGHT[:-1:3])
    k = left[:, 0] > -667
    street = [np.array([(e, -1474.2), (e, -1471.1)]) for e in (-619.6, -621.6)]
    middle = [(-619.6, -1472.65, ground((-619.6, -1472.65)) + 0.05), (-621.6, -1472.65, float(np.mean(flyway.approach_level(street[1], ground))))]
    way([*middle, *[(*p, flyway.level(p)[0] - NAVD) for p in (left[k] + right[k]) / 2]], [1.6, 1.6, *(np.linalg.norm(left[k] - right[k], axis=1) / 2 - flyway.LEAN)])
    loop = shapely.intersection(flyway.deck(), shapely.box(-720, -1500, -663.5, -1440))
    for part in (shapely.box(-720, -1500, -663, -1469), shapely.box(-720, -1469.2, -663, -1440)):
        for g in shapely.get_parts(shapely.intersection(loop, part)):
            floor(shapely.get_coordinates(g.simplify(0.15).exterior)[:-1], flyway.END - NAVD)
    a, c = np.array([-637.1, -1536.9]), np.array([-602.2, -1540.5])
    t = np.linspace(0, 1, 7)
    way([(-642.6, -1536.3, 85.3 - NAVD), *[(*(a + (c - a) * x), 85.85 - 0.2 * x + 0.85 * (1 - (2 * x - 1) ** 2) - NAVD) for x in t], (-598.8, -1540.9, 85.5 - NAVD)], 1.45)
    # River Garden: ramp, landing and the two low rooms
    y0, y1 = ground((443.6, 303.6)) + 0.04, ground((438.6, 308.2)) + 1.15
    way([(443.6, 303.6, y0), (439.1, 311.6, y1), (436.4, 312.0, y1)], 0.8)
    d = np.array([np.sin(np.radians(147.4)), np.cos(np.radians(147.4))]) * 1.8
    for m in (np.array([433.8, 310.4]), np.array([438.6, 308.2])):
        way([(*(m - d), ground(m) + 1.15), (*(m + d), ground(m) + 1.15)], 1.25)
    # Gazebo of the Metal Museum
    floor([(-1404.6 + 3.3 * np.cos(x), -2362.4 + 3.3 * np.sin(x)) for x in np.radians(np.arange(0, 360, 45))], ground((-1404.6, -2362.4)) + 0.45)
    return rows
