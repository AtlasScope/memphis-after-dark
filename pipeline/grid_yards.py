"""Substations as bars for the page: what the surveys show of them (grid_steel.py), and for the few that no survey has seen
what the map says.

Places, heights and sizes of beams, columns, tubes and posts are measured. That a tube lies on insulators, what a breaker
looks like and where the few posts stand that no point shows is typical and not measured.
"""
import numpy as np

from grid_steel import BEAM, COLUMN, GEAR, LEG, MAST, POST, RAIL, TUBE, WIRE


def from_map(lines, e, n):
    """Yards no survey has seen: their busbars as mapped, at a usual height, on posts."""
    out = []
    for g, high in lines:
        p = np.array(g.coords)[:, :2] - (e, n)
        for a, b in zip(p, p[1:]):
            length = float(np.hypot(*(b - a)))
            if length < 3:
                continue
            beam = high and 12 < length < 40
            z, turn = 11.0 if beam else 6.0, float(np.arctan2(b[1] - a[1], b[0] - a[0]))
            out.append((BEAM if beam else TUBE, np.r_[a, z], np.r_[b, z], 0.42 if beam else 0.055))
            k = max(1, int(np.ceil(length / (14.0 if beam else 8.5))))
            for i in range(k + 1):
                out.append((COLUMN if beam else POST, *(a + (b - a) * i / k), z, 0.36 if beam else 0.1, turn, False))
    return out


def insulator(kv, top):
    """Length of the insulators on which a tube lies: what the voltage asks for, as far as the post is tall enough."""
    want = 3.6 if kv >= 345 and top > 7 else 2.2 if kv >= 230 and top > 5 else 1.4 if kv >= 161 else 1.0 if kv >= 60 else 0.45
    return min(want, 0.45 * top)


def on_ground(members, over):
    """A yard is seldom as level as it looks. Members were measured from the ground right below them, so each goes up or
    down with it: what lies at both ends, what stands gets the height of its foot as an eighth number."""
    lying = [i for i, m in enumerate(members) if m[0] in (BEAM, TUBE, RAIL, WIRE)]
    out = [tuple(m) for m in members]
    if lying:
        for end in (1, 2):
            up = over(np.array([members[i][end][:2] for i in lying]))
            for i, z in zip(lying, up):
                out[i] = (*out[i][:end], out[i][end] + (0, 0, z), *out[i][end + 1 :])
    rest = [i for i, m in enumerate(members) if m[0] not in (BEAM, TUBE, RAIL, WIRE)]
    if rest:
        for i, z in zip(rest, over(np.array([members[i][1:3] for i in rest]))):
            out[i] = (*out[i], float(z))
    return out


