"""Big River Crossing: the path beside the trains, from the gate on the bluff to the meadows of Arkansas."""
import numpy as np

from . import lines as L
from .kit import *
from .roads import *
from .site import *

A3, T3 = np.array(L.AXIS, float), np.array(L.SIDE, float)
H = L.S["harahan"]
HU = [p["u"] for p in H["panel_points"]]
W = L.LANDING
PALE = (0.43, 0.41, 0.356, 0.0)  # new concrete of the path, from the 2025 aerial photo; nobody drives here
# Fences beside the path on the bluff: metres along and across, from lidar points of 2017. Between them the gate stands
# where the low railing meets the tall fence; a photo of the entrance, whose camera was solved on the portal, agrees.
GATE = 33.5
SOUTH_FENCE = [(8, 54.3), (15, 53.9), (20, 53.4), (23, 52.3), (26, 51.3), (29, 50.0), (32, 49.1), (35, 48.1), (38, 47.2), (41, 46.4), (45, 46.0), (48, 45.8)]
NORTH_FENCE = [(34, 52.0), (35, 51.5), (38, 50.65), (41, 49.85), (44, 49.35), (48, 49.05)]
NORTH_RAIL = [(-40, 74.4), (-31, 71.1), (-22, 67.8), (-16, 65.7), (-10, 63.4), (-4, 61.6), (0, 60.6), (8, 59.8), (14, 59.4), (20, 58.4), (23, 57.4), (26, 56.2), (29, 54.9), (32, 53.3), (33.6, 52.5)]
LEAN = 41.0  # from here to the end of the trusses the fence leans over the path
# Bays where the floor reaches out to the railing of the old wagon road: metres along the bridge, from the points of two
# lidar surveys. The border of Tennessee and Arkansas (OpenStreetMap) crosses the third one.
BAYS = ((172.5, 181.4), (271.6, 280.6), (345.7, 348.65), (534.9, 538.2))
REACH = 1.07
STATE_LINE = 347.9


def ribbon(q, k, mat, paint, stretch=1.0, lift=0.0, under=None, start=0.0):
    """A surface along a loft, with the numbers across it that planks and pavement are drawn from."""
    s = L.along(k) * stretch + start
    r, l = k[:, 1], k[:, 2]
    w = np.linalg.norm((r - l) * [1, 0, 1], axis=1)
    uv = np.stack([np.stack([-w / 2, s, w, 0 * s], 1), np.stack([w / 2, s, 0 * s, w], 1)], 1)
    q.grid(np.stack([l, r], 1) + UP * lift, uv, mat, paint)
    if under:
        q.grid(np.stack([r, l], 1) + UP * (lift - 0.05), uv[:, ::-1], PAINTED, under)


def fence(site, p, height, foot=0.06, period=1.22, cls=BRACE, rail=False, lit=False):
    """Bar grating between flat posts along points (n, 3) on the ground. lit: the strip of light runs along it."""
    p = np.asarray(p, float)
    n = L.right_of(L.directions(p))[:-1]
    m = foot + height / 2
    site.steel.bars(p[:-1] + UP * m, p[1:] + UP * m, n, 0.04, height, shape=SCREEN, pat=(GRATING,) * 3, period=period, paint="galvanised", cls=cls, group=FENCE if lit else DARK, show=L.h_show(p[:-1], p[1:]))
    if rail:
        site.steel.bars(p[:-1] + UP * (foot + height), p[1:] + UP * (foot + height), UP, 0.05, 0.13, paint="galvanised", cls=MINOR)


def between(k, a, b, step):
    """The part of a loft from a to b metres along the bridges."""
    u, _ = L.to_uv(k[:, 0])
    at = np.linspace(a, b, max(2, int(np.ceil((b - a) / step)) + 1))
    return np.stack([np.interp(at, u, x) for x in k.reshape(len(k), -1).T], 1).reshape(-1, 3, 3)


def divided(p, rest):
    """Cuts a line into two, `rest` metres before its end."""
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
    at = s[-1] - rest
    c = np.array([[np.interp(at, s, p[:, i]) for i in range(3)]])
    return np.concatenate([p[s < at - 0.05], c]), np.concatenate([c, p[s > at + 0.05]])


