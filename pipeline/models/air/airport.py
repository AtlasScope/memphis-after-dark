"""The buildings of Frederick W. Smith International Airport: the sort halls of the FedEx hub, the control tower, the
passenger terminal under its concrete umbrellas, Concourse B with its bridges, and the signs along the taxiways.

    python3 pipeline/models/air/build.py airport      (needs MAD_RAW)

Outlines and heights are measured (lidar of 2017, aerial photograph of June 2025, shadows for the halls built since);
doors, canopies, window patterns and the lettering on the terminal are filled in to look the way such buildings do.
"""
import json

import numpy as np
import shapely
import shapely.ops

from common import GAUGE_ZERO, RAW
from mesh_format import ALWAYS, CLADDING, CONCRETE, CORRUGATED, GLASS, LAMP, MATTE, METAL, OFFICE, CIVIC, PAINT, WAREHOUSE, WITH_LAMPS, WITH_POWER, MeshBuilder, lettering, save_area, save_replaced
from models.air import apron, crossings
from models.arch import Frame, ccw, equipment, flat_roof, grow, up, walls

HUB = np.array([8760.0, -9150.0])
TERMINAL = np.array([7180.0, -11100.0])
WHITE = (226, 224, 216)
CREAM = (214, 207, 190)
GREY = (188, 192, 194)
SLATE = (74, 81, 90)
CHARCOAL = (46, 48, 52)
AMBER = (208, 140, 58)
ORANGE = (255, 98, 0)


def rgb(text, k=1.0):
    return tuple(int(int(text[i:i + 2], 16) * k) for i in (1, 3, 5))


def edges(ring):
    r = ccw(ring)
    return list(zip(r, np.roll(r, -1, 0)))


def quad(b, a, c, y0, y1, out=0.0, y2=None, **kw):
    """An upright rectangle from a to c, moved `out` metres to the outside."""
    d = (c - a) / np.linalg.norm(c - a)
    n = np.array([d[1], -d[0]]) * out
    top = (y1, y1) if y2 is None else (y1, y2)
    p = [up(a + n, y0), up(c + n, y0), up(c + n, top[1]), up(a + n, top[0])]
    L = float(np.linalg.norm(c - a))
    b.add(p, np.tile((d[1], 0, d[0]), (4, 1)), [(0, 1, 2), (0, 2, 3)], uv=[(0, 0), (L, 0), (L, top[1] - y0), (0, top[0] - y0)], **kw)


def flat(b, pts, y, down=False, **kw):
    p = [up(q, y) for q in pts]
    b.add(p, np.tile((0, -1 if down else 1, 0), (4, 1)), [(0, 2, 1), (0, 3, 2)] if down else [(0, 1, 2), (0, 2, 3)], uv=np.asarray(pts) - np.min(pts, 0), **kw)


def plain(b):
    """Forgets sizes on surfaces whose material shows no pattern: they are a sixth of the file and nobody reads them."""
    for uv, look, place in zip(b.uv, b.c, b.p):
        uv[np.isin(look[:, 3], (MATTE, PAINT, METAL, GLASS, LAMP)) & (place[:, 3] == 0)] = 0
    return b


def through(j):
    """Middle points of the doors that container trains drive through."""
    return apron.gates(j)[:, :2] - HUB


def panelled(b, a, c, y0, y1, rng, color, mat, bay=27.0):
    """A long metal wall in bays: the sheets of one bay never age like those of the next, and a downpipe hides the joint."""
    L = float(np.linalg.norm(c - a))
    if L < 0.05:
        return
    d = (c - a) / L
    out = np.array([d[1], -d[0]])
    many = max(1, round(L / bay))
    for i in range(many):
        p, q = a + d * L * i / many, a + d * L * (i + 1) / many
        k = rng.uniform(0.955, 1.025)
        quad(b, p, q, y0, y1, color=tuple(min(255, int(v * k)) for v in color), mat=mat)
        if i and y1 - y0 > 3:
            b.box(up(p + out * 0.11, (y0 + y1) / 2 - 0.3), (0.24, y1 - y0 - 0.6, 0.2), yaw=float(np.arctan2(-d[1], d[0])), color=(158, 154, 142), mat=PAINT, skip=("+y", "-y", "-z"))
    if y1 - y0 > 3:
        quad(b, a, c, y1 - 0.75, y1, out=0.07, color=(132, 136, 142), mat=METAL)


def dock_wall(b, fine, a, c, y0, y1, rng, others, gates=(), color=CREAM, mat=CORRUGATED, pitch=5.4, door=(3.5, 4.1), open_share=0.6, canopy=3.4, doors=True):
    """One side of a hall on the ramp: ribbed metal above a row of doors, many of them open on the bright sorting floor."""
    a, c = np.asarray(a, float), np.asarray(c, float)
    L = float(np.linalg.norm(c - a))
    if L < 0.5:
        return
    d = (c - a) / L
    n = np.array([d[1], -d[0]])
    w, h = door
    free = apron.door_row(a, c, others, pitch, w) if doors and y1 - y0 > h + 1.2 else []
    if not free:
        panelled(b, a, c, y0, y1, rng, color, mat)
        return
    panelled(b, a, c, y0 + h, y1, rng, color, mat)
    at = 0.0
    for s in free:
        s0, s1 = s - w / 2, s + w / 2
        quad(b, a + d * at, a + d * s0, y0, y0 + h, color=color, mat=mat)
        at = s1
        p, q = a + d * s0, a + d * s1
        gate = any(np.linalg.norm(a + d * s - g) < 0.6 for g in gates)
        if rng.random() < open_share or gate:
            lit = rng.uniform(0.020, 0.040)
            deep = -13.0 if gate else -3.2
            glow = lambda v, lit=lit: lit * (0.35 + 0.65 * np.clip((v[:, 1] - y0) / h, 0, 1))
            tone = (236, 232, 214) if rng.random() < 0.8 else (250, 226, 180)
            quad(b, p, q, y0, y0 + h, out=deep, color=tone, light=glow, prog=WITH_POWER)
            for e0, e1 in ((p, p + n * deep), (q + n * deep, q)):
                quad(b, e0, e1, y0, y0 + h, color=(150, 146, 134), light=glow, prog=WITH_POWER)
            flat(b, [p + n * deep, q + n * deep, q, p], y0 + h, down=True, color=(226, 224, 210), light=lit * 1.5, prog=WITH_POWER)
            flat(b, [p, q, q + n * deep, p + n * deep], y0 + 0.03, color=(120, 118, 112), light=lit * 0.4, prog=WITH_POWER)
            # What stands just inside, against the light.
            if rng.random() < 0.7 and not gate:
                t = rng.uniform(0.25, 0.75)
                fine.box(up(p + (q - p) * t + n * -2.0, y0 + 1.15), (1.9, 2.0, 1.2), yaw=float(np.arctan2(-d[1], d[0])), color=(196, 198, 200), mat=METAL, light=0.004, prog=WITH_POWER, skip=("-y", "-z"))
        else:
            quad(b, p, q, y0, y0 + h, out=-0.18, color=(198, 198, 192) if rng.random() < 0.7 else (150, 156, 160), mat=CORRUGATED)
        for e in (p - d * 0.22, q):
            quad(fine, e, e + d * 0.22, y0, y0 + h, out=0.03, color=(212, 170, 40), mat=PAINT)
    quad(b, a + d * at, c, y0, y0 + h, color=color, mat=mat)
    if canopy:
        s0, s1 = free[0] - pitch / 2, free[-1] + pitch / 2
        p, q = a + d * s0, a + d * s1
        y = y0 + h + 0.7
        o = n * canopy
        flat(b, [p, p + o, q + o, q], y + 0.32, color=(150, 154, 156), mat=METAL)
        flat(b, [p, q, q + o, p + o], y, down=True, color=(196, 196, 188), light=0.004, prog=WITH_POWER)
        quad(b, p + o, q + o, y, y + 0.32, color=(120, 124, 128), mat=METAL)
        for e0, e1 in ((p, p + o), (q + o, q)):
            quad(b, e0, e1, y, y + 0.32, color=(120, 124, 128), mat=METAL)
        for k in free[::2]:
            m = a + d * k + n * canopy * 0.6
            flat(b, [m - d * 0.7 - n * 0.12, m + d * 0.7 - n * 0.12, m + d * 0.7 + n * 0.12, m - d * 0.7 + n * 0.12], y - 0.03, down=True, color=(240, 244, 255), mat=LAMP, light=6.0, prog=WITH_POWER)


