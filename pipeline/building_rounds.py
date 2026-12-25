"""Round and many-sided buildings: domes, tent roofs, drums and round towers.

The cut along a building's own directions leaves these as a staircase of boxes. Here every raised piece of a building is
compared with a disc of the same size. Where the two agree, its roof is measured in rings around the middle and laid down
as wedges, which the tile format knows as tilted parts.
"""
import cv2
import numpy as np
import shapely

import building_parts as bp

ROUND = 24  # sides of something that is really round
STEEP = 1.2  # a wedge cannot be steeper in the tile format
TURN = np.pi / 36


def _sides(u, v, n, turn):
    """Distance from the middle, measured square to the nearest side of a figure with n equal sides."""
    if n >= ROUND:
        return np.hypot(u, v)
    step = 2 * np.pi / n
    a = np.arctan2(v, u) - turn
    return np.hypot(u, v) * np.cos((a + step / 2) % step - step / 2)


def _turns(n):
    return [0.0] if n >= ROUND else np.arange(0, 2 * np.pi / n - 1e-6, TURN)


def _section(s, z, knots):
    """Heights at the knots that bring straight lines between them closest to the cells, and the mean miss."""
    w = np.ones(len(z))
    a = np.stack([np.interp(s, knots, row) for row in np.eye(len(knots))], 1)
    for _ in range(4):
        h = np.linalg.lstsq(a * w[:, None], z * w, rcond=None)[0]
        w = 1 / np.maximum(np.abs(z - a @ h), 0.08) ** 0.5
    return h, float(np.minimum(np.abs(z - a @ h), 1.0).mean())


def _edge(d, rise, ok, cell, r):
    """Follows a roof outwards, ring by ring, from the disc that was found to its eave."""
    step = max(cell, 1.0)
    ring = lambda x: (d >= x) & (d < x + step)
    at = np.arange(0.35 * r, r - step, step)
    tall = [np.median(rise[ring(x) & ok]) if (ring(x) & ok).any() else np.nan for x in at]
    slope = -np.polyfit(at, tall, 1)[0] if len(at) > 2 and np.isfinite(tall).all() else 0.0
    last, x, flat = None, r - 2 * step, 0
    while x < 1.6 * r:
        q = ring(x)
        on = q & ok
        if on.sum() < 0.8 * q.sum() or on.sum() < 5:
            break
        h, spread = np.median(rise[on]), np.subtract(*np.percentile(rise[on], [80, 20]))
        if h < 2.4 or last is not None and last - h > (1.0 + 1.5 * slope) * step or spread > 1.7 + 0.03 * r:
            break
        flat = flat + 1 if x > r and last is not None and last - h < 0.35 * slope * step else 0
        if flat > 1:
            return x - step  # the roof has ended, a lower one goes on
        last, x = h, x + step
    return x


def find(g, tank=False):
    """
    The round pieces of the building on Grid g: [dict(u, v, r, n, turn, knots, heights, miss, ground)], heights above the
    ground. tank: nothing but a tank or a bin could stand here, so that there is no need to look for sides.
    """
    ok = g.inside.astype(bool) & np.isfinite(g.z) & np.isfinite(g.ground) & (g.cls != 5)
    area = g.cell**2
    least = 76 if g.cell < 0.8 else 200  # in cells of two metres anything small looks round
    if ok.sum() * area < least:
        return []
    ground = float(np.median(g.ground[ok]))
    rise = np.where(ok, g.z - ground, 0.0)
    top = float(np.percentile(rise[ok], 97))
    out = []
    if top < 4 or top > 150:
        return out
    for share in (0.55, 0.8, 0.88):
        n, lab, stat, mid = cv2.connectedComponentsWithStats(((rise > share * top) & ok).astype(np.uint8), connectivity=4)
        for i in range(1, n):
            w, h, size = stat[i][2], stat[i][3], stat[i][4]
            if size * area < least or not 0.75 < w / h < 1.33:
                continue
            u, v, r = g.u0 + (mid[i][0] + 0.5) * g.cell, g.v0 + (mid[i][1] + 0.5) * g.cell, np.sqrt(size * area / np.pi)
            if any(np.hypot(u - q["u"], v - q["v"]) < max(r, q["r"]) for q in out):
                continue
            d, on = np.hypot(g.gu - u, g.gv - v), lab == i
            if ((d < r) & on).sum() / ((d < r) | on).sum() < (0.9 if g.cell < 0.8 else 0.85) or (g.cls[d < r] == 5).mean() > 0.25:
                continue
            q = _shape(g, u, v, r, d, rise, ok, on, share * top, tank)
            if q:
                out.append(dict(q, ground=ground))
    return out


def _thin(x, y, z):
    if len(z) > 9000:
        q = np.linspace(0, len(z) - 1, 9000).astype(int)
        return x[q], y[q], z[q]
    return x, y, z