def on_path(points, k):
    """Places on the bluff (along, across) at the height of the path beside them."""
    p = np.array(points, float)
    u, _ = L.to_uv(k[:, 0])
    return L.uv(p[:, 0], p[:, 1], np.interp(p[:, 0], u, k[:, 0, 1]))


def portal(site, o, right, ahead, half):
    """The gate at each end: two posts, slanting struts, a lintel with the name, and leaves that stand open by day.
    Proportions from two photographs, scaled by the fence, which lidar measures. `ahead` points onto the bridge."""
    s = site.steel
    for e in (-half, half):
        s.bars([o + right * e], [o + right * e + UP * 2.95], right, 0.2, 0.2, paint="galvanised", cls=MINOR)
        s.bars([o + right * e + UP * 2.9], [o + right * e * 0.58 + UP * 3.62], ahead, 0.12, 0.14, paint="galvanised", cls=MINOR)
    a, b = o - right * half * 0.6 + UP * 3.62, o + right * half * 0.6 + UP * 3.62
    s.bars([a], [b], ahead, 0.12, 0.15, paint="galvanised", cls=MINOR)
    for n in (1, -1):  # both faces read from left to right
        x = right * -n
        face = ahead * n
        z = (o + UP * 3.62) + face * 0.075
        w = half * 1.18
        site.signs.append(["crossing_name", (z - x * w / 2 - UP * 0.075).tolist(), (x * w).tolist(), [0, 0.15, 0]])
        z = z + face * 0.03
        site.signs.append(["crossing_diamond", (z - x * 0.3 - UP * 0.3).tolist(), (x * 0.6).tolist(), [0, 0.6, 0]])
    for e, name in ((-1, "crossing_share"), (1, "crossing_hours")):
        hinge = o + right * e * (half + 0.12)
        out = unit(-ahead * 0.96 + right * e * 0.28)
        s.bars([hinge + UP * 1.5 + out * 0.05], [hinge + UP * 1.5 + out * 1.6], right, 0.05, 2.7, shape=SCREEN, pat=(GRATING,) * 3, period=1.5, paint="galvanised", cls=MINOR)
        for y in (0.15, 2.85):
            s.bars([hinge + UP * y], [hinge + UP * y + out * 1.62], UP, 0.09, 0.12, paint="galvanised", cls=MINOR)
        for d in (0.05, 1.6):
            s.bars([hinge + out * d + UP * 0.12], [hinge + out * d + UP * 2.88], right, 0.09, 0.12, paint="galvanised", cls=MINOR)
        n = -right * e  # the lettering faces the path; its long side is at the hinge
        x = np.cross(UP, n)
        c = hinge + out * 0.12 + n * 0.06 + UP * 0.72
        w = out * 0.8
        corner = c if np.dot(x, out) > 0 else c + w
        site.signs.append([name, corner.tolist(), (w if np.dot(x, out) > 0 else -w).tolist(), [0, 1.6, 0]])


def crossing(site):
    site.paints.add("path_concrete", [178, 172, 160], rough=0.92)
    site.paints.add("old_slab", [154, 154, 145], rough=0.95)
    site.paints.add("roof_white", [177, 185, 193], rough=0.45, metal=0.3, rust=0.03)
    site.paints.add("roof_blue", [149, 162, 176], rough=0.45, metal=0.3, rust=0.03)
    site.paints.add("lamp_white", [206, 206, 202], rough=0.5, rust=0.02)
    site.paints.add("bench", [54, 53, 54], rough=0.7, rust=0.05)
    pale = site.layouts.row(site.layouts.add([], PALE[:4], (C, 0, 3.7, 0)), np.zeros((0, 8)), 0)
    bluff(site, pale)
    deck_(site)
    canopy(site)
    landing(site, pale)
    mast(site)