def hall(b, fine, h, y0, rng, others, gates, color=CREAM, roof=None, doors=True, top=None):
    """A plain sort hall with a flat roof, or a raised roof standing on a lower one."""
    ring = [np.array(h["p"][i:i + 2]) - HUB for i in range(0, 8, 2)]
    y1 = top if top is not None else h["z_roof"] - GAUGE_ZERO
    for a, c in edges(ring):
        dock_wall(b, fine, a, c, y0, y1, rng, others, gates, color=color, doors=doors)
    flat_roof(b, ring, y1 - 0.8, parapet=0.8, color=roof or rgb(h["colour"], 0.90), wall=color, wall_mat=PAINT, coping=(170, 172, 172))
    vents(fine, ring, y1 - 0.8, rng)
    return ring


def vents(fine, ring, y, rng, step=15.0):
    """Roof fans and smoke hatches in rows, as the aerial photograph shows on nearly every hall."""
    r = ccw(ring)
    u, v = r[1] - r[0], r[3] - r[0]
    lu, lv = np.linalg.norm(u), np.linalg.norm(v)
    turn = float(np.arctan2(-u[1], u[0]))
    nu, nv = max(1, int((lu - 8) // step)), max(1, int((lv - 6) // step))
    for i in range(nu):
        for k in range(nv):
            if rng.random() < 0.18:
                continue
            p = r[0] + u * (i + 0.5 + rng.uniform(-0.06, 0.06)) / nu + v * (k + 0.5) / nv
            if rng.random() < 0.7:
                fine.box(up(p, y + 0.45), (1.5, 0.9, 1.5), yaw=turn, skip=("-y",), color=(186, 186, 180), mat=PAINT)
                c, k = np.array([np.cos(turn), -np.sin(turn)]) * 0.85, np.array([np.sin(turn), np.cos(turn)]) * 0.85
                flat(fine, [p - c - k, p + c - k, p + c + k, p - c + k], y + 0.98, color=(120, 122, 122), mat=METAL)
            else:
                fine.box(up(p, y + 0.25), (2.6, 0.5, 1.4), yaw=turn, skip=("-y",), color=(205, 214, 220), mat=PAINT)


def vault(b, fine, p, wall, low, y0, glass):
    """One of the seven long curved roofs of Secondary 25: clear glass along its sides, and at the end that reaches out
    over the wall a tall screen of amber panels that leans outwards."""
    sw, se, ne, nw = p
    U, V = (se - sw) / np.linalg.norm(se - sw), (nw - sw) / np.linalg.norm(nw - sw)
    w, l = float(np.linalg.norm(se - sw)), float(np.linalg.norm(nw - sw))
    height = lambda t: y0 + 34 - np.where(t < 0.42, 17.0 * (t - 0.42) ** 2, 11.9 * (t - 0.42) ** 2)
    slope = lambda t: -2 * np.where(t < 0.42, 17.0, 11.9) * (t - 0.42) / l
    t = np.linspace(0, 1, 15)
    y, dy = height(t), slope(t)
    row = lambda s, drop: np.array([up(sw + U * s + V * k * l, h - drop) for k, h in zip(t, y)])
    left, right = row(0, 0), row(w, 0)
    normal = np.array([(-V[0] * g, 1.0, V[1] * g) for g in dy])
    normal /= np.linalg.norm(normal, axis=1, keepdims=True)
    k = len(t)
    faces = [f for i in range(k - 1) for f in ((i, i + k, i + k + 1), (i, i + k + 1, i + 1))]
    along = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(left, axis=0), axis=1))])
    uv = np.concatenate([np.stack([np.zeros(k), along], 1), np.stack([np.full(k, w), along], 1)])
    b.add(np.concatenate([left, right]), np.tile(normal, (2, 1)), faces, uv=uv, color=SLATE, mat=CORRUGATED)
    under = np.concatenate([row(0, 0.9), row(w, 0.9)])
    b.add(under, -np.tile(normal, (2, 1)), [f[::-1] for f in faces], uv=uv, color=(170, 170, 166), light=0.0012, prog=WITH_POWER)
    for s, side in ((0, -1), (w, 1)):
        hi, lo = row(s, 0), row(s, 0.9)
        n = np.array([U[0] * side, 0, -U[1] * side])
        v = np.concatenate([lo, hi])
        f = [q for i in range(k - 1) for q in ((i, i + 1, i + k + 1), (i, i + k + 1, i + k))]
        b.add(v, np.tile(n, (2 * k, 1)), f if side > 0 else [q[::-1] for q in f], color=CHARCOAL, mat=METAL)
        # The glass stands a little inside the edge of the roof.
        inside = s - side * 1.5
        ys = np.stack([np.full(k, low), y - 0.9], 1)
        base = np.array([sw + U * inside + V * q * l for q in t])
        for i in range(k - 1):
            q0, q1 = (i + 1, i) if side < 0 else (i, i + 1)
            pts = [up(base[q0], low), up(base[q1], low), up(base[q1], ys[q1, 1]), up(base[q0], ys[q0, 1])]
            step = l / (k - 1)
            b.add(pts, np.tile(n, (4, 1)), [(0, 1, 2), (0, 2, 3)], uv=[(i * step, 0), ((i + 1) * step, 0), ((i + 1) * step, ys[q1, 1] - low), (i * step, ys[q0, 1] - low)], part=glass, color=(120, 124, 128), mat=METAL)
    for a, c, e in ((nw, ne, 1), (se, sw, 0)):
        d = V if e else -V
        # Metres from the wall below to the edge of the roof.
        reach = float(np.dot(a - wall[2 if e else 0], d))
        yt = float(height(np.array(float(e))))
        quad(b, c, a, yt - 0.9, yt, color=CHARCOAL, mat=METAL)
        foot0, foot1 = c - d * reach, a - d * reach
        if reach < 2.5:
            quad(b, foot0 + d * 0.05, foot1 + d * 0.05, low - 4, yt - 0.8, part=glass, color=(120, 124, 128), mat=METAL)
            continue
        out = min(reach - 1.2, 5.0)
        y1, y2, inset = y0 + 13.0, yt - 1.0, 1.0
        t0 = (foot1 - foot0) / np.linalg.norm(foot1 - foot0)
        p0, p1 = foot0 + t0 * inset + d * 0.8, foot1 - t0 * inset + d * 0.8
        q0, q1 = p0 + d * out, p1 + d * out
        n = np.cross(np.subtract(up(p1, y1), up(p0, y1)), np.subtract(up(q0, y2), up(p0, y1)))
        n /= np.linalg.norm(n)
        L = float(np.linalg.norm(p1 - p0))
        rows, cols = 4, max(2, int(round(L / 2.4)))
        rng = np.random.default_rng(int(L * 100))
        # Panels differ a little from one to the next, like the resin sheets they are.
        for i in range(cols):
            for r in range(rows):
                f = lambda x, z: np.add(up(p0 + (p1 - p0) * x + d * out * z, y1 + (y2 - y1) * z), 0)
                x0, x1, z0, z1 = i / cols, (i + 1) / cols, r / rows, (r + 1) / rows
                k_ = rng.uniform(0.82, 1.12)
                b.add([f(x0, z0), f(x1, z0), f(x1, z1), f(x0, z1)], np.tile(n, (4, 1)), [(0, 1, 2), (0, 2, 3)], color=np.clip(np.array(AMBER) * k_, 0, 255), light=0.011 * k_, prog=WITH_POWER, mat=PAINT)
        for i in range(cols + 1):
            x = i / cols
            fine.beam(np.add(up(p0 + (p1 - p0) * x, y1), n * 0.12), np.add(up(q0 + (q1 - q0) * x, y2), n * 0.12), 0.18, 0.28, up=tuple(n), color=CHARCOAL, mat=METAL)
        for r in range(1, rows):
            z = r / rows
            fine.beam(np.add(up(p0 + d * out * z, y1 + (y2 - y1) * z), n * 0.05), np.add(up(p1 + d * out * z, y1 + (y2 - y1) * z), n * 0.05), 0.1, 0.12, up=tuple(n), color=CHARCOAL, mat=METAL)
        for g0, g1 in ((p0, q0), (p1, q1)):
            tri = [up(g0, y1), up(g1, y2), up(g0, y2)]
            for q in (tri, tri[::-1]):
                b.flat(q, [(0, 1, 2)], color=(64, 66, 70), mat=METAL)
        # Below the screen a gallery behind rails, then plain ribbed metal.
        quad(b, foot0 + d * 0.08, foot1 + d * 0.08, y0 + 9.6, y1, part=glass, color=(110, 114, 118), mat=METAL)
        slab_ = [foot0 + d * 0.0, foot0 + d * 1.6, foot1 + d * 1.6, foot1 + d * 0.0]
        flat(b, slab_, y0 + 9.6, color=(110, 112, 114))
        flat(b, slab_[::-1], y0 + 9.3, down=True, color=(90, 92, 94))
        quad(b, foot0 + d * 1.6, foot1 + d * 1.6, y0 + 9.3, y0 + 9.6, color=CHARCOAL, mat=METAL)
        for z in (0.55, 1.1):
            fine.beam(up(foot0 + d * 1.55, y0 + 9.6 + z), up(foot1 + d * 1.55, y0 + 9.6 + z), 0.05, 0.05, color=CHARCOAL, mat=METAL)


