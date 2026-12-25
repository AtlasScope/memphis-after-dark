"""Walls, roofs and rear sides that all houses of the row share, from their measured pieces in row.json."""
import numpy as np
import shapely

from southmain.kit import CORRUGATED, FLATS, Face, PALE, box, brick, ccw, grow, house, hung, lid, lintels, matte, opened, poly, quads, rect, sills, spots, tone, unit, up  # noqa: F401
from southmain.site import ROW, landmark


def front(id, group="row"):
    """Registers the recipe of one house."""
    return landmark(id, group)


def close(p, cell=0.4):
    """Plain wall behind the gaps that a recipe leaves.

    A recipe draws a side of its house in one plane, the house as measured steps in and out. Every side that a recipe has taken
    over is looked at from the street and from the roof; where one would see the back of some other wall, wall is added.
    """
    if not p.skins:
        return
    V = np.concatenate([q[:, :3] for q in p.b.p])[np.concatenate(p.b.i).reshape(-1, 3)]
    for f, s0, s1, foot, h, rim, look, coping in p.skins:
        t, o = np.append(np.asarray(f.t, float), 0.0), np.append(np.asarray(f.o, float), 0.0)
        base = f.plan(0, 0)
        q = np.stack([V[..., 0] - base[0], -V[..., 2] - base[1]], -1)
        S, Y, D = q @ t[:2], V[..., 1], q @ o[:2]
        near = (S.max(1) > s0) & (S.min(1) < s1) & (D.max(1) > -2.8) & (D.min(1) < 0.4)
        S, Y, D = S[near], Y[near], D[near]
        turn = (S[:, 1] - S[:, 0]) * (Y[:, 2] - Y[:, 0]) - (S[:, 2] - S[:, 0]) * (Y[:, 1] - Y[:, 0])
        flat = np.abs(turn) > 1e-9
        S, Y, D, turn = S[flat], Y[flat], D[flat], turn[flat]

        def look_at(s, y, inside):
            """For every point of a grid: depth of the first face there and whether one sees its front."""
            A, B = np.meshgrid(s, y, indexing="ij")
            A, B = A.ravel()[:, None], B.ravel()[:, None]
            w = [((S[:, j] - A) * (Y[:, k] - B) - (S[:, k] - A) * (Y[:, j] - B)) / turn for j, k in ((1, 2), (2, 0), (0, 1))]
            hit = np.all([v > -1e-6 for v in w], 0)
            d = sum(v * D[:, k] for k, v in enumerate(w))
            d = np.where(hit & (d < 0.32) & (d > (-0.7 if inside else -2.7)), d if not inside else -d, -np.inf)
            i = d.argmax(1)
            best = d[np.arange(len(d)), i]
            return np.where(np.isfinite(best), best if not inside else -best, np.nan).reshape(len(s), -1), (np.isfinite(best) & ((turn[i] > 0) != inside)).reshape(len(s), -1)

        n = max(1, int(round((s1 - s0) / cell)))
        e = np.linspace(s0, s1, n + 1)
        low = max(foot, f.lowest(s0, s1) - 0.1)
        g = np.linspace(low, h + rim, max(2, int(round((h + rim - low) / cell))) + 1)
        depth, seen = look_at((e[1:] + e[:-1]) / 2, (g[1:] + g[:-1]) / 2, False)
        gap = ~seen
        if gap.sum() > 1:
            wide = gap.copy()  # half a step further where a wall in front hides it
            for k in (0, 1):
                for i in (-1, 1):
                    m = np.roll(gap, i, k)
                    m[(0 if i > 0 else -1,) if k == 0 else (slice(None), 0 if i > 0 else -1)] = False
                    wide |= m & (np.nan_to_num(depth, nan=-9) > -0.03)
            for a, b, c, d in patches(wide):
                f.wall(e[a], e[b], g[c] if c else foot, g[d], -0.05, **look)
        # From the roof: walls that rise above the measured rim have a back and a top too.
        g = h + rim + 0.02 + np.arange(16) * 0.15
        depth, seen = look_at((e[1:] + e[:-1]) / 2, g + 0.07, True)
        bare = np.isfinite(depth) & ~seen
        bare &= np.cumprod(np.isfinite(depth), 1).astype(bool)
        for a, b, c, d in patches(bare):
            top = g[d] if d < 16 else g[-1] + 0.15
            quads(p.b, [[f.at(e[b], g[c] - 0.04, -0.24), f.at(e[a], g[c] - 0.04, -0.24), f.at(e[a], top, -0.24), f.at(e[b], top, -0.24)]], **(tone(look, 0.95) | {"ao": 0.8}))
            quads(p.b, [[f.at(e[a], top, 0.0), f.at(e[b], top, 0.0), f.at(e[b], top, -0.24), f.at(e[a], top, -0.24)]], **coping)


def patches(m):
    """Rectangles (first and last column, first and last row) that cover the marked cells of a grid."""
    runs = []
    for q in m:
        k = np.flatnonzero(np.diff(np.concatenate([[0], q.astype(int), [0]])))
        runs.append(tuple(zip(k[::2].tolist(), k[1::2].tolist())))
    out, a = [], 0
    for b in range(1, len(runs) + 1):
        if b == len(runs) or runs[b] != runs[a]:
            out += [(a, b, c, d) for c, d in runs[a]]
            a = b
    return out