def _shape(g, u, v, r, d, rise, ok, on, cut, tank=False):
    """Middle, number of sides and section of one round piece, or None when it is something else."""
    fine = g.cell < 0.8
    inside = ok & (d < 0.93 * r)
    if inside.sum() < 16:
        return None
    x, y, z = _thin(g.gu[inside] - u, g.gv[inside] - v, rise[inside])
    s = np.hypot(x, y)
    # The commonest height, and how much of the roof has it.
    order = np.sort(z)
    k = max(int(0.5 * len(z)), 2)
    i = int(np.argmin(order[k - 1 :] - order[: len(z) - k + 1]))
    level, narrow = float(np.median(order[i : i + k])), order[i + k - 1] - order[i]
    centre, rim = np.median(z[s < 0.3 * r]), np.median(z[s > 0.85 * r])
    tower = level > 25 and np.median(rise[ok & (d > r + 3 * g.cell)]) < level - 15 if (ok & (d > r + 3 * g.cell)).sum() > 9 else False
    if narrow < 0.7 or abs(centre - rim) < 0.05 * r or tower:
        # A level roof: the outline decides whether it is round or has six or eight sides. Four sides are left to others.
        near = d < 1.5 * r
        a, b, m = g.gu[near] - u, g.gv[near] - v, on[near]
        best, square = (0.0, ROUND, 0.0, r), 0.0
        for n in (ROUND, 8, 6, 4):
            side = r * (1.0 if n == ROUND else np.sqrt(np.pi / (n * np.tan(np.pi / n))))
            for turn in _turns(n):
                e = _sides(a, b, n, turn) < side
                fit = (e & m).sum() / (e | m).sum() - (0.0 if n in (4, ROUND) else 1.0 if tank or not fine and r < 16 else 0.012 if fine else 0.004)
                if n == 4:
                    square = max(square, fit)
                elif fit > best[0]:
                    best = (fit, n, turn, side)
        miss = float(np.minimum(np.abs(z - level), 1.0).mean())
        if best[0] < (0.9 if fine else 0.87 if best[1] != 6 else 0.93) or square > best[0] - (0.02 if fine else 0.015) or level < cut or miss > 0.35 and not tower:
            return None
        beside = ok & (d > best[3] + 1.2 * g.cell) & (d < best[3] + 1.2 * g.cell + 3)
        if beside.sum() * g.cell**2 > 40 and np.median(rise[beside]) > level - 2:
            return None  # hardly a step
        ring = shapely.LinearRing(outline(dict(u=u, v=v, r=best[3], n=best[1], turn=best[2])))
        if not tank and ring.intersection(g.poly.boundary.buffer(0.8 * g.cell + 0.4)).length > 0.55 * ring.length:
            return None  # the outline of the building has this shape already
        return dict(u=u, v=v, r=float(best[3]), n=best[1], turn=float(best[2]), knots=[], heights=[level], miss=miss)
    if centre < rim:
        return None
    far = _edge(d, rise, ok, g.cell, r)
    inside = ok & (d < far - 0.5 * g.cell)
    x, y, z = _thin(g.gu[inside] - u, g.gv[inside] - v, rise[inside])
    lines = lambda k, r1: np.linspace(0, r1, k + 1)
    miss = lambda x, y, n, turn: _section(_sides(x, y, n, turn), z, lines(3, far))[1]
    best = (miss(x, y, ROUND, 0.0), 0.0, 0.0)
    for size in (0.12 * r, 0.04 * r):
        _, u0, v0 = best
        for du in (-size, 0, size):
            for dv in (-size, 0, size):
                m = miss(x - u0 - du, y - v0 - dv, ROUND, 0.0) if du or dv else 9.0
                if m < best[0] - 0.004:
                    best = (m, u0 + du, v0 + dv)
    x, y, u, v = x - best[1], y - best[2], u + best[1], v + best[2]
    form, square = (best[0], ROUND, 0.0), min(miss(x, y, 4, t) for t in _turns(4))
    bent = _section(np.hypot(x, y), z, lines(1, far))[1] - best[0] > 0.06
    for n in () if tank else (6, 8, 12):
        # In the coarse survey sides hardly show. A tent roof has them, and nearly always eight; a dome has none.
        limit = 0.8 * best[0] - 0.01 if fine or bent or n != 8 else 1.1 * best[0]
        for turn in _turns(n):
            m = miss(x, y, n, turn)
            if m < limit and (m < form[0] or form[1] == ROUND):
                form = (m, n, float(turn))
    if square < form[0]:
        return None  # a hip roof
    if not fine and form[1] < ROUND:
        # Sides run along the building, or corners do, unless the survey says otherwise.
        turn = min((0.0, np.pi / form[1]), key=lambda t: miss(x, y, form[1], t))
        if miss(x, y, form[1], turn) < 1.04 * form[0]:
            form = (form[0], form[1], float(turn))
    s = _sides(x, y, *form[1:])
    r1 = far + 0.3 * max(g.cell, 1.0) if form[1] == ROUND else 0.99 * far + 0.2 * max(g.cell, 1.0)
    # Something level may stand on the middle: a lantern, or the ring of a skylight.
    core, crown = s < 0.4 * r1, None
    h, _ = _section(s[~core], z[~core], lines(2, r1)) if (~core).sum() > 12 else (None, 9)
    if h is not None:
        over = z - np.interp(s, lines(2, r1), h)
        wide = max(0.04 * r1, 0.75 * g.cell)
        edge = [np.median(over[(s >= x0) & (s < x0 + wide)]) if ((s >= x0) & (s < x0 + wide)).any() else 0.0 for x0 in np.arange(0, 0.4 * r1, wide)]
        n_up = int(np.argmin(np.r_[np.array(edge) > 1.0, False]))
        if n_up > 1 and np.median(over[s < n_up * wide]) < 6:  # anything higher is a steeple
            crown = (n_up * wide, float(np.median(over[s < n_up * wide])))
    if crown:
        away = s > crown[0]
        s, z = s[away], z[away]
    tries = [(lines(k, r1), *_section(s, z, lines(k, r1))) for k in (1, 2, 3)]
    knots, h, off = next(t for t in tries if t[2] < min(q[2] for q in tries) + 0.05)
    if off > (0.3 if fine else 0.45) or h[0] - h[-1] < 0.5 or np.any(np.diff(h) > 0.3) or not (fine or tank) and r1 < 10:
        return None
    if len(knots) > 2:
        # A dome: a smooth line through what was measured.
        c = np.polyfit(knots, h, 2)
        knots = r1 * np.array([0, 0.4, 0.72, 1.0])
        h = np.interp(knots, tries[2][0], tries[2][1]) if c[0] > 0 else np.polyval(c, knots)
    return dict(u=u, v=v, r=float(r1), n=form[1], turn=form[2], knots=[float(k) for k in knots], heights=[float(k) for k in h], miss=off, crown=crown)


