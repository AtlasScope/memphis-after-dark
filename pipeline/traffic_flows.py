"""How many vehicles a day drive on every lane of the network, from the counts of FHWA, TDOT, ARDOT and MDOT.

The counts were matched to OpenStreetMap ways during research (data/traffic/aadt_osm_ways.csv). Streets of the network are
matched to those ways again by place, direction and class, because their numbers change whenever the network is rebuilt.
Streets nobody counts (small streets, alleys, car parks) get what is usual for their kind, and are marked so.
"""
import csv

import numpy as np
import pyarrow.parquet as pq
import shapely

from common import RAW, to_local
from traffic_net import CLASSES, net

# Both directions together where nobody has counted: usual values, the small ones lowered until Memphis' own total of
# vehicle miles on local roads comes out. Assumed.
USUAL = dict(motorway=60000, motorway_link=7000, trunk=22000, trunk_link=4500, primary=15000, primary_link=3500, secondary=8000, secondary_link=2500, tertiary=3200, tertiary_link=1500, unclassified=900, residential=420, living_street=150, service=160, alley=40, driveway=40, parking_aisle=90, busway=60, pedestrian=0)
# Counts are of whole sections; on small streets the section is often a guess of the state's model. These caps keep them small.
CAP = dict(residential=1500, unclassified=2500, living_street=400)
SHIFT = (0.65, -0.55)  # OpenStreetMap to lidar


def ways():
    """Counted ways: line in local metres, vehicles a day, share of single trucks and rigs, one-way or not, class."""
    rows = {int(r["osm_way"]): r for r in csv.DictReader(open(RAW / "traffic" / "aadt_osm_ways.csv"))}
    t = pq.read_table(RAW / "osm" / "osm_roads.parquet", columns=["id", "geometry"])
    ids = t["id"].to_numpy()
    keep = np.isin(ids, np.fromiter(rows, np.int64))
    ids, lines = ids[keep], shapely.from_wkb(np.array(t["geometry"].to_pylist(), object)[keep])
    ok = shapely.get_type_id(lines) == 1
    ids, lines = ids[ok], lines[ok]
    xy = shapely.get_coordinates(lines)
    e, n = to_local(xy[:, 0], xy[:, 1])
    lines = shapely.set_coordinates(lines, np.c_[np.asarray(e) + SHIFT[0], np.asarray(n) + SHIFT[1]])
    r = [rows[int(i)] for i in ids]
    num = lambda k: np.array([float(x[k] or 0) for x in r])
    aadt = num("aadt_way")
    return dict(line=lines, aadt=aadt, su=num("su_way") / np.maximum(aadt, 1), comb=num("comb_way") / np.maximum(aadt, 1), oneway=np.array([x["oneway"] in ("1", "True", "true", "yes") for x in r]), cls=np.array([x["highway"] for x in r]), counted=np.array([x["basis"] == "counted" for x in r]))


def streets():
    """Per street: vehicles a day in one direction, shares of single trucks and rigs, and whether it was counted."""
    N, W = net(), ways()
    tree = shapely.STRtree(W["line"])
    per = np.zeros(N.streets)
    su, comb, counted = np.zeros(N.streets), np.zeros(N.streets), np.zeros(N.streets, bool)
    oneway = (N.flags & 1) > 0
    base = np.array([CLASSES[c].replace("_link", "") for c in N.cls])
    link = np.array(["_link" in CLASSES[c] for c in N.cls])
    wbase = np.array([c.replace("_link", "") for c in W["cls"]])
    wlink = np.array(["_link" in c for c in W["cls"]])
    votes = []
    for share in (0.2, 0.5, 0.8):
        p, d = N.at(np.arange(N.streets), share)
        q = shapely.points(p[:, :2])
        a, b = tree.query(q, predicate="dwithin", distance=14.0)
        # Direction of the way where it passes
        s = shapely.line_locate_point(W["line"][b], q[a])
        u = shapely.get_coordinates(shapely.line_interpolate_point(W["line"][b], np.maximum(s - 2, 0)))
        v = shapely.get_coordinates(shapely.line_interpolate_point(W["line"][b], s + 2))
        g = v - u
        g /= np.maximum(np.hypot(*g.T), 1e-6)[:, None]
        dot = (g * d[a]).sum(1)
        away = shapely.distance(W["line"][b], q[a])
        fits = np.where(W["oneway"][b] & oneway[a], dot, np.abs(dot)) > 0.9
        fits &= (base[a] == wbase[b]) & (link[a] == wlink[b])
        cost = np.where(fits, away, 99.0)
        order = np.lexsort((cost, a))
        a1, k = np.unique(a[order], return_index=True)
        best = np.full(N.streets, -1)
        good = cost[order][k] < 14
        best[a1[good]] = b[order][k][good]
        votes.append(best)
    v = np.array(votes)
    pick = np.where(v[1] >= 0, v[1], np.where(v[0] >= 0, v[0], v[2]))
    has = pick >= 0
    w = pick[has]
    per[has] = np.where(W["oneway"][w], W["aadt"][w], W["aadt"][w] / 2)
    # A way drawn once for both directions, but split in the network
    su[has], comb[has], counted[has] = W["su"][w], W["comb"][w], W["counted"][w]
    for name, most in CAP.items():
        m = N.is_class(name)
        per[m] = np.minimum(per[m], most / 2)
    usual = np.array([USUAL[c] for c in CLASSES])[N.cls] / 2
    per = np.where(has, per, usual)
    per[N.is_class("pedestrian")] = 0
    return dict(per=per, su=np.clip(su, 0, 0.3), comb=np.clip(comb, 0, 0.6), counted=counted, matched=has)


if __name__ == "__main__":
    N, F = net(), streets()
    print("network", N.fingerprint(), N.streets, "streets", N.lanes, "lanes")
    for k, name in enumerate(CLASSES):
        m = N.cls == k
        if m.any():
            km = N.length[m].sum() / 1000
            print(f"{name:15s} {m.sum():6d} matched {F['matched'][m].mean():.2f} counted {F['counted'][m].mean():.2f} per direction {np.average(F['per'][m], weights=N.length[m]):8.0f} max {F['per'][m].max():7.0f} trucks {np.average(F['su'][m] + F['comb'][m], weights=N.length[m]):.3f} km {km:.0f}")
