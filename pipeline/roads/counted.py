"""Lanes of broad streets for which the map gives no number.

Downtown they were read from the aerial picture of June 2025, drawn straight along the street, beside the echo of the
paint in the lidar survey of 2017. In the old neighbourhoods around it a stretch between two counted ones of the same
street has as many lanes as the narrower of them, because the kerbs there run straight on from junction to junction.
"""
from functools import lru_cache

import shapely

from . import source
from .graph import CLASSES, number, road_class

# way of the map: lanes against its direction, for turning in the middle, along it
READ = {
    1387962897: "3 0 3", 1388162383: "3 1 3", 1190563101: "3 1 3",  # Poplar Avenue
    48941868: "2 0 2", 738213667: "2 0 2", 1442578478: "2 0 2", 738213669: "2 0 2",  # Jefferson Avenue
    635723722: "2 1 2", 635723577: "2 1 2", 49553963: "2 1 2", 49553968: "2 1 2", 19636470: "2 1 2",  # South Parkway West
    458901506: "2 0 2", 458901507: "2 0 2", 19636229: "2 0 2", 368790582: "2 0 2", 635766835: "2 0 2", 1387199463: "2 0 2",  # and East
    613382930: "2 0 2", 19624498: "2 0 2", 1474475684: "2 0 2", 1474475685: "2 0 2",  # West McLemore Avenue
    389728446: "2 0 2", 389728450: "2 0 2",  # and East
    25887668: "2 0 2",  # North Third Street
    19633354: "2 0 2", 635766918: "2 0 2",  # Firestone Avenue
    635723723: "2 0 2", 1392673371: "1 0 1", 1001214351: "1 0 1", 19636964: "1 0 1", 147607582: "1 0 1",  # Florida Street
    19630722: "1 1 1", 110852887: "1 1 1", 1412495255: "2 1 2",  # Chelsea Avenue
    1463644001: "2 0 2", 585508290: "2 0 2", 1391296761: "2 1 1", 635766806: "2 1 2",  # South Pauline Street
    19630395: "2 1 2", 635672269: "2 1 2", 635672270: "2 1 2",  # and North
    165538125: "1 1 1", 585510373: "1 1 1", 1388710822: "1 1 1", 1388904537: "1 0 1", 19608449: "1 0 1",  # Dr. M. L. King Jr Avenue
    1446430717: "1 1 1", 1436845390: "1 1 1", 19617780: "1 1 1", 97954655: "1 1 1", 868720946: "1 1 1",  # Manassas Street
    1390945626: "1 0 1", 1394101903: "1 0 1", 1005610056: "1 1 1", 962034384: "1 1 1",
    745245319: "2 1 2", 1389990338: "1 1 1", 1389988243: "1 1 1", 1476826777: "1 1 1", 928433102: "1 1 1",  # North Dunlap Street
    1381255597: "1 1 1",  # Mississippi Boulevard
}
# where the survey took the back of the walk or a painted line for the kerb: metres to the left and to the right
KERBS = {19630722: (7.3, 8.4), 635723723: (10.9, 6.5), 1392673371: (5.6, 6.7), 1001214351: (5.9, 7.0), 745245319: (7.4, 11.0)}
FAR = 1300.0  # metres over which one counted end alone tells


def told(t):
    return any(k.startswith(("lanes", "turn:lanes")) for k in t)


def layout(row):
    """The row as tags of the map."""
    back, both, forth = map(int, row.split())
    t = {"lanes": str(back + both + forth), "lanes:backward": str(back), "lanes:forward": str(forth)}
    return {**t, "lanes:both_ways": "1"} if both else t


def between():
    """Rows for the streets of the old neighbourhoods, from the counted stretches before and behind them."""
    from .sections import OLD

    roads = [w for w in source.mains()["roads"] if (c := road_class(w["tags"])) and CLASSES[c][1] >= 5]
    roads = [w for w in roads if w["tags"].get("oneway") not in ("yes", "-1", "1", "true") and w["tags"].get("junction") != "roundabout"]
    name = lambda w: w["tags"].get("name") or w["tags"].get("ref")
    ends = {}
    for w in roads:
        for n in {w["nodes"][0], w["nodes"][-1]}:
            ends.setdefault((n, name(w)), []).append(w)
    out, seen = {}, set()
    for w in roads:
        c = road_class(w["tags"])
        if told(w["tags"]) or CLASSES[c][3] != 2 or c == "trunk" or w["id"] in seen or name(w) is None:
            continue
        chain, found = [w], []
        seen.add(w["id"])
        for side in (0, -1):
            x, n, got = w, w["nodes"][side], None
            while len(near := [y for y in ends.get((n, name(w)), []) if y["id"] != x["id"]]) == 1:
                x = near[0]
                if told(x["tags"]):
                    got = int(number(x["tags"].get("lanes")) or 0)
                    break
                if x["id"] in seen:
                    break
                seen.add(x["id"])
                chain.append(x)
                n = x["nodes"][-1] if x["nodes"][0] == n else x["nodes"][0]
            found.append(got)
        n = min((x for x in found if x is not None), default=0)
        if n < 4 or not OLD.contains(shapely.Point(shapely.get_coordinates(w["g"]).mean(0))):
            continue
        if None in found:
            if sum(x["g"].length for x in chain) > FAR:
                continue
            n -= n % 2
        for x in chain:
            out[x["id"]] = f"{n // 2} {n % 2} {n // 2}"
    return out


@lru_cache
def rows():
    return {**source.stage("counted", between), **READ}
