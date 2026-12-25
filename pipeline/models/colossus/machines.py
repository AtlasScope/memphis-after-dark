"""Where every repeated machine and vehicle stands: lists of (east, height, north, heading in degrees) by group.

A group is one kind of thing that arrives together. Its `phase` is the word src/city/colossus.ts gives dates for; the order
within a group is the order in which its members appear.
"""
import functools

import numpy as np

from . import first_year, lamps, plan, shift, yards
from .heights import ground_at
from .two import BAYS_E, BAYS_W
from .trucks import VESTS
from .vehicles import PAINTS

O = plan.objects()

# (site, phase, unit, objects). Where a unit is None the research file names it.
STANDING = [
    ("one", "c1_evap", None, ["c1_evap_north"]),
    ("one", "c1_towers", None, ["c1_towers_east"]),
    ("one", "c1_batt_south", None, ["c1_batt_south"]),
    ("one", "c1_batt_first", None, ["c1_batt_west_a", "c1_batt_west_b"]),
    ("one", "c1_batt_2025", None, ["c1_batt_north", "c1_batt_nw3", "c1_batt_west"]),
    ("one", "c1_domes", "radome", ["c1_starlink_gateway"]),
    ("one", "c1_sub2", "transformer_large", ["c1_sub_southeast"]),
    ("two", "c2_cool_mini_n", None, ["c2_fans_minihard_n"]),
    ("two", "c2_cool_mini_s", None, ["c2_fans_minihard_s"]),
    ("two", "c2_cool_small", None, ["c2_fans_macrohard_small"]),
    ("two", "c2_cool_large", None, ["c2_fans_macrohard_large"]),
    ("two", "c2_cool_ne", None, ["c2_fans_macroharder_ne"]),
    ("south", "spam_cooler", None, ["spam_fans_north"]),
    ("south", "spam_batt", None, ["spam_batt_w", "spam_batt_e"]),
    ("south", "spam_batt_far", None, ["spam_batt_far"]),
    ("south", "gr_cooler_s", None, ["gr_fans_s"]),
    ("south", "gr_batteries", None, ["gr_batt"]),
    ("south", "pp_turbines", None, ["pp_pe6000", "pp_pgm130_b", "pp_pgm130_a", "pp_titan350"]),
    ("south", "pp_turbines", None, ["pp_stepups"]),
    ("south", "pp_trailers", None, ["pp_tmp_smt_e", "pp_tmp_tm_e", "pp_tmp_mp_e", "pp_tmp_tall_e", "pp_tmp_tm_se", "pp_tmp_mp_se", "pp_tmp_tm_nw", "pp_tmp_mp_nw"]),
]

# Fan cells stand on steel whose feet were set out from one level; the cells of the southern coolers are lower than the rest
DECKS = {"c2_fans_minihard_n": 88.0, "c2_fans_minihard_s": 88.0, "c2_fans_macrohard_small": 91.5, "c2_fans_macroharder_ne": 91.9, "c2_fans_macrohard_large": 92.8, "gr_fans_s": 82.2 - 1.5, "spam_fans_north": 84.4 - 2.0}

# Cream, tan, brown, dark gray, gray green; blue ones stand only where the photograph and the satellite show them
CHILLER_PAINTS = [((0.47, 0.41, 0.30), 0.38), ((0.33, 0.275, 0.195), 0.20), ((0.15, 0.115, 0.082), 0.20), ((0.075, 0.08, 0.085), 0.14), ((0.20, 0.215, 0.205), 0.08), ((0.025, 0.065, 0.24), 0.0)]
BLUE = len(CHILLER_PAINTS) - 1


def blue(name, e, n):
    """Two at the north-western corner of Macroharder, a cluster at the eastern end of its south side, some east of Macrohard;
    at Colossus 1 those that are blue in the aerial photograph."""
    if name == "c1_chillers":
        return (round(e, 1), round(n, 1)) in first_year.BLUE_AT
    if name == "c2_chillers_macroharder":
        return (e < 2146 and -16764 < n < -16748) or (e > 2500 and int(e * 7.3 + n) % 3 == 0)
    return name == "c2_chillers_macrohard" and int(e * 3.1 + n * 1.7) % 17 == 0