def fedex(b, at, right, cap, wall_color=None, light=0.16):
    """The company's name in its two colours, drawn from an open typeface."""
    _, w1 = lettering("Fed", "jost", 700, cap, -0.055 * cap)
    _, w2 = lettering("Ex", "jost", 700, cap, -0.055 * cap)
    right = np.asarray(right, float)
    start = np.asarray(at, float) - right * (w1 + w2 - 0.05 * cap) / 2
    kw = dict(right=right, cap=cap, font="jost", weight=700, spacing=-0.055 * cap, align="left", depth=0.45, side=(180, 180, 178), mat=LAMP, prog=WITH_LAMPS)
    b.text("Fed", start, color=(255, 255, 255), light=light, **kw)
    b.text("Ex", start + right * (w1 - 0.05 * cap), color=ORANGE, light=light * 0.6, **kw)


def secondary25(b, fine, halls, rng, others, gates):
    main = next(h for h in halls if h["name"].startswith("Secondary 25 sort hall"))
    ring = [np.array(main["p"][i:i + 2]) - HUB for i in range(0, 8, 2)]
    y0, low = main["z_ground"] - GAUGE_ZERO, main["z_roof"] - GAUGE_ZERO
    sw, se, ne, nw = ring
    glass = b.glazing(bay=3.0, storey=6.0, w=2.8, h=5.7, recess=0.1, mull=(1.4, 1.9), frame=(70, 74, 78), glass=(34, 40, 44), mirror=0.25, blinds=0.0, level=0.024, cool=0.9, use=WAREHOUSE, shop=True, seed=0.21)
    strip = b.glazing(bay=4.0, storey=3.2, w=3.8, h=2.7, recess=0.25, mull=(1.9, 0), frame=(60, 62, 66), glass=(26, 30, 34), mirror=0.2, blinds=0.2, level=0.02, cool=1.0, use=OFFICE)
    for a, c in edges(ring):
        dock_wall(b, fine, a, c, y0, y0 + 8.6, rng, others, gates, color=(206, 209, 210), canopy=5.2, pitch=5.0)
        quad(b, a, c, y0 + 8.6, low, color=(198, 202, 204), mat=CORRUGATED)
    flat_roof(b, ring, low - 0.6, parapet=0.6, color=(206, 208, 204), wall=(198, 202, 204), wall_mat=PAINT, coping=CHARCOAL)
    U, V = (se - sw) / np.linalg.norm(se - sw), (nw - sw) / np.linalg.norm(nw - sw)
    for h in halls:
        if "vault roof" in h["name"]:
            vault(b, fine, [np.array(h["p"][i:i + 2]) - HUB for i in range(0, 8, 2)], ring, low - 0.6, y0, glass)
    # The dark box on the corner that faces the runways, with the name on it.
    long, deep, y1 = 27.0, 11.0, y0 + 25.5
    c0 = nw - U * 0.9 + V * 0.9
    box = [c0 - V * long, c0 - V * long + U * 1.5, c0 + U * deep - V * 2.0, c0 + U * deep, c0]
    walls(b, box, y0 + 4.9, y1, color=CHARCOAL, mat=CORRUGATED)
    b.prism(shapely.Polygon(ccw(box)), y1 - 0.02, y1, color=(60, 62, 66), mat=METAL)
    rng2 = np.random.default_rng(5)
    for k in range(46):
        # Slots and folds in the perforated metal.
        s, z, tall = rng2.uniform(0.6, long - 0.8), rng2.uniform(y0 + 6, y1 - 5), rng2.uniform(1.5, 4.0)
        at = c0 - U * 0.05 - V * s
        fine.box(up(at, z + tall / 2), (0.12, tall, 0.35), yaw=0.029, color=(26, 27, 30) if k % 3 else (96, 100, 104), mat=METAL)
    for z in np.arange(y0 + 6.2, y1, 2.45):
        fine.box(up(c0 - U * 0.06 - V * long / 2, z), (0.1, 0.12, long), yaw=0.029, color=(30, 31, 34), mat=METAL)
    fedex(b, up(c0 - U * 0.35 - V * (long / 2 - 1), y0 + 15.4), (-V[0], 0, V[1]), 5.4)
    # A long window of offices behind the box.
    p, q = nw - V * (long + 2) - U * 0.06, nw - V * (long + 34) - U * 0.06
    b.wall((p[0], -p[1]), (q[0], -q[1]), y0 + 14.6, y0 + 17.8, part=strip, color=(90, 94, 98), mat=METAL)
    equipment(fine, [sw + U * 100 + V * 3, sw + U * 190 + V * 3, sw + U * 190 + V * 12, sw + U * 100 + V * 12], low - 0.6, seed=3)
    plant = next(h for h in halls if "stair and plant" in h["name"])
    r = [np.array(plant["p"][i:i + 2]) - HUB for i in range(0, 8, 2)]
    walls(b, r, low - 1, y0 + 34, color=(200, 204, 206), mat=CORRUGATED)
    flat_roof(b, r, y0 + 33.4, parapet=0.6, color=(190, 192, 190), wall=(200, 204, 206))


def secondary26(b, fine, halls, rng, others):
    main = next(h for h in halls if h["name"].startswith("Secondary 26 sort hall"))
    ring = [np.array(main["p"][i:i + 2]) - HUB for i in range(0, 8, 2)]
    y0, low = main["z_ground"] - GAUGE_ZERO, main["z_roof"] - GAUGE_ZERO
    band = b.glazing(bay=6.0, storey=4.0, w=5.4, h=2.2, recess=0.2, mull=(1.8, 0), frame=(150, 154, 158), glass=(34, 40, 46), mirror=0.3, blinds=0.0, level=0.008, cool=1.0, use=WAREHOUSE, shop=True, seed=0.6)
    for a, c in edges(ring):
        dock_wall(b, fine, a, c, y0, y0 + 8.6, rng, others, (), color=(214, 216, 215), canopy=5.2, pitch=5.0, open_share=0.12)
        quad(b, a, c, y0 + 8.6, low - 5.5, color=(210, 213, 213), mat=CORRUGATED)
        b.wall((a[0], -a[1]), (c[0], -c[1]), low - 5.5, low - 1.5, part=band, color=(210, 213, 213), mat=CORRUGATED)
        quad(b, a, c, low - 1.5, low, color=(210, 213, 213), mat=CORRUGATED)
    flat_roof(b, ring, low - 0.6, parapet=0.6, color=(222, 224, 220), wall=(210, 213, 213), wall_mat=PAINT)
    for h in halls:
        if "Secondary 26 raised" in h["name"]:
            r = [np.array(h["p"][i:i + 2]) - HUB for i in range(0, 8, 2)]
            top = h["z_roof"] - GAUGE_ZERO
            walls(b, r, low - 0.6, low + 0.9, color=(216, 218, 216), mat=PAINT)
            inner = grow(r, -9.0)
            o = ccw(r)
            for (p, q), (s, t) in zip(zip(o, np.roll(o, -1, 0)), zip(inner, np.roll(inner, -1, 0))):
                b.flat([up(p, low + 0.9), up(q, low + 0.9), up(t, top), up(s, top)], [(0, 1, 2, 3)], color=(228, 230, 227), mat=PAINT)
            b.prism(shapely.Polygon(inner), top - 0.02, top, color=(228, 230, 227), mat=PAINT)


def bridge(b, h):
    """A closed conveyor bridge between two halls."""
    ring = [np.array(h["p"][i:i + 2]) - HUB for i in range(0, 8, 2)]
    g = h["z_ground"] - GAUGE_ZERO
    y0, y1 = g + max(h.get("base", 5.5), h["h"] - 9.0), h["z_roof"] - GAUGE_ZERO
    walls(b, ring, y0, y1, color=(208, 211, 211), mat=CORRUGATED)
    b.prism(shapely.Polygon(ccw(ring)), y1 - 0.02, y1, color=rgb(h["colour"], 0.9))
    b.prism(shapely.Polygon(ccw(ring)), y0, y0 + 0.02, bottom=True, top=False, color=(120, 122, 122), mat=METAL)
    r = ccw(ring)
    e = [np.linalg.norm(q - p) for p, q in zip(r, np.roll(r, -1, 0))]
    k = int(np.argmax(e))
    p, q, s, t = (r[(k + i) % 4] for i in range(4))
    for x in np.arange(0.12, 0.95, max(24.0 / e[k], 0.2)):
        for m, o in ((p + (q - p) * x, (t - p) * 0.08), (t + (s - t) * x, (p - t) * 0.08)):
            b.box(up(m + o, (g + y0) / 2), (0.7, y0 - g, 0.7), color=(150, 152, 152), mat=PAINT, skip=("+y", "-y"))