def body(p, wall, roof_look=None, skip=("front",), back=None, coping=None, sides=None, flue=None, pieces=None, floor=-1.5, lip=None, things=True):
    """Walls and roofs of a house of the row, from its measured pieces.

    wall: look of the plain walls; sides: {name of a side: look} where they differ. skip: sides that a recipe draws itself.
    The names of the sides are front (v = 0), left and right as seen from the street, and back. back: window pattern of the
    rear. pieces: [(ring, height, rim)...] instead of the measured ones, where the survey caught a neighbour's wall.
    """
    row = ROW[p.id]
    coping = coping or matte(170, 166, 156)
    seen = [q for q in row["levels"] if q["h"] > 1.5]
    grey = next((q["roof"] for q in sorted(seen, key=lambda q: -shapely.Polygon(q["ring"]).area) if q.get("roof")), (150, 148, 142))
    pieces = [(ccw(rect(*r) if np.ndim(r) == 1 else r), h, rim) for r, h, rim in pieces] if pieces else [(np.asarray(q["ring"], float), q["h"], q["lip"] if lip is None else lip) for q in seen]
    shapes = [poly(r) for r, _, _ in pieces]
    whole = shapely.union_all([s.buffer(0.05) for s in shapes])
    for (ring, h, rim), shape in zip(pieces, shapes):
        inner = grow(ring, -0.26)
        near = [q for q in seen if q.get("roof") and shapely.Polygon(q["ring"]).intersection(shape).area > 0.5 * shape.area]
        lid(p.b, ring, h, **(roof_look or matte(*(near[0]["roof"] if near else grey))))
        for i, (a, c) in enumerate(zip(ring, np.roll(ring, -1, 0))):
            j = (i + 1) % len(ring)
            f = p.face(a, c)
            if f.L < 0.12:
                continue
            S = np.arange(0.25, f.L, 0.5) if f.L > 0.6 else np.array([f.L / 2])
            beyond = []
            for s in S:
                q = shapely.Point(f.plan(s, 0.3))
                over = [y for t, (_, y, _) in zip(shapes, pieces) if t is not shape and t.contains(q)]
                beyond.append(max(over) if over else None)
            side = "front" if f.o[1] < -0.8 and max(a[1], c[1]) < 0.6 else "right" if f.o[0] > 0.7 else "left" if f.o[0] < -0.7 else "back"
            s0 = 0.0
            for k in range(1, len(S) + 1):
                if k < len(S) and beyond[k] == beyond[k - 1]:
                    continue
                s1 = f.L if k == len(S) else (S[k - 1] + S[k]) / 2
                next_to = beyond[k - 1]
                if next_to is None or next_to < h - 0.12:
                    outer = next_to is None and not whole.contains(shapely.Point(f.plan((s0 + s1) / 2, 0.3)))
                    look = (sides or {}).get(side, wall)
                    foot = floor + min(0.0, f.lowest(s0, s1)) if outer else (next_to or 0.0) - 0.05
                    if outer and side in skip and side != "front":
                        p.skins.append((f, s0, s1, foot, h, rim, look, coping))
                    if not (outer and side in skip):
                        if back and side == "back" and outer and h - max(f.low((s0 + s1) / 2), 0) > 3 and s1 - s0 > 2.5:
                            f.win(s0, s1, 0.0, h, max(1, int(round(h / 4.2))), max(1, int(round((s1 - s0) / 3.2))), back, **look)
                            f.wall(s0, s1, foot, 0.0, **look)
                            f.wall(s0, s1, h, h + rim, **look)
                        else:
                            f.wall(s0, s1, foot, h + rim, **look)
                    u0, u1 = inner[i] + (inner[j] - inner[i]) * s0 / f.L, inner[i] + (inner[j] - inner[i]) * s1 / f.L
                    w0, w1 = np.asarray(f.plan(s0)), np.asarray(f.plan(s1))
                    if not (outer and side == "front" and side in skip):
                        quads(p.b, [[up(u1, h), up(u0, h), up(u0, h + rim), up(u1, h + rim)]], **(tone(look, 0.95) | {"ao": 0.75}))
                        quads(p.b, [[up(w0, h + rim), up(w1, h + rim), up(u1, h + rim), up(u0, h + rim)]], **coping)
                s0 = s1
    for u, v, w, d, y, top in row["things"] if things else ():
        if not any(s.contains(shapely.Point(u, v)) for s in shapes):
            continue
        tall = top - y
        if tall > 1.0 and min(w, d) < 1.35 and max(w, d) < 2.6:
            look = flue or tone(wall, 0.92)
            p.b.box(up((u, v), y + tall / 2), (w, tall, d), skip=("-y",), **look)
            p.b.box(up((u, v), top + 0.05), (w + 0.12, 0.12, d + 0.12), **tone(look, 1.15))
        elif w * d > 8 and tall > 1.9:
            house(p.b, [(u - w / 2, v - d / 2), (u + w / 2, v - d / 2), (u + w / 2, v + d / 2), (u - w / 2, v + d / 2)], y, top, wall, grey)
        else:
            unit(p, u, v, w, d, y, top)
    return pieces


def rear(w=1.0, h=1.9, **kw):
    """Pattern for the backs of houses: few and plain windows."""
    return dict(bay=3.2, storey=4.2, w=w, h=h, recess=0.14, mull=(0, h / 2), bar=0.05, frame=(172, 168, 158), use=FLATS, blinds=0.5, lift=0.15) | kw


def side_windows(f, s0, s1, floors, n, w, h, wall, frame=(200, 198, 190), sill=PALE, use=FLATS, foot=-2.0, top=None, head=None, depth=0.16):
    """A long side wall with rows of single windows; floors: height of each row's sills."""
    holes = [q for y in floors for q in spots(n, w, s0, s1, y, y + h)]
    opened(f, holes, foot, top, depth, s0=s0, s1=s1, **wall)
    hung(f, holes, -depth, frame, use=use)
    sills(f, holes, sill)
    if head:
        lintels(f, holes, head)
    return holes