def september_chillers():
    """Trailers in a row south of Macrohard, read off the photograph of September 2026; most had left by October 28."""
    row = [2179.7, 2187.2, 2194.7, 2203.3, 2210.6, 2217.0, 2223.1, 2229.0, 2234.6, 2240.0, 2246.0, 2252.4, 2258.9, 2266.0, 2272.8, 2278.6, 2285.0, 2291.8]
    p = np.array([(e, -16590.4, 180.0) for e in row] + [(2169.9, -16570.0, 176.0), (2179.8, -16577.4, 180.0), (2184.0, -16560.0, 184.0), (2196.1, -16558.5, 181.0)])
    return np.column_stack([p[:, 0], feet(p[:, 0], p[:, 1]), p[:, 1], p[:, 2]])


def feet(e, n):
    return plan.y(ground_at(np.asarray(e, float), np.asarray(n, float)))


def pick_paint(rng, table):
    share = np.cumsum([s for _, s in table])
    return int(np.searchsorted(share / share[-1], rng.random()))


def rows(name):
    o = O[name]
    p = np.array([[*q[:2], q[2] if len(q) > 2 else 0] for q in (o.get("instances") or o.get("transformers"))], float)
    y = np.full(len(p), plan.y(DECKS[name])) if name in DECKS else feet(p[:, 0], p[:, 1])
    return np.column_stack([p[:, 0], y, p[:, 1], p[:, 2]])


def placed(points, heading=None):
    """Instances from (east, north) with one heading, or from (east, north, heading)."""
    p = np.array(points, float)
    turn = np.full(len(p), heading) if heading is not None else p[:, 2]
    return np.column_stack([p[:, 0], feet(p[:, 0], p[:, 1]), p[:, 1], turn])


def battery_blocks():
    """The strip on Tulane Road was filled block by block: by satellite pictures two by 8 September 2025, three more by 13 January
    2026, the last after 6 April, from its southern end."""
    at = rows("c2_batt_strip")
    block = np.select([at[:, 2] > -16080, at[:, 2] > -16178, at[:, 2] > -16280, at[:, 2] > -16381, at[:, 2] > -16480], [0, 1, 2, 3, 4], 5)
    pick = lambda *which: np.concatenate([at[block == k] for k in which])
    last = pick(4)
    return [("c2_batteries_first", pick(2, 3)), ("c2_batteries", pick(1, 0, 5)), ("c2_batteries_last", last[np.argsort(last[:, 2], kind="stable")])]


# Middles of the four tanks in the aerial picture of June 2025
ALLEN_TANKS = [(-7550.5, -8654.0), (-7510.0, -8657.5), (-7555.5, -8688.5), (-7513.0, -8692.5)]


def group(site, phase, unit, at, **more):
    return {"site": site, "phase": phase, "unit": unit, "at": at} | more