def ramp_tower(b, fine, t):
    c = np.array(t["centre"]) - HUB
    g, top = t["ground"] - GAUGE_ZERO, t["ground"] - GAUGE_ZERO + t["roof_height"]
    w, d = t["size"]
    f = Frame(c[0], c[1], turn=-1.66)
    glass = b.glazing(bay=2.0, storey=3.2, w=1.9, h=3.0, recess=0.05, mull=(0, 0), frame=(60, 62, 64), glass=(20, 26, 30), mirror=0.3, blinds=0.0, level=0.004, cool=0.6, use=OFFICE, shop=True)
    walls(b, f.rect(-w / 2, -d / 2, w / 2, d / 2), g, top - 8.6, color=(170, 172, 172), mat=CONCRETE)
    b.prism(shapely.Polygon(f.rect(-w / 2 - 1.2, -d / 2 - 1.2, w / 2 + 1.2, d / 2 + 1.2)), top - 8.6, top - 8.1, bottom=True, color=(150, 152, 152), mat=PAINT)
    walls(b, f.rect(-w / 2 + 0.6, -d / 2 + 0.6, w / 2 - 0.6, d / 2 - 0.6), top - 8.1, top - 4.4, part=glass, color=(120, 122, 124), mat=METAL)
    walls(b, f.rect(-w / 2 - 0.3, -d / 2 - 0.3, w / 2 + 0.3, d / 2 + 0.3), top - 4.4, top, color=(160, 163, 164), mat=CLADDING)
    flat_roof(b, f.rect(-w / 2 - 0.3, -d / 2 - 0.3, w / 2 + 0.3, d / 2 + 0.3), top - 0.5, parapet=0.5, wall=(160, 163, 164))
    for u, v in ((-3, 2), (2.5, -2.6)):
        fine.tube([f.at(u, v, top - 0.5), f.at(u, v, top + 5.4)], [0.09, 0.04], sides=6, color=(210, 210, 208), mat=PAINT)
    fine.box(f.at(1, 2, top + 0.6), (3.4, 2.0, 2.4), yaw=f.heading, color=(140, 142, 142), mat=PAINT)