def outline(q, s=None):
    """Corners of a round piece, or of a ring in it at the distance s from the middle."""
    a = q["turn"] + (np.arange(q["n"]) - 0.5) * 2 * np.pi / q["n"]
    k = (q["r"] if s is None else s) / np.cos(np.pi / q["n"])
    return np.stack([q["u"] + k * np.cos(a), q["v"] + k * np.sin(a)], 1)


def wedges(q):
    """The parts of a round piece: one level part, or a cap and rings of tilted ones."""
    ground, n = q["ground"], q["n"]
    whole = dict(b=0.0, c=0.0, rough=0.0, leaf=0.0, ground=ground, lip=0.0, round=(q["heights"][0] - q["heights"][-1]) / q["r"])
    if not q["knots"]:
        p = shapely.Polygon(outline(q))
        return [dict(whole, poly=p, area=p.area, a=ground + q["heights"][0], h=q["heights"][0])]
    at, h = np.array(q["knots"]), np.array(q["heights"])
    cap = min(0.1 * q["r"], 2.4)
    if q.get("crown"):
        cap = q["crown"][0]
    keep = at > cap + 0.05 * q["r"]
    rim = float(np.interp(cap, at, h))
    at, h = np.r_[cap, at[keep]], np.r_[rim, h[keep]]
    rings = [outline(q, s) for s in at]
    p = shapely.Polygon(rings[0])
    z = rim + q["crown"][1] if q.get("crown") else rim
    out = [dict(whole, poly=p, area=p.area, a=ground + z, h=z)]
    for j in range(len(at) - 1):
        fall = float(np.clip((h[j + 1] - h[j]) / (at[j + 1] - at[j]), -STEEP, STEEP))
        for k in range(n):
            t, m = q["turn"] + k * 2 * np.pi / n, (k + 1) % n
            b, c = fall * np.cos(t), fall * np.sin(t)
            p = shapely.Polygon([rings[j][k], rings[j + 1][k], rings[j + 1][m], rings[j][m]])
            mid = p.centroid
            a = ground + h[j + 1] - fall * at[j + 1] - b * q["u"] - c * q["v"]
            out.append(dict(whole, poly=p, area=p.area, a=a, b=b, c=c, h=a + b * mid.x + c * mid.y - ground))
    return out


def put(g, parts, found):
    """Parts of a building with the round pieces in their place. What is left of the others is measured again."""
    disc = shapely.union_all([shapely.Polygon(outline(q)) for q in found])
    rest = []
    for p in parts:
        left = p["poly"].difference(disc)
        for q in getattr(left, "geoms", [left]):
            if q.geom_type == "Polygon" and q.area > 6 and 2 * q.area / q.length > 1.3:
                rest.append(dict(poly=q, area=q.area))
    use = g.inside.astype(bool) & np.isfinite(g.z) & (g.cls != 5)
    rest = bp.measure(g, rest, np.where(use, g.z, 0.0), use, 2.2) if rest else []
    return [p for q in found for p in wedges(q)] + rest