def machines():
    out = []
    for site, phase, unit, names in STANDING:
        same = {}
        first = 0
        total = sum(len(rows(n)) for n in names)
        for name in names:
            at = rows(name)
            u = unit or O[name]["unit"]
            # Groups made of several kinds of machine grow through one after the other
            same.setdefault(u, []).append((name, at, first, total))
            first += len(at)
        for u, parts in same.items():
            order = np.concatenate([(np.arange(len(at)) + f + 0.5) / t for _, at, f, t in parts])
            g = group(site, phase, u, np.concatenate([at for _, at, _, _ in parts]), ids=[(name, len(at)) for name, at, _, _ in parts])
            if len(names) > 1 and len(same) > 1:
                g["order"] = order
            if u == "radome":
                g["scale"] = 1.28
            out.append(g)
    e = np.concatenate([np.full(len(BAYS_E), 1696.0), np.full(len(BAYS_W), 1637.2)])
    n = np.array(BAYS_E + BAYS_W)
    y = np.full(len(e), plan.y(O["c2_substation"]["base_elev_m"]))
    out.append(group("two", "c2_substation", "transformer_large", np.column_stack([e, y, n, np.where(e > 1660, 90.0, 270.0)]), ids=[("c2_substation", len(e))]))
    rng = np.random.default_rng(31)
    chillers = [("one", "c1_chillers_2025", placed(first_year.CHILLERS, first_year.ALONG), "c1_chillers"), ("one", "c1_chillers_north", placed(first_year.CHILLERS_NORTH, first_year.ALONG), "c1_chillers")]
    for phase, name in (("c2_chill_e", "c2_chillers_macrohard"), ("c2_chill_s", "c2_chillers_macroharder")):
        chillers.append(("two", phase, rows(name), name))
    chillers.append(("two", "c2_chill_sept", september_chillers(), "c2_chillers_september"))
    for site, phase, at, name in chillers:
        out.append(group(site, phase, "chiller_trailer", at, ids=[(name, len(at))], tint=[BLUE if blue(name, q[0], q[2]) else pick_paint(rng, CHILLER_PAINTS) for q in at], paints=[p for p, _ in CHILLER_PAINTS]))
    # The power station itself is modelled in models/grid/plants.py; its water tanks stand further east and are left to us
    out.append(group("one", "tva_allen", "water_tank", np.array([(e, plan.y(66.0), n, 0.0) for e, n in ALLEN_TANKS]), ids=[("tva_allen_tanks", len(ALLEN_TANKS))]))
    for phase, points in first_year.TURBINES.items():
        out.append(group("one", phase, "turbine_smt130_scr", placed(points), ids=[(phase, len(points))]))
    out.append(group("one", "c1_turbines_small", "turbine_small", placed(first_year.SMALL), ids=[("c1_turbines_small", len(first_year.SMALL))]))
    for unit, points, turn in (("battery_pair", first_year.PAIRS, first_year.ALONG), ("battery_dense", first_year.DENSE, first_year.ALONG - 90)):
        out.append(group("one", "c1_batt_then", unit, placed(points, turn), ids=[("c1_batt_then", len(points))]))
    for phase, at in battery_blocks():
        out.append(group("two", phase, "battery_module_c2", at, ids=[("c2_batt_strip", len(at))]))
    return out


# Vehicles --------------------------------------------------------------------------

def line(e0, n0, e1, n1, count, heading, kinds, fill=0.9, jitter=0.25):
    """`count` places from one end of a row to the other, all with one heading (degrees)."""
    return dict(p=np.column_stack([np.linspace(e0, e1, count), np.linspace(n0, n1, count)]), heading=heading, kinds=kinds, fill=fill, jitter=jitter)


STAFF = {"crossover": 0.36, "suv": 0.16, "sedan": 0.27, "pickup": 0.17, "angular": 0.04}
CREW = {"pickup": 0.60, "worktruck": 0.09, "van": 0.07, "suv": 0.08, "crossover": 0.09, "sedan": 0.07}
FRONT = {"crossover": 0.28, "suv": 0.14, "sedan": 0.2, "pickup": 0.31, "angular": 0.07}  # along the northern front of the second hall


def bays():
    """Marked bays of the painted lots, two rows nose to nose where they are deep enough."""
    out = []
    for p, q, depth, pitch in yards.STALLS:
        p, q = np.asarray(p, float), np.asarray(q, float)
        t = (q - p) / np.linalg.norm(q - p)
        r = np.array([t[1], -t[0]])
        n = int(np.linalg.norm(q - p) / pitch)
        turn = np.degrees(np.arctan2(r[0], r[1]))
        for k, (d, h) in enumerate(((depth * 0.25, turn), (depth * 0.75, turn + 180)) if depth > 8 else ((depth * 0.5, turn),)):
            a, c = p + r * d + t * pitch * 0.5, p + r * d + t * pitch * (n - 0.5)
            out.append(line(*a, *c, n, h, STAFF if p[0] < 0 else CREW, fill=1.0, jitter=0.12))
    return out