def hub(j):
    b, fine = MeshBuilder("airport.hub"), MeshBuilder("airport.hub.fine")
    halls = j["hub_halls"]["items"]
    rng = np.random.default_rng(1973)
    gates = through(j)
    plans = [shapely.Polygon(np.reshape(h["p"], (4, 2)) - HUB) for h in halls]
    for h, plan in zip(halls, plans):
        name = h["name"]
        others = shapely.unary_union([p for g, p in zip(halls, plans) if g is not h and g.get("base") is None])
        b.ground = fine.ground = h["z_ground"] - GAUGE_ZERO
        y0 = h["z_ground"] - GAUGE_ZERO
        if "vault roof" in name or "stair and plant" in name or "Secondary 26 raised" in name:
            continue
        if name.startswith("Secondary 25 sort"):
            secondary25(b, fine, halls, rng, others, gates)
        elif name.startswith("Secondary 26 sort"):
            secondary26(b, fine, halls, rng, others)
        elif h.get("base") is not None or name.startswith(("Bridge", "Raised walkway")):
            bridge(b, h)
        elif "raised roof" in name:
            under = max((g["z_roof"] for g, p in zip(halls, plans) if g is not h and p.intersection(plan).area > plan.area * 0.6), default=h["z_ground"])
            hall(b, fine, h, under - GAUGE_ZERO - 1, rng, others, gates, color=GREY, doors=False)
        elif "canopy" in name:
            top = h["z_roof"] - GAUGE_ZERO
            r = ccw(np.reshape(h["p"], (4, 2)) - HUB)
            b.prism(shapely.Polygon(r), top - 0.5, top, bottom=True, color=(196, 197, 192), mat=PAINT)
            long = r[1] - r[0]
            n = int(np.linalg.norm(long) // 11)
            edge = r[0] if "south" in name else r[3]
            for i in range(n + 1):
                b.box(up(edge + long * i / n + (r[3] - r[0]) * (0.06 if "south" in name else -0.06), (y0 + top) / 2), (0.4, top - y0, 0.4), color=(170, 172, 170), mat=PAINT, skip=("+y", "-y"))
                m = edge + long * min(i + 0.5, n) / n + (r[3] - r[0]) * (0.45 if "south" in name else -0.45)
                b.box(up(m, top - 0.55), (1.6, 0.08, 0.3), yaw=0.029, color=(240, 244, 255), mat=LAMP, light=6.0, prog=WITH_POWER, skip=("+y",))
        else:
            hall(b, fine, h, y0, rng, others, gates, color=GREY if h["z_roof"] > 96 else CREAM if "south" in name.lower() or "west" in name.lower() else WHITE)
    ramp_tower(b, fine, j["ramp_tower"])
    b.ground = fine.ground = None
    return b, fine, [np.reshape(h["p"], (4, 2)) for h in halls]


# The terminal ---------------------------------------------------------------

def px(x, y):
    """A place in the aerial photograph that was measured with two pixels to the metre, from the terminal's origin."""
    return np.array([6930 + x / 2, -10900 - y / 2]) - TERMINAL


def umbrella(b, c, half, y0, rim, dish):
    """One concrete umbrella: a slender square stem under a dish of four warped quarters, straight along its ribs like the
    side of a martini glass. Lamps at the head of the stem light the dish from below."""
    low = y0 + (rim - y0) * 0.56
    corner = np.array([(-1, -1), (1, -1), (1, 1), (-1, 1)], float)
    ys = [y0, y0 + 0.5, low - 0.6, low + 0.25]
    size = [0.44, 0.40, 0.48, 0.66]
    rings = [np.array([up(c + corner[i] * w, y) for i in range(4)]) for w, y in zip(size, ys)]
    # The lamps are yellow. A surface glows in the colour it is painted, so the concrete is a little creamier close to them.
    near = lambda v: np.exp(-(((v[:, 0] - c[0]) ** 2 + (-v[:, 2] - c[1]) ** 2) / 9.0 + ((v[:, 1] - low - 0.4) / 3.2) ** 2))
    glow = lambda v: 0.0010 + 0.021 * near(v) ** 1.6
    tone = lambda v: np.array([236, 222, 194]) + np.array([8, -10, -56]) * near(v)[:, None] ** 0.6
    kw = dict(mat=CONCRETE, prog=WITH_LAMPS)
    for a, d in zip(rings, rings[1:]):
        for i in range(4):
            k = (i + 1) % 4
            p = np.array([a[i], a[k], d[k], d[i]])
            b.flat(p, [(0, 1, 2, 3)], light=glow, color=tone(p), **kw)
    n = 5
    g = np.linspace(0, 1, n)
    rise = rim - 0.42 - low
    for sx, sy in corner:
        # Quarters are smooth in themselves and meet in a fold.
        uu, vv = np.meshgrid(g, g)
        h = low + rise * (1 - (1 - uu) * (1 - vv))
        q = np.stack([c[0] + sx * half[0] * uu, h, -(c[1] + sy * half[1] * vv)], -1).reshape(-1, 3)
        nn = np.stack([sx * rise * (1 - vv) / half[0], -np.ones_like(uu), -sy * rise * (1 - uu) / half[1]], -1).reshape(-1, 3)
        nn /= np.linalg.norm(nn, axis=1, keepdims=True)
        tri = [t for i in range(n - 1) for k in range(n - 1) for m in [i * n + k] for t in ((m, m + n, m + n + 1), (m, m + n + 1, m + 1))]
        b.add(q, nn, tri if sx * sy > 0 else [t[::-1] for t in tri], light=glow, color=tone(q), **kw)
    edge = np.array([up(c + corner[i] * half, rim - 0.42) for i in range(4)])
    top = np.array([up(c + corner[i] * half, rim) for i in range(4)])
    middle = up(c, dish)
    for i in range(4):
        k = (i + 1) % 4
        b.flat([edge[i], edge[k], top[k], top[i]], [(0, 1, 2, 3)], color=(214, 204, 186), mat=CONCRETE)
        b.flat([top[i], top[k], middle], [(0, 1, 2)], color=(212, 208, 198), mat=CONCRETE)


def tent(b, fine, c, half, y, ground):
    """One bay of the canopy over the walk between the car parks: white fabric drawn up to a disc in the middle and out to
    points at the sides, pulled down around two masts whose lamps shine through it."""
    n, m = 13, 7
    uu, vv = np.meshgrid(np.linspace(-1, 1, n), np.linspace(-1, 1, m))
    funnel = lambda u, v: np.exp(-(((np.abs(u) - 0.46) / 0.15) ** 2 + (v / 0.42) ** 2))
    sag = 1 - 0.16 * (1 - vv**2) * np.abs(uu) ** 4
    e = c[0] + half[0] * uu * sag
    north = c[1] + half[1] * vv
    h = y + 0.55 + 0.9 * np.abs(uu) ** 4 * np.abs(vv) + 1.0 * np.exp(-(uu**2 / 0.05 + vv**2 / 0.25)) - 1.25 * funnel(uu, vv)
    q = np.stack([e, h, -north], -1)
    nn = np.cross(np.gradient(q, axis=1), np.gradient(q, axis=0))
    nn *= np.sign(nn[..., 1:2])
    nn /= np.linalg.norm(nn, axis=-1, keepdims=True)
    tri = [t for i in range(m - 1) for k in range(n - 1) for a in [i * n + k] for t in ((a, a + 1, a + n + 1), (a, a + n + 1, a + n))]
    warm = 0.0022 + 0.030 * funnel(uu, vv).reshape(-1) ** 0.8
    kw = dict(color=(246, 240, 226), light=warm, prog=WITH_LAMPS)
    b.add(q.reshape(-1, 3), nn.reshape(-1, 3), tri, **kw)
    b.add(q.reshape(-1, 3) - (0, 0.03, 0), -nn.reshape(-1, 3), [t[::-1] for t in tri], **kw)
    steel = dict(color=(232, 233, 232), mat=PAINT)
    peak = y + 2.35
    disc = up(c, peak)
    fine.lathe([(0.55, 0), (0.55, 0.12), (0, 0.2)], center=up(c, y + 1.5), sides=12, **steel)
    for sx in (-1, 1):
        mast = c + half * (sx * 0.46, 0)
        fine.tube([up(mast, ground), up(mast, peak + 0.5)], 0.13, sides=8, **steel)
        for sy in (-1, 1):
            tip = up(c + half * (sx * 1.02, sy), y + 1.5)
            fine.tube([tip, disc], 0.09, sides=6, **steel)
            fine.tube([tip, up(mast, peak + 0.3)], 0.05, sides=5, **steel)


def level(b, ring, y0, y1, part, color, mat=PAINT, **kw):
    for a, c in edges(ring):
        b.wall((a[0], -a[1]), (c[0], -c[1]), y0, y1, part=part, color=color, mat=mat, **kw)


def concourse(b, fine, ring, y0, glass, high):
    """An arm of Concourse B as rebuilt until 2022: service rooms on the ramp, the lounge behind glass, light from above."""
    level(b, ring, y0, y0 + 4.5, 0, (164, 166, 166), mat=CLADDING)
    r = ccw(ring)
    rng = np.random.default_rng(22)
    for a, c in edges(ring):
        L = float(np.linalg.norm(c - a))
        for s in np.arange(6, L - 5, 9.0):
            if rng.random() < 0.6:
                p, q = a + (c - a) * (s / L), a + (c - a) * ((s + 3.0) / L)
                quad(b, p, q, y0, y0 + 3.1, out=0.04, color=(90, 94, 98), mat=CORRUGATED)
            if rng.random() < 0.8:
                m = a + (c - a) * ((s + 5.6) / L)
                d = (c - a) / L
                b.box(up(m + np.array([d[1], -d[0]]) * 0.2, y0 + 3.7), (0.7, 0.25, 0.3), yaw=float(np.arctan2(-d[1], d[0])), color=(240, 244, 255), mat=LAMP, light=5.0, prog=WITH_POWER)
    level(b, ring, y0 + 4.5, y0 + 10.1, glass, (200, 203, 204), mat=METAL)
    b.prism(shapely.Polygon(grow(r, 1.5)), y0 + 10.1, y0 + 10.8, bottom=True, color=(226, 226, 220), mat=PAINT)
    if high:
        inner = grow(r, -5.0)
        level(b, inner, y0 + 10.8, y0 + 14.2, glass, (200, 203, 204), mat=METAL)
        b.prism(shapely.Polygon(grow(inner, 1.2)), y0 + 14.2, y0 + 14.9, bottom=True, color=(228, 226, 218), mat=PAINT)
        vents(fine, inner, y0 + 14.9, np.random.default_rng(3), step=18)


def jet_bridge(b, fine, head, door, y0):
    """A passenger bridge: a round house at the building, two telescoping tunnels, a drive on wheels and the cab."""
    head, door = np.asarray(head, float), np.asarray(door, float)
    L = float(np.linalg.norm(head - door))
    if L < 5:
        return
    d = (head - door) / L
    turn = float(np.arctan2(d[0], d[1]))
    yaw = turn
    floor0, floor1 = y0 + 4.7, y0 + 3.3
    # Lamps on the roof edge of the concourse shine along the tunnels; the map of light on the ground does not know them.
    flood = lambda v: 0.0013 * np.clip((v[:, 1] - y0 - 2.0) / 5.0, 0.12, 1.0)
    white = dict(color=(206, 208, 206), mat=CORRUGATED, light=flood, prog=WITH_LAMPS)
    b.lathe([(1.9, -0.3), (1.9, 2.9), (0.0, 3.1)], center=up(door + d * 2.0, floor0), sides=14, color=(200, 202, 200), mat=PAINT, light=flood, prog=WITH_LAMPS)
    b.lathe([(0.45, 0), (0.45, floor0 - y0)], center=up(door + d * 2.0, y0), sides=10, color=(170, 172, 172), mat=PAINT)
    mid = 0.56
    for s0, s1, w, h in ((3.4 / L, mid, 2.6, 2.55), (mid - 0.03, 1 - 2.4 / L, 2.95, 2.85)):
        p, q = door + d * L * s0, door + d * L * s1
        f0, f1 = floor0 + (floor1 - floor0) * s0, floor0 + (floor1 - floor0) * s1
        b.beam(up(p, f0 + h / 2 - 0.1), up(q, f1 + h / 2 - 0.1), w, h, caps=True, **white)
        side = np.array([d[1], -d[0]])
        # Panes in a dark frame: the lamps hang under the ceiling, so what one sees through them is darker towards the floor.
        a, c = p + d * 0.5, q - d * 0.5
        panes = max(2, round(float(np.linalg.norm(c - a)) / 1.35))
        at = lambda s, o, y: up(a + (c - a) * s + o, f0 + (f1 - f0) * s + y)
        for k in (-1, 1):
            o = side * k * (w / 2 + 0.02)
            v = [at(0, o, 0.95), at(1, o, 0.95), at(1, o, 2.05), at(0, o, 2.05)]
            b.flat(v[::k], [(0, 1, 2, 3)], color=(46, 48, 50), mat=METAL)
            o = side * k * (w / 2 + 0.04)
            for i in range(panes):
                left, right = (i + 0.045) / panes, (i + 0.955) / panes
                lamp = 0.0105 * (0.8 + 0.4 * ((i * 7 + k) % 5) / 4)
                for foot, top, dim, bright in ((1.0, 1.36, 0.16, 0.34), (1.42, 2.0, 0.38, 1.0)):
                    v = [at(left, o, foot), at(right, o, foot), at(right, o, top), at(left, o, top)]
                    light = np.array([dim, dim, bright, bright]) * lamp
                    b.flat(v[::k], [(0, 1, 2, 3)], color=(255, 232, 198), mat=GLASS, light=light[::k], prog=WITH_POWER)
    b.box(up(head - d * 0.9, floor1 + 1.4), (3.5, 3.1, 3.0), yaw=yaw, color=(196, 198, 198), mat=PAINT, light=flood, prog=WITH_LAMPS)
    b.box(up(head + d * 0.75, floor1 + 1.35), (2.9, 2.6, 0.5), yaw=yaw, color=(38, 38, 40), mat=RUBBERISH)
    leg = head - d * 5.2
    lf = floor1 + 0.4
    for k in (-1, 1):
        o = np.array([d[1], -d[0]]) * k * 1.9
        b.box(up(leg + o, (y0 + lf) / 2 + 0.6), (0.42, lf - y0 - 0.9, 0.42), yaw=yaw, color=(150, 152, 150), mat=PAINT, skip=("-y",), light=flood, prog=WITH_LAMPS)
        axle = np.array([d[1], -d[0]]) * k
        fine.tube([up(leg + axle * 0.78, y0 + 0.55), up(leg + axle * 1.3, y0 + 0.55)], 0.55, sides=14, color=(34, 34, 35), mat=RUBBERISH)
        fine.tube([up(leg + axle * 1.28, y0 + 0.55), up(leg + axle * 1.33, y0 + 0.55)], 0.27, sides=10, color=(150, 152, 150), mat=PAINT)
    b.box(up(leg, y0 + 1.15), (4.4, 0.35, 0.6), yaw=yaw, color=(150, 152, 150), mat=PAINT)
    b.box(up(head - d * 1.0, floor1 + 3.05), (0.5, 0.18, 0.5), yaw=yaw, color=(255, 240, 210), mat=LAMP, light=3.0, prog=WITH_POWER)


RUBBERISH = 6


def facets(b, profile, c, y, sides=16, soft=False, light=0.0, **kw):
    """A tower of flat sides, corners between the compass points: `profile` holds (radius at the corners, height) from bottom to top.

    soft: shaded evenly along the profile, never across a corner. light may also be a function of positions and side.
    """
    pr = np.asarray(profile, float)
    if not soft and len(pr) > 2:
        for k in range(len(pr) - 1):
            facets(b, pr[k: k + 2], c, y, sides, light=light, **kw)
        return
    d = np.diff(pr, axis=0)
    d /= np.linalg.norm(d, axis=1)[:, None]
    d = np.r_[d[:1], d[:-1] + d[1:], d[-1:]]
    d /= np.linalg.norm(d, axis=1)[:, None]
    n = len(pr)
    far = np.r_[0, np.cumsum(np.linalg.norm(np.diff(pr, axis=0), axis=1))]
    for j in range(sides):
        a0, a1 = np.pi * (2 * j - 1) / sides, np.pi * (2 * j + 1) / sides
        out = np.array([np.cos((a0 + a1) / 2), np.sin((a0 + a1) / 2)])
        pos = np.array([up(c + r * np.array([np.cos(a), np.sin(a)]), y + z) for a in (a0, a1) for r, z in pr])
        nrm = np.tile(np.stack([out[0] * d[:, 1], -d[:, 0], -out[1] * d[:, 1]], 1), (2, 1))
        half = pr[:, 0] * np.sin(np.pi / sides)
        uv = np.r_[np.stack([-half, far], 1), np.stack([half, far], 1)]
        tri = [q for k in range(n - 1) for q in ((k, n + k, n + k + 1), (k, n + k + 1, k + 1))]
        b.add(pos, nrm, tri, uv=uv, light=light(pos, j) if callable(light) else light, **kw)


def control_tower(b, fine, t, base):
    """The tower of 2011: sixteen flat sides that open like a flower under a collar of the same pale concrete, the cab on top.

    Height and radii are measured by lidar; the curve of the flower, the collar and what stands on the roof are read
    from photographs taken from the north-west and from the airfield.
    """
    c = np.array(t["centre"]) - TERMINAL
    y = t["ground"] - GAUGE_ZERO
    pale, band = (210, 199, 181), (202, 190, 172)
    uneven = np.array([1.04, 0.93, 1.08, 0.97, 0.9, 1.06, 1.0, 0.94, 1.1, 0.98, 0.92, 1.05, 0.96, 1.07, 0.91, 1.02])

    def flood(v, j):
        """Lamps under the collar wash down over the flower, others on the lawn reach the shaft; no two sides get the same."""
        return np.interp(v[:, 1] - y, [0, 4, 12, 24, 40, 56, 67, 72, 76, 80, 82, 83], [0.0012, 0.0014, 0.0011, 0.0009, 0.0008, 0.0008, 0.0009, 0.00115, 0.0016, 0.0023, 0.0031, 0.004]) * uneven[j]

    flower = [(6.52, 67), (6.66, 69), (7.0, 71), (7.65, 73), (8.6, 75), (9.8, 77), (11.15, 79), (12.35, 81), (13.3, 83)]
    facets(b, [*((6.5, z) for z in (0, 4, 12, 24, 40, 56)), *flower], c, y, soft=True, color=pale, mat=CONCRETE, light=flood, prog=WITH_LAMPS)
    # The collar: two bands with a ribbon of dark glass set back between them. The rooms beside the stairs are lit.
    facets(b, [(13.35, 83), (13.55, 83.15), (13.55, 85.3), (12.9, 85.3)], c, y, color=band, mat=CONCRETE)
    facets(b, [(12.9, 85.3), (12.95, 87.5)], c, y, color=(26, 28, 32), mat=GLASS, light=lambda v, j: np.full(len(v), 0.004 if j in (3, 4) else 0.00012), prog=WITH_POWER)
    facets(b, [(12.95, 87.5), (13.55, 87.5), (13.45, 89.9), (6.5, 92.9), (5.6, 93.0), (5.5, 93.35)], c, y, color=band, mat=CONCRETE)
    # The cab: panes that lean outwards so that nothing mirrors in them, blue in the evening.
    facets(b, [(5.5, 93.35), (6.5, 96.5)], c, y, color=(92, 108, 138), mat=GLASS, light=0.00035, prog=WITH_POWER)
    facets(b, [(6.5, 96.5), (6.95, 96.6), (7.0, 97.8), (0.01, 97.9)], c, y, color=(150, 134, 116), mat=PAINT)
    facets(b, [(4.45, 97.85), (4.45, 100.3), (0.01, 100.35)], c, y, color=(74, 66, 60), mat=METAL)
    corner = lambda r, a, z: up(c + r * np.array([np.cos(a), np.sin(a)]), y + z)
    corners = [np.pi * (2 * j + 1) / 16 for j in range(16)]
    for a in corners:
        fine.tube([corner(5.52, a, 93.35), corner(6.52, a, 96.5)], 0.07, sides=4, color=(40, 38, 38), mat=METAL)
    # Railings around both roofs, whips at the edge of the lower one.
    for r, z in ((6.75, 97.8), (4.3, 100.3)):
        for a in corners:
            fine.tube([corner(r, a, z), corner(r, a, z + 1.1)], 0.03, sides=4, color=(172, 168, 160), mat=PAINT)
        for h in (0.55, 1.1):
            fine.tube([corner(r, a, z + h) for a in (*corners, corners[0])], 0.025, sides=4, color=(172, 168, 160), mat=PAINT)
    for k, h in enumerate((102.1, 101.4, 102.4, 101.0, 102.2, 101.6)):
        a = corners[(3 * k + 1) % 16]
        fine.tube([corner(6.1, a, 97.8), corner(6.1, a, h)], [0.05, 0.02], sides=5, color=(206, 204, 198), mat=PAINT)
    # The drum under the ground radar; the page turns the antenna itself.
    b.lathe([(0.42, 100.3), (0.42, 100.95), (0.3, 101.05), (0.01, 101.1)], center=up(c, y), sides=10, color=(120, 118, 114), mat=PAINT)
    # Joints between the lifts of concrete, and the column of windows of the stairs. The sun in two photographs
    # puts it on the side that looks north-north-east.
    for z in np.arange(3.0, 66.1, 3.0):
        facets(fine, [(6.55, z), (6.55, z + 0.07)], c, y, color=(150, 141, 128), mat=CONCRETE, light=lambda v, j: 0.62 * flood(v, j), prog=WITH_LAMPS)
    a = np.pi * 6 / 16
    wide = np.array([-np.sin(a), np.cos(a)]) * 0.42
    for z in np.arange(2.2, 57, 3.02):
        p = c + (6.5 * np.cos(np.pi / 16) + 0.03) * np.array([np.cos(a), np.sin(a)])
        quad(fine, p - wide, p + wide, y + z, y + z + 1.75, color=(34, 34, 38), mat=GLASS)
    r = [np.array(p) for p in np.reshape(base["rings"][0], (-1, 2)) / 10 - TERMINAL]
    low = b.glazing(bay=3.6, storey=4.0, w=2.6, h=1.5, recess=0.2, mull=(1.3, 0), blinds=0.5, use=OFFICE)
    level(b, r, y, y + 5.2, low, (196, 188, 174), mat=CONCRETE)
    flat_roof(b, r, y + 5.2, parapet=0.7, wall=(196, 188, 174), color=(180, 178, 172))
    return ccw(np.reshape(base["rings"][0], (-1, 2)) / 10)


def terminal(j):
    b, fine = MeshBuilder("airport.terminal"), MeshBuilder("airport.terminal.fine")
    t = j["terminal_roof"]
    kerb, rim, dish = (t[k] - GAUGE_ZERO for k in ("kerb_z", "rim_z", "centre_z"))
    b.ground = fine.ground = kerb
    glass = b.glazing(bay=3.05, storey=7.0, w=2.95, h=6.8, recess=0.12, mull=(1.5, 2.3), frame=(44, 40, 34), glass=(22, 24, 26), mirror=0.12, blinds=0.0, level=0.040, cool=0.15, use=CIVIC, shop=True, seed=0.5)
    lounge = b.glazing(bay=3.0, storey=5.6, w=2.9, h=5.4, recess=0.12, mull=(1.5, 1.8), frame=(150, 154, 156), glass=(28, 34, 38), mirror=0.18, blinds=0.0, level=0.030, cool=0.55, use=CIVIC, shop=True, seed=0.3)
    band = b.glazing(bay=3.6, storey=4.5, w=3.2, h=1.9, recess=0.2, mull=(1.6, 0), frame=(120, 122, 122), glass=(30, 34, 38), blinds=0.3, level=0.014, cool=0.8, use=OFFICE)
    replaced = []
    for r in t["roofs"]:
        (e0, e1), (n0, n1), (cols, rows) = r["e"], r["n"], r["modules"]
        lo, hi = np.array([e0, n0]) - TERMINAL, np.array([e1, n1]) - TERMINAL
        half = (hi - lo) / (cols, rows) / 2
        for i in range(cols):
            for k in range(rows):
                umbrella(b, lo + half * (2 * i + 1, 2 * k + 1), half, kerb, rim, dish)
        # The hall stands under the roof, one bay behind the kerb and close behind the outer stems elsewhere.
        g = [lo + half * (1.25, 0.2), np.array([hi[0] - half[0] * 1.25, lo[1] + half[1] * 0.2]), hi - half * (1.25, 1.3), np.array([lo[0] + half[0] * 1.25, hi[1] - half[1] * 1.3])]
        level(b, g, kerb, rim - 1.6, glass, (60, 54, 46), mat=METAL)
        flat(b, g, kerb + 0.05, color=(150, 140, 124), light=0.012, prog=WITH_POWER)
    white, roof = (206, 192, 168), (216, 210, 198)
    y0 = kerb - 0.4
    def box(x0, y0_, x1, y1_, h, part=band, color=white):
        ring = [px(x0, y1_), px(x1, y1_), px(x1, y0_), px(x0, y0_)]
        level(b, ring, y0, y0 + h, part, color, mat=CONCRETE, rows=max(1, round(h / 4.5)))
        flat_roof(b, ring, y0 + h, parapet=0.7, color=roof, wall=color, coping=(190, 188, 180))
        if h > 5:
            equipment(fine, ring, y0 + h, seed=int(x0), density=0.7)
        return ring
    for a in ((293, 487, 340, 572, 8.6), (538, 487, 583, 572, 8.6), (163, 490, 193, 567, 7.6), (685, 480, 717, 557, 7.6), (88, 517, 163, 543, 6.0), (717, 507, 790, 530, 6.0), (285, 577, 600, 640, 9.4), (88, 615, 285, 642, 7.4), (600, 600, 770, 640, 7.4)):
        box(*a)
    # The older piers on both sides of the drive, a row of rooms along a corridor.
    for a in ((62, 60, 77, 660, 5.0), (30, 62, 77, 117, 7.2), (27, 157, 77, 213, 7.2), (38, 260, 80, 335, 7.2), (38, 362, 85, 447, 7.2), (40, 480, 85, 555, 7.6), (40, 588, 88, 665, 7.6),
              (790, 120, 806, 655, 5.0), (787, 122, 830, 188, 7.2), (787, 236, 832, 312, 7.2), (790, 362, 845, 427, 7.2), (790, 475, 848, 540, 7.6), (770, 593, 850, 657, 7.6)):
        box(*a)
    ring = np.reshape(j["buildings"][29]["rings"][0], (-1, 2)) / 10
    replaced.append(ring)

    # Concourse B, a Y: the renewed north and south-east arms, the old south-west one and the round hall between them.
    y0 = 91.5 - GAUGE_ZERO
    b.ground = fine.ground = y0
    arms = [[px(405, 963), px(483, 963), px(483, 640), px(405, 640)], [px(520, 1095), px(825, 1392), px(878, 1342), px(572, 1045)]]
    for a in arms:
        concourse(b, fine, a, y0, lounge, True)
    middle = [px(*p) for p in ((412, 960), (338, 1040), (352, 1072), (505, 1074), (556, 1046), (556, 1030), (490, 960))]
    level(b, middle, y0, y0 + 4.5, 0, (164, 166, 166), mat=CLADDING)
    level(b, middle, y0 + 4.5, y0 + 10.1, lounge, (200, 203, 204), mat=METAL)
    flat_roof(b, middle, y0 + 10.1, parapet=0.8, color=roof, wall=(214, 214, 208))
    old = [[px(352, 1040), px(185, 1200), px(222, 1240), px(388, 1076)], [px(185, 1150), px(38, 1345), px(82, 1390), px(248, 1222)]]
    for a in old:
        level(b, a, y0, y0 + 8.4, band, (196, 192, 182), mat=CONCRETE, rows=2)
        flat_roof(b, a, y0 + 8.4, parapet=0.7, color=roof, wall=(196, 192, 182))
        equipment(fine, a, y0 + 8.4, seed=8)
    drum = np.array(j["concourse_b"]["drum"]["centre"]) - TERMINAL
    b.lathe([(13.5, 9), (13.5, 15.4)], center=up(drum, y0), sides=36, color=(218, 214, 204), mat=CONCRETE)
    turn = [drum + 13.3 * np.array([np.cos(a), np.sin(a)]) for a in np.linspace(0, 2 * np.pi, 25)[:-1]]
    level(b, turn, y0 + 15.4, y0 + 18.2, lounge, (190, 190, 186), mat=METAL, rows=1)
    b.lathe([(13.5, 18.2), (14.6, 18.2), (14.6, 18.9), (8, 19.8), (0, 20.2)], center=up(drum, y0), sides=36, color=(150, 160, 170), mat=METAL)
    b.lathe([(5, 9), (5, 18.6), (0, 19.2)], center=up(np.array(j["concourse_b"]["cylinder"]["centre"]) - TERMINAL, y0), sides=24, color=(206, 204, 196), mat=CONCRETE)
    body = shapely.unary_union([shapely.Polygon(ccw(a)) for a in (*arms, middle, *old)])
    for g in j["gates"]["items"]:
        head = np.array(g["bridge"], float) - TERMINAL
        nose = np.array(g["nose"], float) - TERMINAL
        near = shapely.ops.nearest_points(body, shapely.Point(head))[0]
        door = np.array([near.x, near.y])
        if np.linalg.norm(head - door) < 14:
            # The list gives the head of the bridge; short ones reach on to the aircraft's front door.
            h = np.radians(g["hdg"])
            head = nose - np.array([np.sin(h), np.cos(h)]) * 5.2 + np.array([-np.cos(h), np.sin(h)]) * 3.4
            near = shapely.ops.nearest_points(body, shapely.Point(head))[0]
            door = np.array([near.x, near.y])
        jet_bridge(b, fine, head, door, y0)
    replaced.append(np.reshape(j["buildings"][45]["rings"][0], (-1, 2)) / 10)
    replaced.append(np.reshape(j["buildings"][39]["rings"][0], (-1, 2)) / 10)

    # The walk between the car parks under white fabric.
    walk = 88.0 - GAUGE_ZERO
    b.ground = fine.ground = walk
    for (x0, y0_, x1, y1_) in ((413, 12, 438, 170), (418, 214, 440, 345)):
        lo, hi = px(x0, y1_), px(x1, y0_)
        n = max(1, round((hi[1] - lo[1]) / 6.4))
        half = (hi - lo) / (1, n) / 2
        for k in range(n):
            c = lo + half * (1, 2 * k + 1)
            tent(b, fine, c, half, walk + 3.6, walk)
    # The new name, towards the runways.
    b.ground = fine.ground = kerb
    for x, word in ((186, "FREDERICK W. SMITH"), (686, "INTERNATIONAL AIRPORT")):
        q = px(x, 642.4 if x < 300 else 640.4)
        fine.text(word, up(q, kerb - 0.4 + 7.9), right=(1, 0, 0), cap=1.7, font="barlow", weight=600, spacing=0.14, depth=0.25, side=(60, 62, 66), color=(250, 250, 246), mat=LAMP, light=0.12, prog=WITH_LAMPS, curve=3)
    replaced.append(control_tower(b, fine, j["control_tower"], j["buildings"][44]))
    b.ground = fine.ground = None
    return b, fine, replaced


CELL = 900.0


def signs(j):
    """What stands beside the taxiways: which runway is ahead, which taxiway this is, and how much runway is left.

    One mesh for every square of the airfield, {(column, row): (mesh, middle)}: in a mesh as large as the airport the
    letters would lose their shape when positions are rounded.
    """
    from models.air.airfield import heights, layout

    cells = {}
    lay = layout(j)
    box, taxi = lay["box"], lay["taxi"]
    from scipy.ndimage import map_coordinates
    z = heights(box)
    ground = lambda p: float(map_coordinates(z, [[(p[1] - box[1]) / 24], [(p[0] - box[0]) / 24]], order=1)[0]) + 0.06
    ways = [(shapely.make_valid(shapely.Polygon(np.reshape(t["p"], (-1, 2)) * 0.1)), t.get("id")) for t in j["taxiway_polygons"]]

    def board(at, look, panels, high=0.95):
        """Panels side by side facing against `look`, the direction in which the reader drives."""
        right = np.array([look[1], -look[0]])
        r3 = (right[0], 0, -right[1])
        wide = [lettering(text, "barlow", 700, 0.46, 0.05)[1] + 0.42 for text, _, _ in panels]
        g = ground(at)
        key = tuple(int(v // CELL) for v in at)
        middle = (np.array(key) + 0.5) * CELL
        b, _ = cells.setdefault(key, (MeshBuilder(f"airport.signs.{len(cells)}"), middle))
        at = at - middle
        x = -sum(wide) / 2
        yaw = float(np.arctan2(-right[1], right[0]))
        for (text, back, ink), w in zip(panels, wide):
            m = at + right * (x + w / 2)
            b.box(up(m, g + 0.35 + high / 2), (w, high, 0.22), yaw=yaw, color=(36, 37, 38), mat=PAINT)
            f = m - look * 0.115
            p = [up(f - right * (w / 2 - 0.03), g + 0.38), up(f + right * (w / 2 - 0.03), g + 0.38), up(f + right * (w / 2 - 0.03), g + 0.32 + high), up(f - right * (w / 2 - 0.03), g + 0.32 + high)]
            b.flat(p, [(0, 1, 2, 3)], color=back, mat=LAMP, light=0.05 if back != (18, 18, 18) else 0.0, prog=ALWAYS)
            b.text(text, up(f - look * 0.01, g + 0.35 + (high - 0.46) / 2), right=r3, cap=0.46, font="barlow", weight=700, spacing=0.05, depth=0.01, color=ink, mat=LAMP, light=0.14 if ink != (20, 20, 20) else 0.0, prog=ALWAYS, curve=2)
            for s in (-0.3, 0.3):
                b.box(up(m + right * w * s, g + 0.17), (0.06, 0.36, 0.06), color=(200, 120, 30), mat=PAINT, skip=("+y", "-y"))
            x += w

    red, dark, white, yellow = (196, 24, 20), (18, 18, 18), (252, 252, 250), (252, 200, 30)
    for s in lay["stops"]:
        look = -s["away"]
        name = next((i for g, i in ways if g.distance(shapely.Point(s["at"] + s["away"] * 4)) < 1 and i), None)
        for side in (-1, 1):
            right = np.array([look[1], -look[0]])
            edge = None
            for d in np.arange(8, 60, 0.5):
                if taxi.distance(shapely.Point(s["at"] + right * side * d)) > 0.1:
                    edge = d
                    break
            if edge is None:
                continue
            panels = [(s["text"], red, white)] + ([(name, dark, yellow)] if name and side < 0 else [])
            board(s["at"] + right * side * (edge + 4.5), look, panels if side < 0 else panels[::-1])
    for r in j["runways"]:
        ends = [np.array([e["e"], e["n"]]) for e in r["ends"]]
        L = float(np.linalg.norm(ends[1] - ends[0]))
        for k in (0, 1):
            u = (ends[1 - k] - ends[k]) / L
            right = np.array([u[1], -u[0]])
            for left in range(1, int(L / 304.8) + 1):
                s = L - left * 304.8
                if s < 200:
                    continue
                at = ends[k] + u * s - right * 38
                if taxi.distance(shapely.Point(at)) < 3:
                    continue
                board(at, u, [(str(left), dark, white)], high=1.2)
    return cells


def build():
    j = json.loads((RAW / "air" / "mem_airport.json").read_text())
    b, fine, plans = hub(j)
    at = (HUB[0], 0, HUB[1])
    halls_ = [{"mesh": plain(b), "at": at, "reflect": False}, {"mesh": plain(fine), "at": at, "fine": True, "near": 700}]
    t, tf, more = terminal(j)
    at = (TERMINAL[0], 0, TERMINAL[1])
    meshes = [{"mesh": plain(t), "at": at, "reflect": False}, {"mesh": plain(tf), "at": at, "fine": True, "near": 700}]
    # Areas load by the distance to their middle, so the signs come in three groups from north to south.
    groups = {}
    for (_, row), (mesh, middle) in sorted(signs(j).items()):
        name = "north" if middle[1] > -10900 else "middle" if middle[1] > -12500 else "south"
        groups.setdefault(name, []).append({"mesh": plain(mesh), "at": (middle[0], 0, middle[1]), "fine": True, "near": 600})
    places = []
    halls = {h["name"]: h for h in j["hub_halls"]["items"]}
    def place(id_, name, detail, ring, base, top, basis="reconstructed"):
        places.append({"id": id_, "name": name, "detail": detail, "basis": basis, "ring": ring, "base": base - GAUGE_ZERO, "top": top - GAUGE_ZERO})
    r = np.reshape(halls["Secondary 25 sort hall (opened Oct 2024)"]["p"], (4, 2))
    place("airport-s25", "FedEx Secondary 25", "The newest working hall of the hub, opened in October 2024: 1.3 million square feet under seven curved roofs.", r, 76.5, 111)
    r = np.reshape(next(h for h in j["hub_halls"]["items"] if h["name"].startswith("Secondary 26 sort"))["p"], (4, 2))
    place("airport-s26", "FedEx Secondary 26", "The next hall, roofed in early 2026 and still being fitted out.", r, 76.5, 110)
    c = np.array(j["ramp_tower"]["centre"])
    place("airport-ramp-tower", "FedEx ramp tower", "From here aircraft are talked to their stands between the halls.", c + np.array([(-6, -6), (6, -6), (6, 6), (-6, 6)]), 77, 121)
    c = np.array(j["control_tower"]["centre"])
    ring = [tuple(c + 12 * np.array([np.cos(a), np.sin(a)])) for a in np.linspace(0, 2 * np.pi, 13)[:-1]]
    place("airport-tower", "Memphis control tower", "336 feet to the tips of its aerials, one of the tallest control towers in the country.", ring, 86, 189)
    for roof in j["terminal_roof"]["roofs"]:
        (e0, e1), (n0, n1) = roof["e"], roof["n"]
        place(f"airport-terminal-{roof['name'].lower()}", "Passenger terminal", "Concrete umbrellas on slender stems, which Memphis calls the martini glasses. Since August 2026 the airport is named after Frederick W. Smith, who founded FedEx.", [(e0, n0), (e1, n0), (e1, n1), (e0, n1)], 90, 109)
    place("airport-concourse-b", "Concourse B", "All airlines leave from this Y-shaped concourse, which reopened after its rebuilding in February 2022.", np.reshape(j["buildings"][45]["rings"][0], (-1, 2)) / 10, 91, 110)
    way, way_fine, houses = crossings.build()
    at = (crossings.AT[0], 0, crossings.AT[1])
    under = [dict(id="airport-tunnel", name="Winchester Road tunnel", detail="Runway 18C/36C and two taxiways cross over the road here, on a roof a thousand feet long.", basis="reconstructed", ring=list(crossings.lid().exterior.coords)[:4], base=19.8, top=29.2)]
    under += [dict(id=f"airport-bridge-{k}", name="Taxiway bridge", detail="Jets on their way to and from the runways cross Winchester Road here.", basis="reconstructed", ring=d, base=f, top=31.5) for k, (d, f, _) in crossings.DECKS.items()]
    save_area("airport.road", [{"mesh": plain(way), "at": at, "reflect": False}, {"mesh": plain(way_fine), "at": at, "fine": True, "near": 400}], under, reach=5200)
    at_hub = [p for p in places if p["id"].startswith(("airport-s2", "airport-ramp"))]
    save_area("airport", meshes, [p for p in places if p not in at_hub], reach=6500)
    save_area("airport.hub", halls_, at_hub, reach=6500)
    for name, group in groups.items():
        save_area(f"airport.signs.{name}", group)
    save_replaced("airport", [*plans, *more, *houses, *[np.reshape(b_["rings"][0], (-1, 2)) / 10 for b_ in j["buildings"] if b_["i"] in (11, 31, 32)]])