def bluff(site, pale):
    """A concrete path on the ground, a tall fence toward the tracks, a low railing toward the river, the gate."""
    k = L.resample(L.bluff_path(), 2.0)
    ribbon(site.solid, k, ROAD, pale, 2.5)
    fence(site, on_path(SOUTH_FENCE, k), 2.5)
    fence(site, on_path(NORTH_FENCE, k), 2.5)
    p = on_path(NORTH_RAIL, k)
    for i, (x, _, z) in enumerate(p):  # the railing goes on along the path as it falls toward the street
        if NORTH_RAIL[i][0] < 0:
            p[i, 1] = 33.4 + NORTH_RAIL[i][0] * 0.043
    fence(site, p, 1.15, rail=True)
    u, _ = L.to_uv(k[:, 0])
    i = int(np.argmin(np.abs(u - GATE)))
    f = L.directions(k[:, 0])[i]
    r = L.right_of(f[None])[0]
    o = k[i, 0]
    portal(site, o, r, f, 1.7)
    # Short pieces of fence close the gaps beside the gate
    for e, post in ((-1, on_path([(32.6, 48.95)], k)[0]), (1, on_path([(34.0, 52.0)], k)[0])):
        a = o + r * e * 1.75 + f * 0.1
        site.steel.bars([a + UP * 1.31], [post + UP * 1.31], f, 0.04, 2.5, shape=SCREEN, pat=(GRATING,) * 3, period=1.2, paint="galvanised", cls=MINOR)
        site.steel.bars([post], [post + UP * 2.95], f, 0.14, 0.14, paint="frame", cls=MINOR)


def strip(site, p):
    """The line of light on the outside of the railing."""
    p = np.asarray(p, float) + UP * 0.6
    g = L.h_show(p, p)[:, 0]
    show = np.stack([g[:-1], 0 * g[1:], g[1:], 0 * g[1:]], 1)
    site.steel.bars(p[:-1], p[1:], L.right_of(L.directions(p))[:-1], 0.05, 0.07, shape=ROUND, pat=(LEDS,) * 3, period=0.3, paint="galvanised", cls=MAIN, group=STRIP, show=show)


def river_side(site, k, ends):
    """Railing and line of light toward the river: grating between flat posts four feet apart, a broad flat rail on top.
    Both lead round the bays. ends: where straight stretches and bays begin, in turn."""
    for i, (a, b) in enumerate(zip(ends[:-1], ends[1:])):
        z = between(k, a, b, 6.1)
        e, o = z[:, 1], unit((z[:, 1] - z[:, 2]) * [1, 0, 1])
        if i % 2 == 0:
            under = np.clip((L.to_uv(e)[0] - 700) / 31, 0, 1)[:, None]  # 1 below the canopy
            fence(site, e + o * (0.11 * under - 0.05), 1.08, rail=True, lit=True)
            z = between(k, a + 0.12 * (i > 0), b - 0.12 * (b < ends[-1]), 12.0)
            strip(site, z[:, 1] + unit((z[:, 1] - z[:, 2]) * [1, 0, 1]) * 0.2)
            continue
        f = unit(e[-1] - e[0])

        def around(near, far, beside):
            """The three sides of a line round the bay, so far outside its floor."""
            q = [e[0] + o[0] * near - f * beside, e[0] + o[0] * (REACH + far) - f * beside, e[-1] + o[-1] * (REACH + far) + f * beside, e[-1] + o[-1] * near + f * beside]
            return [np.array(x) for x in zip(q[:-1], q[1:])]

        for x in around(-0.05, -0.05, 0.0):
            fence(site, x, 1.08, rail=True, lit=True)
            site.steel.bars(x - UP * 0.08, x + UP * 1.12, f, 0.12, 0.12, paint="galvanised", cls=MINOR)
        for x in around(0.0, 0.0, 0.0):
            site.steel.bars(x[:1] - UP * 0.1, x[1:] - UP * 0.1, np.cross(unit(x[1] - x[0]), UP), 0.05, 0.2, paint="galvanised", cls=BRACE)
        for x in around(0.2, 0.08, 0.12):
            strip(site, x)
        if a < STATE_LINE < b:
            c = between(k, STATE_LINE, STATE_LINE + 0.1, 1.0)[0, 1] + o[0] * (REACH - 0.085)
            site.signs.append(["state_line", (c + A3 * 0.17 + UP * 0.05).tolist(), (A3 * -0.34).tolist(), [0, 1.08, 0]])
            c = e[-1] + o[-1] * REACH * 0.45 - A3 * 0.035 + UP * 0.64
            site.signs.append(["love_locks", (c - T3 * 0.14).tolist(), (T3 * 0.28).tolist(), [0, 0.28, 0]])