def lots():
    """(site, phase, name, rows) of all places where vehicles were seen to stand, by the preview of 28 October 2026 and the photographs."""
    park = bays()
    yield "one", "always", "c1_car_park", [r for r in park if r["p"][0, 0] < 0]
    r = plan.ring("pp_parking")
    (e0, n0), n1 = r.min(0), r[:, 1].max()
    yield "south", "pp_temp", "pp_parking", [line(e0 + 6, n, e0 + 38, n, 13, h, CREW, fill=0.96) for n, h in zip(np.linspace(n0 + 4, n1 - 4, 10), (0, 180) * 5)]
    yield "two", "c2_works", "c2_lots", [r for r in park if r["p"][0, 0] > 0] + [
        line(2166, -16958.6, 2392, -16958.6, 66, 0, FRONT, fill=0.95),
        line(2396, -16958.6, 2556, -16958.6, 46, 0, FRONT, fill=0.5),
        line(2132, -16962, 2158, -16962, 9, 0, STAFF),
        line(2036, -16032, 2114, -16032, 28, 0, CREW), line(2036, -16041, 2114, -16041, 28, 180, CREW),
        line(1706, -16395, 1706, -16421, 9, 90, CREW), line(1603, -16220, 1603, -16290, 7, 4, CREW, fill=1.0),
        line(2018, -16070, 2018, -16128, 6, 0, CREW, fill=0.7), line(2018, -16264, 2018, -16306, 5, 0, CREW, fill=0.6), line(2018, -16424, 2018, -16560, 14, 0, CREW, fill=0.62), line(2150, -16616, 2392, -16616, 22, 90, CREW, fill=0.6)] + [
        line(e, n, e, n, 1, h, kinds, fill=1.0, jitter=0.1) for kinds, spots in (({"pickup": 1.0}, shift.PICKUPS), (STAFF, shift.CARS)) for e, n, h in spots]
    yield "south", "spam_works", "spam_lots", [
        line(1576, -17309, 1638, -17309, 22, 0, CREW), line(1576, -17330, 1638, -17330, 22, 180, CREW), line(1562, -17120, 1562, -17300, 26, 0, CREW, fill=0.7),
        line(1690, -17135, 1684, -17180, 9, 80, CREW, fill=0.8), line(1958, -17040, 1998, -17040, 0, 0, CREW), line(2017, -17030, 2017, -17090, 17, 90, CREW), line(2008, -17118, 2050, -17118, 11, 5, CREW, fill=0.6),
        line(1975, -17255, 2300, -17255, 70, 0, STAFF, fill=0.38), line(1990, -17268, 2300, -17268, 66, 180, STAFF, fill=0.42)]
    yield "south", "gr_works", "gun_lots", [
        line(1240, -18130, 1240, -18230, 16, 85, CREW, fill=0.55), line(1514, -18280, 1530, -18330, 10, 70, CREW, fill=0.8), line(1537, -18160, 1537, -18230, 11, 0, CREW, fill=0.6), line(1318, -17822, 1240, -17826, 14, 0, CREW, fill=0.6)]
    plant = [
        line(1574, -18020, 1574, -18095, 13, 88, CREW), line(1700, -18150, 1712, -18150, 3, 0, CREW), line(1676, -18060, 1676, -18125, 10, 88, CREW, fill=0.8), line(1910, -17975, 1910, -18130, 24, 0, CREW, fill=0.7),
        line(1872, -18265, 1896, -18265, 8, 0, CREW), line(1900, -18258, 1922, -18262, 8, 0, CREW), line(1936, -18262, 1936, -18300, 7, 90, CREW), line(1740, -17874, 1790, -17874, 12, 0, CREW, fill=0.6), line(2072, -18344, 2092, -18344, 6, 0, CREW),
        line(1640, -18483, 1690, -18483, 8, 0, CREW, fill=0.5), line(1716, -18530, 1722, -18560, 7, 60, CREW, fill=0.7)]
    part = lambda r: plan.plant_part(*r["p"][0])
    for phase in dict.fromkeys(map(part, plant)):
        yield "south", phase, "plant_lots", [r for r in plant if part(r) == phase]
    yield "south", "spam_works", "rail_lots", [line(2570, -17270, 2563, -17390, 18, 4, CREW, fill=0.7), line(2660, -17290, 2645, -17480, 10, 0, CREW, fill=0.4), line(2715, -17200, 2735, -17300, 9, 0, CREW, fill=0.5)]


