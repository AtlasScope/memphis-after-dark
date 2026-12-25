"""Makes whole frames out of the loose straight pieces that the surveys show of a substation (grid_lidar.py yards).

Beams and busbars are where the points put them. Laser beams from above rarely reach the columns, so a column is set
wherever a beam ends or has gone far without one; that is the only thing guessed. A member is (kind, axis, u, v, z, length):
axis 0 and 1 run along the two axes of the yard at height z, axis 2 stands on the ground and is `length` tall.
"""
import numpy as np

BEAM, TUBE, COLUMN, POST, MAST = range(5)


def merged(h):
    """Joins pieces of one line across small gaps, and the two or four chords of a lattice beam into one."""
    out = []
    for axis in (0, 1):
        a = np.array([b[1:6] for b in h if b[0] == axis]).reshape(-1, 5)
        a = a[np.argsort(a[:, 0] - a[:, 1])]
        while len(a):
            c, a = a[0], a[1:]
            while len(a):
                gap = np.maximum(c[0], a[:, 0]) - np.minimum(c[1], a[:, 1])
                near = np.flatnonzero((np.abs(a[:, 3] - c[3]) <= 0.85) & (np.abs(a[:, 2] - c[2]) <= 0.95) & (gap <= 3.2))
                if not len(near):
                    break
                j = near[0]
                b = a[j]
                apart = max(abs(c[2] - b[2]), abs(c[3] - b[3]))
                w = (c[1] - c[0]) / (c[1] - c[0] + b[1] - b[0])
                side = max(c[4], b[4], apart + 0.25 if gap[j] < -1.5 and apart > 0.3 else 0)
                c = np.array([min(c[0], b[0]), max(c[1], b[1]), c[2] * w + b[2] * (1 - w), c[3] * w + b[3] * (1 - w), side])
                a = np.delete(a, j, 0)
            out.append([axis, *map(float, c)])
    return out


def tidy(bars):
    """Members of a yard from the raw runs (axis, start, end, place on the other axes, spread on them, how filled)."""
    flat = [(b[0], b[1], b[2], b[3], b[4], max(b[5], b[6])) for b in bars if b[0] < 2 and b[4] > 2.2]
    tall = [b for b in bars if b[0] == 2]
    flat = merged(flat)
    # Thin lines high up are the wires that come in, which are drawn from their towers
    flat = [b for b in flat if (b[2] - b[1] > 2.6) and not (b[4] > 11.5 and b[5] < 0.45)]
    # Ends that nearly meet a crossing beam of the same height are led up to it
    for b in flat:
        for end, sign in ((1, -1), (2, 1)):
            best = None
            for c in flat:
                if c[0] == b[0] or abs(c[4] - b[4]) > 0.9 or not (c[1] - 1.5 < b[3] < c[2] + 1.5):
                    continue
                d = (c[3] - b[end]) * sign
                if -1.2 < d < 2.6 and (best is None or abs(d) < abs(best - b[end])):
                    best = c[3]
            if best is not None:
                b[end] = best
    out, feet = [], []

    def at(b, t):
        return (t, b[3]) if b[0] == 0 else (b[3], t)

    def stand(u, v, z, kind):
        for f in feet:
            if np.hypot(f[0] - u, f[1] - v) < (2.0 if kind == COLUMN else 1.3):
                f[2] = max(f[2], z)
                f[3] = min(f[3], kind)
                return
        feet.append([u, v, z, kind])

    # Columns the survey did see, where they carry something, and free masts
    for b in tall:
        u, v, z = b[3], b[4], b[2]
        near = [c for c in flat if abs((v if c[0] == 0 else u) - c[3]) < 1.2 and c[1] - 1.2 < (u if c[0] == 0 else v) < c[2] + 1.2 and c[4] < z + 2.2]
        if near:
            c = max(near, key=lambda c: c[4])
            stand(*at(c, min(max(u if c[0] == 0 else v, c[1]), c[2])), c[4], COLUMN if c[5] > 0.45 else POST)
        elif z > 9 and b[7] > 0.4 and b[2] - b[1] > 5:
            feet.append([u, v, z, MAST])
    for b in sorted(flat, key=lambda b: -b[5]):
        kind = COLUMN if b[5] > 0.45 else POST
        n = max(1, int(np.ceil((b[2] - b[1]) / (14.0 if kind == COLUMN else 8.5))))
        for i in range(n + 1):
            stand(*at(b, b[1] + (b[2] - b[1]) * i / n), b[4], kind)
    for b in flat:
        u, v = at(b, b[1])
        out.append((BEAM if b[5] > 0.45 else TUBE, b[0], u, v, b[4], b[2] - b[1]))
    for u, v, z, kind in feet:
        out.append((kind, 2, u, v, 0.0, z))
    return out