def deck_(site):
    """Punched aluminium planks on the brackets of the old wagon road, between a railing and a fence of bar grating that
    leans over the path where trains pass at the same height."""
    s, q = site.steel, site.solid
    k = L.crossing()
    fine = L.resample(k, 6.1)
    c, r, l = fine[:, 0], fine[:, 1], fine[:, 2]  # right is upstream, away from the trains
    out = unit((r - l) * [1, 0, 1])
    u, _ = L.to_uv(c)
    ends, y = [u[0], *(x for bay in BAYS for x in bay), 900.0, u[-1]], 0.0
    for i, (a, b) in enumerate(zip(ends[:-1], ends[1:])):
        z = between(k, a, b, 6.1)
        if i in (1, 3, 5, 7):
            z[:, 1] += out[0] * REACH
        ribbon(q, z, PLANKS, "aluminium", under="aluminium", start=y % 2.4384)  # the seams go on at the same pace
        y += L.along(z)[-1]
    for o in (-1.2, -0.4, 0.4, 1.2):
        p = c + out * o - UP * 0.18
        s.bars(p[:-1], p[1:], out[:-1], 0.13, 0.2, shape=IBEAM, paint="galvanised", cls=MINOR)
    for e, sign in ((r, 1), (l, -1)):
        p = e + out * sign * 0.02 - UP * 0.1
        s.bars(p[:-1], p[1:], out[:-1], 0.05, 0.2, paint="galvanised", cls=BRACE)
    river_side(site, k, [u[0], *(x for bay in BAYS for x in bay), u[-1]])
    # Fence toward the tracks
    p = l - out * 0.06
    fence(site, p, 2.42)
    m = (u > LEAN) & (u < 701)
    a, b = p[m] + UP * 2.52, p[m] + out[m] * 0.72 + UP * 3.3
    mid = (a + b) / 2
    lean = unit(np.cross(b[0] - a[0], mid[1] - mid[0]))
    s.bars(mid[:-1], mid[1:], lean, 0.04, 1.06, shape=SCREEN, pat=(GRATING,) * 3, period=1.22, paint="galvanised", cls=BRACE)
    # The end of the boardwalk
    e = fine[-1]
    fence(site, np.array([e[2] - out[-1] * 0.0, e[1]]) + A3 * 0.05, 1.08, rail=True)
    # Luminaires on arms that reach from the truss over the fence at the panel points
    for u0 in HU:
        if not 49 < u0 < 700:
            continue
        w = L.uv(u0, 46.4, 39.35)
        s.bars([w - T3 * 1.5], [w - T3 * 0.1], A3, 0.09, 0.09, paint="lamp_head", cls=FINE)
        s.bars([w - T3 * 0.1], [w + T3 * 0.6], A3, 0.3, 0.09, paint="lamp_head", cls=FINE)
        site.light("path", w + T3 * 0.25 - UP * 0.08)
        site.lamps.append([*(w + T3 * 0.25 - UP * 0.08), 150.0, 34.0])