def steel(members, fence, e, n, kv, over):
    """Members as bars for the page: x to the east, y up, z to the north, from the middle of the yard.

    Rows of (x0, y0, z0, r0, x1, y1, z1, r1, material, level, share of steel, turn of the sides in radians)."""
    from models.grid.structures import ANGLE, BOTH, BRACE, BUS, FINE, LACE, MESH, STEEL, STRING, TIN

    out = []

    def bar(a, b, r0, r1, kind, level, dense=1.0, turn=0.0):
        out.append((a[0], a[2], a[1], r0, b[0], b[2], b[1], r1, kind, level, dense, turn % (np.pi / 2)))

    for m in members:
        kind = m[0]
        if kind in (BEAM, TUBE, RAIL, WIRE):
            _, a, b, half = m[:4]
            if kind == BEAM:
                bar(a, b, half, half, LACE | ANGLE, BOTH, 0.36)
            elif kind == TUBE:
                bar(a, b, half, half, BUS, BRACE)
            elif kind == RAIL:
                bar(a, b, half, half, STEEL | ANGLE, BRACE)
            else:
                # A wire between two beams, with its insulators at both ends
                u, L = (b - a) / np.linalg.norm(b - a), np.linalg.norm(b - a)
                s = min(insulator(kv, 20.0) * 1.15, 0.25 * L)
                low, at = m[4], lambda t: a + (b - a) * t + (0, 0, -4 * m[4] * t * (1 - t))
                knots = [at(t) for t in np.r_[s / L, np.linspace(0, 1, 6 if low > 0.3 else 3)[1:-1], 1 - s / L]]
                for p, q in zip(knots, knots[1:]):
                    bar(p, q, half, half, BUS, BRACE)
                bar(a, knots[0], 0.11, 0.11, STRING, BRACE)
                bar(b, knots[-1], 0.11, 0.11, STRING, BRACE)
            continue
        _, x, y, top, half, turn, _, low = m
        foot, head = np.array([x, y, low - 0.1]), np.array([x, y, low + top])
        if kind == COLUMN:
            if half > 0.24:
                bar(foot, head, half, 0.88 * half, LACE | ANGLE, BOTH, 0.4, turn)
            else:
                bar(foot, head, 0.15, 0.13, STEEL, BOTH)
        elif kind == MAST:
            if half > 0.45 and top > 14:
                bar(foot, head, min(half, 0.8), 0.3, LACE | ANGLE, BOTH, 0.4, turn)
            else:
                bar(foot, head, 0.17, 0.05, STEEL, BOTH)
        elif kind == LEG:
            bar(foot, head, 0.08, 0.08, STEEL | ANGLE, BRACE, 1.0, turn)
        elif kind == POST:
            s = insulator(kv, top)
            mid = head - (0, 0, s)
            r = 0.085 if top < 9 else 0.17
            bar(foot, mid, r, r, STEEL, BRACE)
            bar(mid, head, 0.11, 0.11, STRING, FINE)
        elif kind == GEAR:
            # Breakers and instruments: a tank on legs for every phase, and insulators that carry the current in and out
            c, s = np.cos(turn), np.sin(turn)
            w, d = half
            u, v = np.array([c, s, 0.0]), np.array([-s, c, 0.0])
            if d > w:
                u, v, w, d = v, u, d, w  # phases stand beside each other along u
            n_ = 3 if w > 2.2 else 1
            for k in range(n_):
                o = np.array([x, y, low]) + u * (w * 0.8 * ((k + 0.5) / n_ - 0.5))
                h = min(0.42 * top, 2.4)
                bar(o, o + (0, 0, h), 0.09, 0.09, STEEL | ANGLE, BRACE, 1.0, turn)
                if d > 1.2:
                    t = min(0.33 * d, 1.1)
                    bar(o + v * t + (0, 0, h), o - v * t + (0, 0, h), 0.32, 0.32, TIN, BRACE)
                    for q in (-1, 1):
                        bar(o + v * q * t * 0.7 + (0, 0, h + 0.25), o + v * q * min(0.5 * d, t * 1.7) + (0, 0, top), 0.14, 0.12, STRING, BRACE)
                else:
                    bar(o + (0, 0, h), o + (0, 0, h + 0.18 * top), 0.24, 0.24, TIN, BRACE)
                    bar(o + (0, 0, h + 0.18 * top), o + (0, 0, top), 0.14, 0.12, STRING, BRACE)
    if fence is not None:
        for g in getattr(fence, "geoms", [fence]):
            p = np.array(g.simplify(0.6).exterior.coords)[:, :2] - (e, n)
            for a, b in zip(p, p[1:]):
                if np.hypot(*(b - a)) > 1.0:
                    q = np.linspace(a, b, int(np.hypot(*(b - a)) / 30) + 2)
                    q = np.column_stack([q, over(q) + 1.2])
                    for c, d in zip(q, q[1:]):
                        bar(c, d, 1.2, 1.2, MESH, BRACE)
    return out


def build(ground):
    """Every substation as one structure of its own, and its transformers: (yards, transformers)."""
    import pickle

    import shapely

    from common import RAW
    from grid_osm import EXTENT, read, stations, volts

    f = RAW / "power" / "yards_read.pkl"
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
        s, kv = seen.get(a["id"]), volts(t)
        if s and s["members"]:
            e, n, turn, members = s["e"], s["n"], s["turn"], s["members"]
        else:
            e, n = c.x, c.y
            ring = np.array(g.minimum_rotated_rectangle.exterior.coords)[:, :2]
            d = max(np.diff(ring, axis=0), key=lambda d: np.hypot(*d))
            turn = float(np.arctan2(d[1], d[0]))
            members = from_map([rails[i] for i in tree.query(g, predicate="intersects")], e, n)
        y = float(np.median(ground(e + np.linspace(-15, 15, 5), n + np.linspace(-15, 15, 5))))
        over = lambda q: np.asarray(ground(e + q[:, 0], n + q[:, 1]), float) - y
        members = on_ground(members, over)
        rows = steel(members, g, e, n, kv, over)
        yards.append(dict(id=a["id"], name=t.get("name") or "", owner=t.get("operator") or "", kv=kv, seen=bool(s and s["members"]), e=e, n=n, y=y, turn=0.0, bars=rows, members=members, outline=g))
        for p, shape in cans:
            if not g.contains(p):
                continue
            box = np.array(shape.minimum_rotated_rectangle.exterior.coords)[:, :2] if shape.area > 4 else None
            size = float(np.sqrt(shape.area)) if box is not None else 0.0
            units.append([p.x, p.y, float(ground([p.x], [p.y])[0]), -turn, size, kv])
    return yards, units
