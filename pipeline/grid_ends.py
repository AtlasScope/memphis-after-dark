"""Where lines end in substations: on which beam, or on which tower that the map lacks."""
import pickle

import numpy as np

from common import RAW
from grid_eye import LACKING
from grid_osm import EXTENT, key
from grid_towers import READ
from grid_yards import BEAM
from models.grid import structures as S


def beam(points):
    """Height of the highest level beam across the line at a gantry, from its points (along, across, up)."""
    p = points[(np.abs(points[:, 0]) < 1.5) & (np.abs(points[:, 1]) < 7)]
    if len(p) < 30:
        return None
    seen = np.zeros((28, 140))
    i, j = np.floor(p[:, 1] / 0.5).astype(int) + 14, np.floor(p[:, 2] / 0.25).astype(int)
    ok = (i >= 0) & (i < 28) & (j >= 0) & (j < 140)
    seen[i[ok], j[ok]] = 1
    share = np.maximum(seen[:, :-1], seen[:, 1:]).mean(0)
    good = np.flatnonzero((share > 0.55) & (np.arange(139) * 0.25 > 8))
    return float(good.max() * 0.25 + 0.25) if len(good) else None


def hooks(way, sup, yards):
    """Many lines end in a yard at a place where the map has no gantry. The wires need something to end on. Returns how many
    got one."""
    import shapely

    tree = shapely.STRtree([y["outline"] for y in yards])
    n = 0
    for l in way.values():
        c = np.array(l["g"].coords)[:, :2]
        for q, before in ((c[0], c[1]), (c[-1], c[-2])):
            if key(q) in sup or np.abs(q).max() > EXTENT or not len(tree.query(shapely.Point(q).buffer(14), predicate="intersects")):
                continue
            d = (q - before) / max(np.hypot(*(q - before)), 1e-6)
            sup[key(q)] = dict(e=q[0], n=q[1], d=d, kind="portal", line=[l["id"]])
            n += 1
    return n


def lacking(out):
    """Adds the towers inside substations that somebody saw and the map does not have, see grid_eye.py."""
    for e, n, _, kind, height, way, ends in LACKING:
        if not kind:
            continue
        s = dict(e=e, n=n, d=np.array(way), kind=kind, height=height, side=0.0, along=0.0, flip=1, pull=True, strung=[], seen=True, gain=READ, turn=0.0, base=None)
        if ends:
            q = min((q for q in out if q["kind"].startswith("portal")), key=lambda q: np.hypot(q["e"] - e, q["n"] - n))
            assert np.hypot(q["e"] - e, q["n"] - n) < 30, "the map has changed"
            q |= s
        else:
            out.append(s | dict(key=("yard", e, n), kv=161, mapped="tower", line=[]))


def on_member(s, yard, big):
    """The beam of a yard that a line ends on: its height, and the way to it. A high one goes first, wires come in high."""
    at, across, best = np.array([s["e"] - yard["e"], s["n"] - yard["n"]]), np.array([s["d"][1], -s["d"][0]]), None
    for m in yard["members"]:
        if m[0] != BEAM or m[1][2] < (12 if big else 7):
            continue
        length = np.hypot(*(m[2] - m[1])[:2])
        way = (m[2] - m[1])[:2] / length
        run, off = np.dot(at - m[1][:2], way), np.dot(at - m[1][:2], [-way[1], way[0]])
        if length > 5 and abs(np.dot(way, across)) > 0.8 and -2.5 < run < length + 2.5 and abs(off) < 8.0 and (best is None or m[1][2] - 0.4 * abs(off) > best[0]):
            best = m[1][2] - 0.4 * abs(off), float(m[1][2]), np.array([way[1], -way[0]]) * off
    return best and best[1:]


def level_row(points, reach=8.0):
    """The longest level row of points across the end of a line (points: along, across, up): its height and how far along the
    line it lies. Some beams left too few points to be read as a member of the yard but still enough for this."""
    p = points[(np.abs(points[:, 0]) < reach + 2) & (np.abs(points[:, 1]) < 9) & (points[:, 2] > 7) & (points[:, 2] < 34)]
    best = None
    if len(p) < 10:
        return best
    for tilt in np.radians(np.arange(-12, 13, 4)):
        x, y = p[:, 0] * np.cos(tilt) + p[:, 1] * np.sin(tilt), p[:, 1] * np.cos(tilt) - p[:, 0] * np.sin(tilt)
        full = np.zeros((int((2 * reach + 8) / 0.3) + 1, 118, 44), bool)
        full[((x + reach + 4) / 0.3).astype(int), (p[:, 2] / 0.3).astype(int), ((y + 11) / 0.5).astype(int)] = True
        full = full[:-1, :-1] | full[1:, :-1] | full[:-1, 1:] | full[1:, 1:]
        for a, b in np.argwhere(full.sum(2) >= 7):
            at = np.flatnonzero(full[a, b])
            for part in np.split(at, np.flatnonzero(np.diff(at) > 3) + 1):  # no gap of more than a metre
                wide, along = part[-1] - part[0] + 1, (a + 1) * 0.3 - reach - 4
                score = len(part) ** 2 / wide - 0.12 * abs(along)
                if wide >= 9 and len(part) >= 0.65 * wide and score >= 8 and abs(along) <= reach and (best is None or score > best[0]):
                    best = score, (b + 1) * 0.3, along
    return best and best[1:]


def gantries(out, yards, kinds):
    """Where the survey of a yard shows the beam a line ends on, the wires hang on that beam and no second one is drawn.
    Where it shows only a row of points, the gantry is drawn there and as high as they are. Returns how many of each."""
    points = pickle.loads((RAW / "power" / "yard_points.pkl").read_bytes())
    points = [q for q in points.values() if q]
    found, rows = 0, 0
    for s in out:
        if not s["kind"].startswith("portal"):
            continue
        big = s["kind"] == "portal500"
        y = min((y for y in yards if y["seen"]), key=lambda y: np.hypot(y["e"] - s["e"], y["n"] - s["n"]))
        best = on_member(s, y, big) if np.hypot(y["e"] - s["e"], y["n"] - s["n"]) < 400 else None
        if best:
            up, move, kind = best[0] + y["y"] - s["y"], best[1], "gantry500" if big else "gantry161"
            found += 1
        else:
            q = min(points, key=lambda q: np.hypot(q["e"] - s["e"], q["n"] - s["n"]))
            p = q["points"] + np.array([q["e"] - s["e"], q["n"] - s["n"], 0.0])
            row = None if s["seen"] else level_row(np.stack([p[:, :2] @ s["d"], p[:, :2] @ (s["d"][1], -s["d"][0]), p[:, 2]], 1))
            if not row:
                continue
            up, move, kind = row[0], row[1] * s["d"], s["kind"]
            rows += 1
        s["e"] += move[0]
        s["n"] += move[1]
        rail = next(h[1] for h in kinds[kind].holds if h[4] == S.PHASE)
        s["kind"], s["height"], s["seen"] = kind, up + kinds[kind].height - rail, True
    return found, rows