def from_map(lines, turn, e, n):
    """Yards no survey has seen: their busbars as mapped, at a usual height, on posts."""
    c, s = np.cos(turn), np.sin(turn)
    out = []
    for g, high in lines:
        p = np.array(g.coords)[:, :2] - (e, n)
        q = np.stack([p[:, 0] * c + p[:, 1] * s, -p[:, 0] * s + p[:, 1] * c], 1)
        for a, b in zip(q, q[1:]):
            d = np.abs(b - a)
            axis = int(d[1] > d[0])
            length = float(d.max())
            if length < 3:
                continue
            u, v = np.minimum(a, b) if d.min() < 0.3 * length else (None, None)
            if u is None:
                continue
            if axis == 0:
                v = (a[1] + b[1]) / 2
            else:
                u = (a[0] + b[0]) / 2
            kind = BEAM if high and length > 12 and length < 40 else TUBE
            out.append((kind, axis, float(u), float(v), 11.0 if kind == BEAM else 6.0, length))
            k = max(1, int(np.ceil(length / (14.0 if kind == BEAM else 8.5))))
            for i in range(k + 1):
                t = length * i / k
                out.append((COLUMN if kind == BEAM else POST, 2, float(u + (t if axis == 0 else 0)), float(v + (t if axis == 1 else 0)), 0.0, 11.0 if kind == BEAM else 6.0))
    return out


def steel(members, fence, e, n, turn):
    """Members as bars for the page, in the frame of the yard: x along its first axis, y up, z along its second.

    Rows of (x0, y0, z0, r0, x1, y1, z1, r1, material, level, share of steel)."""
    from models.grid.structures import ANGLE, BOTH, BRACE, BUS, FINE, LACE, MESH, STEEL, STRING

    out = []

    def bar(a, b, r0, r1, kind, level, dense=1.0):
        out.append((*a, r0, *b, r1, kind, level, dense))

    for kind, axis, u, v, z, length in members:
        a = (u, z, v)
        b = (u + (length if axis == 0 else 0), z + (length if axis == 2 else 0), v + (length if axis == 1 else 0))
        if kind == BEAM:
            bar(a, b, 0.42, 0.42, LACE | ANGLE, BOTH, 0.36)
        elif kind == COLUMN:
            bar(a, b, 0.36, 0.28, LACE | ANGLE, BOTH, 0.4)
        elif kind == TUBE:
            bar(a, b, 0.055, 0.055, BUS, BRACE)
        elif kind == MAST:
            bar(a, b, 0.17, 0.05, STEEL, BOTH)
        elif length > 2.6:
            top = b[1]
            bar(a, (u, top - 1.35, v), 0.085, 0.085, STEEL | ANGLE, BRACE)
            bar((u, top - 1.35, v), (u, top - 0.05, v), 0.11, 0.11, STRING, FINE)
    c, s = np.cos(turn), np.sin(turn)
    if fence is not None:
        for g in getattr(fence, "geoms", [fence]):
            p = np.array(g.simplify(0.6).exterior.coords)[:, :2] - (e, n)
            q = np.stack([p[:, 0] * c + p[:, 1] * s, -p[:, 0] * s + p[:, 1] * c], 1)
            for a, b in zip(q, q[1:]):
                if np.hypot(*(b - a)) > 1.0:
                    bar((a[0], 1.2, a[1]), (b[0], 1.2, b[1]), 1.2, 1.2, MESH, BRACE)
    return out


def build(ground):
    """Every substation as one structure of its own, and its transformers: (yards, transformers)."""
    import pickle

    import shapely

    from common import RAW
    from grid_osm import EXTENT, read, stations, volts

    f = RAW / "power" / "yards_seen.pkl"
    seen = pickle.loads(f.read_bytes()) if f.exists() else {}
    lines, points, areas = read()
    rails = [(l["g"], volts(l["tags"]) >= 100) for l in lines if l["tags"].get("line") in ("busbar", "bay") or l["tags"]["power"] in ("busbar", "bay")]
    tree = shapely.STRtree([g for g, _ in rails])
    cans = [(a["g"].centroid, a["g"]) for a in points + areas if a["tags"].get("power") == "transformer"]
    yards, units = [], []
    for a in stations(areas):
        g, t = a["g"], a["tags"]
        c = g.centroid
        if max(abs(c.x), abs(c.y)) > EXTENT or t.get("location") in ("underground", "indoor") or t.get("building"):
            continue
        s = seen.get(a["id"])
        if s and s["bars"]:
            e, n, turn = s["e"], s["n"], s["turn"]
            members = tidy(s["bars"])
        else:
            e, n = c.x, c.y
            ring = np.array(g.minimum_rotated_rectangle.exterior.coords)[:, :2]
            d = max(np.diff(ring, axis=0), key=lambda d: np.hypot(*d))
            turn = float(np.arctan2(d[1], d[0]))
            inside = [rails[i] for i in tree.query(g, predicate="intersects")]
            members = from_map(inside, turn, e, n)
        y = float(np.median(ground(e + np.linspace(-15, 15, 5), n + np.linspace(-15, 15, 5))))
        # The longest pieces say what it is; the page has room for 32,768 bars in all
        members = sorted(members, key=lambda m: -m[5])[: 560 if volts(t) >= 400 else 420]
        rows = steel(members, g, e, n, turn)
        kv = volts(t)
        yards.append(dict(id=a["id"], name=t.get("name") or "", owner=t.get("operator") or "", kv=kv, seen=bool(s and s["bars"]), e=e, n=n, y=y, turn=-turn, bars=rows, members=members, outline=g))
        for p, shape in cans:
            if not g.contains(p):
                continue
            box = np.array(shape.minimum_rotated_rectangle.exterior.coords)[:, :2] if shape.area > 4 else None
            size = float(np.sqrt(shape.area)) if box is not None else 0.0
            units.append((p.x, p.y, float(ground([p.x], [p.y])[0]), -turn, size, kv))
    return yards, units