YARD = {  # machines at work: (site, phase): [(kind, e, n, heading)]
    ("two", "c2_works"): shift.MACHINES + [("telehandler", 2250, -16640, 120), ("telehandler", 1768, -16505, 60), ("excavator", 2210, -16660, 330), ("excavator", 1725, -16560, 200), ("boom_lift", 2128, -16258, 300), ("boom_lift", 2120, -16410, 180), ("boom_lift", 2300, -16634, 90), ("boom_lift", 1912, -16452, 200)],
    ("one", "c1_crates"): [("telehandler", -8575, -9478, 100), ("telehandler", -8648, -9420, 180), ("boom_lift", -8655, -9606, 260), ("telehandler", -8890, -9060, 40)],
    ("south", "spam_works"): [("telehandler", 1672, -17112, 70), ("telehandler", 1748, -17088, 90), ("telehandler", 1865, -17086, 270), ("excavator", 1622, -17060, 90), ("excavator", 1634, -17072, 200), ("excavator", 1578, -17128, 180), ("boom_lift", 1832, -17082, 0), ("boom_lift", 1896, -17082, 0), ("telehandler", 2676, -17300, 130), ("telehandler", 2650, -17230, 180), ("telehandler", 2690, -17060, 40)],
    ("south", "gr_works"): [("excavator", 1385, -18270, 160), ("excavator", 1412, -18345, 60), ("excavator", 1492, -17965, 180), ("telehandler", 1355, -17920, 90), ("telehandler", 1352, -18170, 0), ("telehandler", 1470, -18075, 20), ("telehandler", 1244, -17960, 200), ("boom_lift", 1462, -18195, 60), ("boom_lift", 1520, -18030, 180), ("boom_lift", 1350, -18010, 0), ("excavator", 1330, -18300, 0), ("excavator", 1490, -17900, 100)],
    ("south", "pp_temp"): [("telehandler", 1834, -17920, 20), ("telehandler", 1722, -18060, 90), ("telehandler", 1908, -18420, 180), ("telehandler", 1870, -18500, 0), ("telehandler", 1604, -18086, 45), ("excavator", 2010, -18432, 300), ("excavator", 1700, -18390, 230), ("excavator", 1948, -18545, 20), ("boom_lift", 1902, -18480, 90), ("boom_lift", 1948, -18395, 180), ("boom_lift", 1806, -18560, 0), ("telehandler", 2070, -18220, 90)],
}
for item in YARD.pop(("south", "pp_temp")):
    YARD.setdefault(("south", plan.plant_part(*item[1:3])), []).append(item)


def level_place(e, n, heading, others, limit=0.3):
    """The nearest spot within 14 m, clear of `others`, where a machine of 6 by 3 m stands level: what was read off a photograph
    is good to a few metres, and the banks of the pads are narrower than that."""
    f, r = (np.array([np.sin(a), np.cos(a)]) for a in np.radians([heading, heading + 90]))
    foot = np.array([f * i * 2.9 + r * j * 1.4 for i in np.linspace(-1, 1, 5) for j in (-1, 0, 1)])
    best = None
    for d in np.arange(0, 14.1, 1.0):
        for a in np.linspace(0, 2 * np.pi, 12, endpoint=False) if d else (0.0,):
            p = np.array([e, n]) + d * np.array([np.sin(a), np.cos(a)])
            if d and any(np.hypot(*(p - q)) < 7 for q in others):
                continue
            z = ground_at(*(p + foot).T)
            rough = float(z.max() - z.min())
            if rough < limit:
                return float(p[0]), float(p[1])
            if best is None or rough < best[0]:
                best = (rough, float(p[0]), float(p[1]))
    return best[1:]


@functools.lru_cache(maxsize=1)
def at_work():
    """The machines of YARD where they stand level."""
    return {key: [(k, *level_place(e, n, h, [q[1:3] for j, q in enumerate(items) if j != i]), h) for i, (k, e, n, h) in enumerate(items)] for key, items in YARD.items()}