def canopy(site):
    """A flat-topped roof of corrugated sheet on close steel frames, all along the trestle."""
    s, q = site.steel, site.solid
    ridge = np.array(L.WALK["canopy"]["ridge_points"], float)
    cu, cv = L.to_uv(ridge)
    n = int((cu[-1] - cu[0]) / 12)
    at = np.linspace(cu[0], cu[-1], n + 1)
    top = lambda a: L.uv(a, np.interp(a, cu, cv), np.interp(a, cu, ridge[:, 1]))
    pc = top(at)
    rt = L.right_of(L.directions(pc))
    prof = np.array(L.WALK["canopy"]["profile_across_m"], float)
    q.sweep(pc, rt, prof, ROOF, "canopy")
    q.sweep(pc, rt, prof - [0, 0.03], ROOF, "canopy", flip=True)
    f = np.linspace(at[0], at[-1], int((at[-1] - at[0]) / 2.44) + 1)
    fc = top(f)
    fr = np.stack([np.interp(f, at, rt[:, i]) for i in range(3)], 1)
    k = L.crossing()
    ku, _ = L.to_uv(k[:, 0])
    floor = np.interp(f, ku, k[:, 0, 1]) - fc[:, 1]
    at_ = lambda x, y: fc + fr * x + UP * np.broadcast_to(y, len(f))[:, None]
    pts = [at_(-1.72, floor), at_(-1.72, -0.60), at_(-1.02, -0.13), at_(1.02, -0.13), at_(1.72, -0.60), at_(1.72, floor)]
    for a, b in zip(pts[:-1], pts[1:]):
        s.bars(a, b, A3, 0.1, 0.16, shape=IBEAM, paint="frame", cls=MINOR)
    for x, z in ((-1.5, -0.42), (-0.6, -0.06), (0.6, -0.06), (1.5, -0.42)):
        e = pc + rt * x + UP * z
        s.bars(e[:-1], e[1:], UP, 0.1, 0.06, paint="frame", cls=FINE)
    e = pc + rt * 1.72 - UP * 1.55  # a pipe along the open side
    s.bars(e[:-1], e[1:], UP, 0.05, 0.05, shape=ROUND, paint="galvanised", cls=FINE)
    for i in range(2, len(f), 5):
        g = fc[i] - UP * 0.25
        site.light("path", g)
        site.lamps.append([*g, 200.0, fc[i, 1] + floor[i]])


def slab(site, z, paint):
    """An old concrete deck between edge beams, on square posts."""
    q = site.solid
    z = L.resample(z, 3.0)
    s = L.along(z)
    r, l = z[:, 1], z[:, 2]
    o = unit((r - l) * [1, 0, 1])
    w = np.linalg.norm(r - l, axis=1)
    ring_ = [l, r, r - UP * 0.95, r - o * 0.45 - UP * 0.95, r - o * 0.45 - UP * 0.4, l + o * 0.45 - UP * 0.4, l + o * 0.45 - UP * 0.95, l - UP * 0.95, l]
    for i, (a, b) in enumerate(zip(ring_[:-1], ring_[1:])):
        d = np.linalg.norm(b - a, axis=1)
        q.grid(np.stack([a, b], 1), np.stack([np.stack([s, 0 * s], 1), np.stack([s, d], 1)], 1), CONCRETE, paint if i == 0 else "old_slab" if i in (1, 7) else "deck_under")
    return z, o


def posts(site, z, o, keep_off):
    q = site.solid
    s = L.along(z)
    at = np.arange(3.0, s[-1] - 1, 9.0)
    p = L.resample(z, at=at)
    f = L.directions(z[:, 0])
    f = np.stack([np.interp(at, s, f[:, i]) for i in range(3)], 1)
    for row, d in zip(p, f):
        side = unit((row[1] - row[2]) * [1, 0, 1])
        for e in (row[1] - side * 0.6, row[2] + side * 0.6):
            if len(keep_off) and np.min(np.hypot(*(keep_off - e[[0, 2]]).T)) < 2.2:
                continue
            g = sample_ground(site.ground, e[0], e[2])
            if row[0][1] - 1.7 < g + 0.3:
                continue
            block(q, e[0], e[2], g - 0.6, row[0][1] - 1.6, 0.45, 0.45, "old_slab", ax=(d[0], d[2]), bottom=False)
            block(q, e[0], e[2], row[0][1] - 1.6, row[0][1] - 0.9, 0.45, 0.45, "old_slab", ax=(d[0], d[2]), a1=0.8, b1=0.5, bottom=False)


