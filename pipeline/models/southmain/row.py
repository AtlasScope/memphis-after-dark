"""Walls, roofs and rear sides that all houses of the row share, from their measured pieces in row.json."""
import numpy as np
import shapely

from southmain.kit import CORRUGATED, FLATS, Face, PALE, box, brick, ccw, grow, house, hung, lid, lintels, matte, opened, poly, quads, rect, sills, spots, tone, unit, up  # noqa: F401
from southmain.site import ROW, landmark


def front(id, group="row"):
    """Registers the recipe of one house."""
    return landmark(id, group)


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