def vehicles():
    """Groups of parked vehicles with, for each, the share of the lot that must be taken for it to be there."""
    rng = np.random.default_rng(1207)
    out = []
    for site, phase, name, parts in lots():
        cars = []
        for r in parts:
            if not len(r["p"]):
                continue
            kinds, share = list(r["kinds"]), np.cumsum(list(r["kinds"].values()))
            for p in r["p"]:
                if rng.random() > r["fill"]:
                    rng.random(6)
                    continue
                kind = kinds[int(np.searchsorted(share / share[-1], rng.random()))]
                q = p + rng.normal(0, r["jitter"], 2)
                h = r["heading"] + rng.normal(0, 1.5) + (180 if rng.random() < 0.24 else 0)
                paint = pick_paint(rng, PAINTS)
                if kind in ("van", "worktruck") and len(cars) % 4:
                    paint = 0  # firms buy white
                q = level_place(*q, h, [c[1:3] for c in cars if abs(c[1] - q[0]) + abs(c[2] - q[1]) < 30], 0.55)
                cars.append((kind, q[0], q[1], h, paint, rng.random()))
        for kind in sorted({c[0] for c in cars}):
            c = [k for k in cars if k[0] == kind]
            e, n = np.array([k[1] for k in c]), np.array([k[2] for k in c])
            out.append(group(site, phase, kind, np.column_stack([e, feet(e, n), n, [k[3] for k in c]]), ids=[(name, len(c))], tint=[k[4] for k in c], paints=[p for p, _ in PAINTS], rank=[k[5] for k in c], lot=name))
    for (site, phase), items in at_work().items():
        for kind in sorted({i[0] for i in items}):
            c = [i for i in items if i[0] == kind]
            e, n = np.array([i[1] for i in c], float), np.array([i[2] for i in c], float)
            out.append(group(site, phase, kind, np.column_stack([e, feet(e, n), n, [i[3] for i in c]]), ids=[("yard", len(c))]))
    return out


def people():
    """The crew round the light tower, some people where the photograph shows them, and one or two beside most machines at work."""
    rng = np.random.default_rng(77)
    names = [p for p, _ in VESTS]

    def of(site, phase, at, name, **more):
        p = np.asarray(at, float)
        return group(site, phase, "worker", np.column_stack([p[:, 0], feet(p[:, 0], p[:, 1]), p[:, 1], p[:, 2]]), ids=[(name, len(p))], tint=[pick_paint(rng, VESTS) for _ in p], paints=names, **more)

    out = [of("two", "c2_crew", shift.crew(), "crew")]
    for (site, phase), items in at_work().items():
        at = [(e, n, rng.uniform(0, 360)) for e, n in shift.ALONE] if site == "two" else []
        for _, e, n, _ in items:
            for _ in range(int(rng.choice([0, 1, 1, 2]))):
                a, d = rng.uniform(0, 2 * np.pi), rng.uniform(4.2, 7.5)
                q = (e + d * np.cos(a), n + d * np.sin(a))
                at.append((*q, np.degrees(np.arctan2(e - q[0], n - q[1])) + rng.normal(0, 25)))
        if at:
            out.append(of(site, phase, at, "people", rank=list(rng.random(len(at)) * 0.9)))
    return out


def poles():
    """Lamp posts that carry the pole lamps of the research file: twin heads along fences and lots, portable towers in the yards."""
    out = []
    for site, key, phase in (("one", "colossus1", "always"), ("two", "colossus2", "c2_works"), ("south", "power_plant", "pp_temp")):
        for kind, unit in (("pole_twin", "pole_twin"), ("floodlight_tower", "light_tower")):
            p = [q for q in plan.sites()["night_lighting"]["poles"][key] if q[2] == kind]
            if p:
                at = np.array([(e, feet(e, n), n, turn) for (e, n, _), turn in zip(p, lamps.headings(p))], float)
                when = np.array([plan.plant_part(e, n) if key == "power_plant" else phase for e, n, _ in p])
                for w in dict.fromkeys(when):
                    out.append(group(site, w, unit, at[when == w], ids=[(kind, int((when == w).sum()))]))
    for key in sorted({t[:2] for t in lamps.TOWERS}):
        p = np.array([t[2:] for t in lamps.TOWERS if t[:2] == key], float)
        out.append(group(*key, "light_tower", np.column_stack([p[:, 0], feet(p[:, 0], p[:, 1]), p[:, 1], p[:, 2]]), ids=[("light_tower", len(p))]))
    return out