def parapet(site, p):
    """Posts and two rails of 1917."""
    q = site.solid
    p = np.asarray(p, float)
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
    n = max(1, int(round(s[-1] / 2.4)))
    e = np.stack([np.interp(np.linspace(0, s[-1], n + 1), s, p[:, i]) for i in range(3)], 1)
    f = L.directions(e) if n > 1 else np.repeat(unit(e[1:] - e[:1]), 2, 0)
    for c, d in zip(e, f):
        block(q, c[0], c[2], c[1], c[1] + 1.08, 0.19, 0.19, "old_slab", ax=(d[0], d[2]), bottom=False)
    for a, b in zip(e[:-1], e[1:]):
        d = unit(b - a)
        side = np.cross(d, UP)
        for y in (0.40, 0.88):
            q.box((a + b) / 2 + UP * y, d * (np.linalg.norm(b - a) / 2 - 0.15), UP * 0.11, side * 0.09, CONCRETE, "old_slab")


def dome(q, c, r, paint, n=12, m=4):
    t = np.linspace(0, np.pi / 2, m + 1)
    p = np.linspace(0, 2 * np.pi, n + 1)
    g = np.array([[[np.cos(a) * np.cos(b), np.sin(a), np.cos(a) * np.sin(b)] for b in p] for a in t])
    i = np.arange((m + 1) * (n + 1)).reshape(m + 1, n + 1)
    a, b, d, e = i[:-1, :-1], i[1:, :-1], i[:-1, 1:], i[1:, 1:]
    q.raw(c + g.reshape(-1, 3) * r, g.reshape(-1, 3), np.zeros((g.size // 3, 2)), np.stack([a, b, d, b, e, d], -1), CONCRETE, paint)


def roof(site, corners, paint, foot):
    """A sheet roof over any outline with at most one inner corner, on posts."""
    q, s = site.solid, site.steel
    p = np.array(corners, float)
    n = len(p)
    if np.sum(np.cross(np.roll(p, -1, 0) - p[0], np.roll(p, -2, 0) - p[0])[:, 1]) < 0:
        p = p[::-1]  # counter-clockwise seen from above
    turn = [np.cross(p[i] - p[i - 1], p[(i + 1) % n] - p[i])[1] for i in range(n)]
    p = np.roll(p, -int(np.argmin(turn)), 0)  # a fan from the inner corner covers it all
    edge = max((p[(i + 1) % n] - p[i] for i in range(n)), key=np.linalg.norm)
    x = unit(edge * [1, 0, 1])
    y = np.cross(UP, x)
    uv = np.stack([(p - p[0]) @ x, (p - p[0]) @ y], 1)
    uv -= uv.min(0)
    fan = [[0, i, i + 1] for i in range(1, n - 1)]
    nrm = unit(sum(np.cross(p[b] - p[a], p[c] - p[a]) for a, b, c in fan))
    q.raw(p, nrm, uv, fan, ROOF, paint)
    q.raw(p - UP * 0.12, -nrm, uv, [f[::-1] for f in fan], ROOF, paint)
    c = p.mean(0)
    for i in range(n):
        a, b = p[i], p[(i + 1) % n]
        s.bars([a - UP * 0.1], [b - UP * 0.1], UP, 0.24, 0.1, paint=paint, cls=BRACE)
        o = a + (c - a) * 0.12
        s.bars([[o[0], foot, o[2]]], [o - UP * 0.15], A3, 0.16, 0.16, paint="frame", cls=MINOR)
        s.bars([o - UP * 0.25], [c - UP * 0.25], UP, 0.2, 0.1, shape=IBEAM, paint="frame", cls=FINE)


def landing(site, pale):
    """The boardwalk turns south, passes below both railways and joins the wagon ramp of 1917, which ends at a gate; from
    there a path loops down to the ground."""
    s, q = site.steel, site.solid
    D = L.landing()
    y0 = W["gate"]["position"][1]
    off = [t[::2] for t in H["approaches"]["west"]["pedestals"]["top_centres"]]
    off += [(p["X"], p["Z"]) for b in L.S["frisco"]["viaduct_2017"]["bents"] for p in b["parts"] if p["type"] == "cylinder"]
    made = {k: slab(site, z, "path_concrete" if k.endswith(("turn", "arm")) and "old" not in k else "old_slab") for k, z in D.items()}
    for z, o in made.values():
        posts(site, z, o, np.array(off))
    end_face(q, made["crossing_landing_ramp"][0], -1, 0.95, "old_slab", 1)
    end_face(q, made["crossing_landing_old_arm"][0], -1, 0.95, "old_slab", 1)
    # The path across the old slab, and down the bank
    k = L.landing_path()
    _, v = L.to_uv(k[:, 0])
    ribbon(q, L.resample(k[v < 33], 2.0), ROAD, pale, 2.5)
    ribbon(q, L.resample(L.loop_path(), 2.0), ROAD, pale, 2.5, 0.02)
    # Low fences of louvres on both edges, tall ones near the gate, the railing of 1917 outside them
    gate = np.array(W["gate"]["position"], float)
    for e in W["fences"]["lines"]:
        p = np.array(e, float)
        c = p + unit((k[np.argmin(np.hypot(*(k[:, 0] - p[:, None]).T[[0, 2]]), 0), 0] - p) * [1, 0, 1]) * 0.45
        low, tall = divided(c, 12.0)
        fence(site, low, 1.2, rail=True)
        fence(site, tall, 2.6)
        parapet(site, p + (p - c) * -0.35)
    for name in ("turn", "arm"):
        z, o = made["crossing_landing_" + name]
        for e, sign in ((1, -1), (2, 1)):
            fence(site, z[:, e] + o * sign * 0.2, 1.2, rail=True)
    z, o = made["crossing_landing_old_arm"]
    for e, sign in ((1, -1), (2, 1)):
        parapet(site, z[1:, e] + o[1:] * sign * 0.2)
    fence(site, np.array([z[1, 2], z[1, 1]]), 1.2, rail=True)  # nobody goes there any more
    ahead = -np.array(W["gate"]["heading_app"], float)
    right = L.right_of(ahead[None])[0]
    portal(site, gate, right, ahead, 1.7)
    ends = [np.array(e[-1], float) for e in W["fences"]["lines"]]
    for sign in (-1, 1):
        a = gate + right * sign * 1.75
        b = min(ends, key=lambda x: np.linalg.norm(x - (gate + right * sign * 6)))
        fence(site, np.array([a, [b[0], a[1], b[2]]]), 2.5)
    s.bars([gate + ahead * 0.6], [gate + ahead * 0.6 + UP * 1.05], ahead, 0.13, 0.13, shape=ROUND, paint="frame", cls=FINE)
    # Rules on a red and white board outside
    o = gate - ahead * 2.6 - right * 2.6
    g = sample_ground(site.ground, o[0], o[2])
    s.bars([[o[0], g - 0.2, o[2]]], [[o[0], g + 2.45, o[2]]], ahead, 0.06, 0.06, paint="bench", cls=FINE)
    site.signs.append(["crossing_rules", (np.array([o[0], g + 1.62, o[2]]) - ahead * 0.05 - right * -0.31).tolist(), (right * -0.62).tolist(), [0, 0.8, 0]])
    for r_ in W["roofs"]:
        roof(site, r_["corners"], "roof_blue" if "south of the" in r_["name"] and "viaduct" in r_["name"] else "roof_white", y0)
    for x, z in W["domes"]["points"]:
        dome(q, np.array([x, y0, z]), W["domes"]["radius_m"], "old_slab")
    near = lambda x, z: L.directions(k[:, 0])[int(np.argmin(np.hypot(k[:, 0, 0] - x, k[:, 0, 2] - z)))]
    for x, z in W["benches"]["points"]:
        f, c = near(x, z), np.array([x, y0, z])
        s.bars([c - f * 0.75 + UP * 0.42], [c + f * 0.75 + UP * 0.42], UP, 0.07, 0.6, paint="bench", cls=MINOR)
        s.bars([c - f * 0.55, c + f * 0.55], [c - f * 0.55 + UP * 0.4, c + f * 0.55 + UP * 0.4], f, 0.08, 0.5, paint="bench", cls=FINE)
    whole = np.concatenate([k[:, 0], L.loop_path()[:, 0]])
    for x, z, y in W["lamps"]["points"]:
        c = np.array([x, y, z], float)
        t = unit((whole[int(np.argmin(np.hypot(whole[:, 0] - x, whole[:, 2] - z)))] - c) * [1, 0, 1])
        s.bars([c], [c + UP * 4.6], t, 0.12, 0.12, shape=ROUND, paint="lamp_white", cls=MINOR)
        s.bars([c + UP * 4.6 - t * 0.05], [c + UP * 4.6 + t * 0.85], UP, 0.07, 0.24, paint="lamp_white", cls=MINOR)
        g = c + UP * 4.54 + t * 0.6
        site.light("path", g)
        site.lamps.append([*g, 900.0, y])
    racks(site, gate, ahead, right, y0)
    billboard(site)


def racks(site, gate, ahead, right, y0):
    """Two racks for bicycles, each a pipe bent in waves."""
    for i in (0, 1):
        o = gate + ahead * (3.0 + 2.6 * i) + right * 4.2
        o[1] = y0
        t = np.linspace(0, 1, 25)
        p = o + ahead * (t[:, None] * 1.9) + UP * (0.45 + 0.4 * np.cos(t * 6 * np.pi))[:, None]
        site.steel.path(p, right, 0.05, 0.05, shape=ROUND, paint="galvanised", cls=CLOSE)


def billboard(site):
    """The two-sided board beside Interstate 55. Its pictures are made up; no real advertisement is shown."""
    b = W["billboard"]
    s = site.steel
    c = np.array([b["centre"][0], 0, b["centre"][1]], float)
    f = unit(np.array(b["long_axis_app"], float))
    n = np.cross(f, UP)
    lo, hi = b["panel_Y"]
    half, gap = b["length_m"] / 2, b["faces_apart_m"] / 2
    g = sample_ground(site.ground, c[0], c[2])
    for t in (-0.72, -0.24, 0.24, 0.72):
        s.bars([c + f * half * t + UP * (g - 0.5)], [c + f * half * t + UP * (hi - 0.4)], f, 0.42, 0.42, shape=ROUND, paint="mast_white" if "mast_white" in site.paints.names else "frame", cls=MAIN)
        for y in (lo + 0.3, hi - 0.5):
            s.bars([c + f * half * t - n * gap + UP * y], [c + f * half * t + n * gap + UP * y], UP, 0.2, 0.2, shape=IBEAM, paint="frame", cls=MINOR)
    for side, name in ((1, "board_evening"), (-1, "board_river")):
        o = c + n * side * gap
        x = np.cross(UP, n * side)
        site.solid.box(o + UP * (lo + hi) / 2, f * half, UP * (hi - lo) / 2, n * 0.12 * np.sign(np.dot(np.cross(f, UP), n)), PAINTED, "frame")
        site.signs.append([name, (o + n * side * 0.16 - x * half + UP * lo).tolist(), (x * 2 * half).tolist(), [0, hi - lo, 0]])
        w = o + n * side * 0.75 + UP * (lo - 0.25)  # catwalk for the people who change the picture
        s.bars([w - f * half], [w + f * half], UP, 0.05, 0.8, shape=SCREEN, pat=(GRATE,) * 3, period=0.12, paint="galvanised", cls=MINOR)
        for t in np.linspace(-0.8, 0.8, 4):
            a = o + f * half * t + UP * (lo - 0.2)
            z = a + n * side * 1.9
            s.bars([a], [z], UP, 0.06, 0.06, paint="frame", cls=FINE)


def mast(site):
    """The mast in West Memphis whose red light hangs over the west end of the bridge at night."""
    m = H["background"]["west_memphis_mast"]
    o = np.array([m["X"], 0, m["Z"]])
    y = np.linspace(m["base_Y"], m["top_Y"], 8)
    for i in range(7):
        site.steel.bars([o + UP * y[i]], [o + UP * y[i + 1]], T3, 1.5, 1.5, shape=OPEN, pat=(ZIGZAG,) * 3, period=1.5, paint="mast_red" if i % 2 == 0 else "mast_white", cls=MAIN)
    for y0 in m["red_lights_Y"]:
        site.light("beacon", o + UP * y0)
