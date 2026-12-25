"""Mud Island terminal, 1982, by Roy P. Harrover: a stack of tan concrete terraces where the footbridge lands, wings with
roof terraces around the head of the model river, and a pavilion with a sloping roof at the end of each.

Plan points are (east, north) in the scene, heights are scene heights. Corners and levels come from the 2017 lidar, the
order of parapets, slots and glass from an aerial photograph taken from the river.
"""
import numpy as np
from shapely.geometry import Polygon

from .kit import *

T = Frame(147.1, 488.6, -17.4)  # u along the bridge, away from the river
FLOOR = [z - NAVD for z in (72.45, 76.65, 80.9, 85.4, 89.93)]
HEAD = 93.85 - NAVD
RISE, DROP = 1.05, 1.65  # a parapet band reaches this far above and below its floor
CONC = (188, 166, 136)
DARK = (120, 104, 86)
PAVE = (142, 116, 106)
conc = dict(color=CONC, mat=CONCRETE)

BODY = [(-4.2, -10.6), (4.4, -11.0), (28, -10.8), (37.5, -5.3), (37.5, 3.2), (28, 10.8), (-4.2, 10.6), (-11, 3.8), (-11, -3.6)]
# Roof terraces of the wings, outer corners first, then the side of the court.
NORTH_WING = [(110.6, 534.4), (153.7, 520.8), (160.6, 508.7), (156.6, 495.4), (185, 487), (187, 480), (196.3, 479.4), (199.4, 490.6), (194.4, 499.4), (180.6, 503.7), (172.5, 520), (152.5, 526.9), (110.6, 538.9)]
SOUTH_WING = [(130, 450), (135.6, 441), (142, 443), (143, 445.4), (165, 457), (180, 452.5), (188.7, 457.5), (191, 469), (183, 474), (150, 482), (148.6, 473.7), (146.9, 465), (133.7, 458.2), (130, 458.6), (100, 470.4), (101.9, 458.7)]
SOUTH_ROOF = [(77.5, 466.9), (89.4, 471.9), (100.2, 451.2), (88.7, 445.6)]  # low side first
NORTH_ROOF = [(84.8, 538), (97, 543.7), (107.6, 523), (95.4, 517.8)]


def slot(b, ring, low, high, part, back=1.6, **kw):
    """A dark band of glass set back under the parapet above."""
    walls(b, grow(ring, -back), low, high, part=part, color=(66, 60, 54), ao=0.55, **kw)


def terrace(b, ring, floor_, skip=(), rise=RISE, drop=DROP, deck=PAVE, soffit=True, thick=0.3):
    """One floor with its parapet band. skip: edges that touch another part of the building."""
    r = ccw(ring)
    walls(b, r, floor_ - drop, floor_ + rise, skip=skip, **conc)
    inner = grow(r, -thick)
    for i, (p, q) in enumerate(zip(inner, np.roll(inner, -1, 0))):
        if i in skip:
            continue
        b.wall((q[0], -q[1]), (p[0], -p[1]), floor_, floor_ + rise, color=CONC, mat=CONCRETE, ao=0.8)
        j = (i + 1) % len(r)
        quad(b, [up(r[i], floor_ + rise), up(r[j], floor_ + rise), up(inner[j], floor_ + rise), up(inner[i], floor_ + rise)], color=(204, 184, 154), mat=CONCRETE)
    floor(b, Polygon(r), floor_, color=deck, mat=BRICK if deck == PAVE else CONCRETE)
    if soffit:
        b.prism(Polygon(r), floor_ - drop, floor_ - drop + 0.01, bottom=True, top=False, color=DARK, mat=CONCRETE, ao=0.45)


def edge_at(ring, *points):
    """Numbers of the edges of a ring (in the order arch.ccw gives them) whose middle lies nearest to the points."""
    r = ccw(ring)
    m = (r + np.roll(r, -1, 0)) / 2
    return tuple(int(np.argmin(np.linalg.norm(m - np.asarray(p), axis=1))) for p in points)


def tower(b, fine):
    ring = T.ring(*BODY)
    glass = b.glazing(1.5, 2.0, 1.42, 1.94, recess=0.1, mull=(0.75, 0), bar=0.05, frame=(54, 48, 42), glass=(30, 34, 34), mirror=0.35, blinds=0.2, level=0.012, use=CIVIC, cool=0.3)
    doors = b.glazing(1.1, 2.6, 1.0, 2.4, recess=0.08, mull=(0.5, 0), bar=0.09, frame=(112, 40, 34), glass=(24, 22, 22), mirror=0.2, blinds=0.0, level=0.014, use=CIVIC, cool=0.2)
    for k, z in enumerate(FLOOR[1:]):
        terrace(b, ring, z, deck=(150, 142, 126) if k == 3 else PAVE)
        slot(b, ring, FLOOR[k] + (RISE - 0.3 if k else -0.6), z - DROP, glass if k else doors, back=1.7 if k else 2.6)
    # four slabs that carry it, open boxes at the top
    for u in (0.0, 29.4):
        for s in (-1, 1):
            v0, v1 = sorted((s * 11.0, s * 13.7))
            r = T.rect(u - 4.2, v0, u + 4.2, v1)
            walls(b, r, 70 - NAVD, 94.25 - NAVD, **conc)
            inner = grow(r, -0.3)
            for p, q in zip(inner, np.roll(inner, -1, 0)):
                b.wall((q[0], -q[1]), (p[0], -p[1]), 93.2 - NAVD, 94.25 - NAVD, color=DARK, mat=CONCRETE, ao=0.5)
            b.prism(Polygon(ccw(r)).difference(Polygon(inner)), 94.24 - NAVD, 94.25 - NAVD, color=(196, 178, 150), mat=CONCRETE)
            b.prism(Polygon(inner), 93.15 - NAVD, 93.2 - NAVD, color=(58, 54, 50), mat=METAL, ao=0.5)
            for du in (-2.8, 2.6):  # aerials
                fine.tube([T.at(u + du, (v0 + v1) / 2, 93.3 - NAVD), T.at(u + du, (v0 + v1) / 2, 97.4 - NAVD)], [0.05, 0.03], sides=5, color=(70, 68, 64), mat=METAL)
    # the hall under the bridge roof: glass between slender posts, a thin slab on top
    hall = b.glazing(1.7, 3.6, 1.6, 3.4, recess=0.04, mull=(0, 1.1), bar=0.07, frame=(92, 80, 66), glass=(34, 38, 38), mirror=0.25, blinds=0.0, level=0.01, use=CIVIC, cool=0.0)
    z = FLOOR[4]
    walls(b, T.ring((-2.6, -7.8), (3.0, -7.8), (3.0, 7.8), (-2.6, 7.8), (-6.4, 3.0), (-6.4, -3.0)), z, HEAD - 0.4, part=hall, color=(96, 84, 70))
    slab(b, T.ring((-4.4, -11.0), (4.2, -11.0), (4.2, 11.0), (-4.4, 11.0)), HEAD - 0.42, HEAD, bottom=True, color=(134, 128, 124), mat=CONCRETE)
    # roof of the bridge, carried on over the deck to meet the footbridge
    slab(b, T.rect(4.0, -5.0, 39.6, 3.2), HEAD - 0.3, HEAD, bottom=True, color=(126, 122, 118), mat=CORRUGATED)
    for u in np.arange(8.0, 38, 4.2):
        for v in (-4.6, 2.8):
            b.beam(T.at(u, v, z), T.at(u, v, HEAD - 0.3), 0.22, 0.22, up=(1, 0, 0), color=(104, 82, 56), mat=PAINT)
    for v in (-4.6, 2.8):
        b.beam(T.at(4.0, v, HEAD - 0.45), T.at(39.4, v, HEAD - 0.45), 0.2, 0.3, color=(104, 82, 56), mat=PAINT)
        railing(fine, [(*T(4.0, v), z), (*T(37.4, v), z)], h=1.1, post=2.1, kind="bars", color=(140, 34, 46))
    # steps in front of the doors
    front = T.ring((-12.2, -4.4), (-4.4, -11.6), (6, -11.6), (6, 11.4), (-4.4, 11.4), (-12.2, 4.6))
    for k in range(4):
        slab(b, grow(front, 0.42 * (3 - k)), 71 - NAVD, FLOOR[0] - 0.45 + 0.15 * k, color=(168, 146, 118), mat=CONCRETE)


def wings(b, fine):
    """Two storeys under each roof terrace: glass towards the court, plain walls towards the lawn."""
    glass = b.glazing(1.5, 2.0, 1.42, 1.94, recess=0.1, mull=(0.75, 0), bar=0.05, frame=(54, 48, 42), glass=(30, 34, 34), mirror=0.35, blinds=0.2, level=0.012, use=CIVIC, cool=0.3)
    shop = b.glazing(1.25, 2.5, 1.12, 2.3, recess=0.06, mull=(0.56, 1.15), bar=0.06, frame=(214, 212, 204), glass=(34, 38, 40), mirror=0.2, blinds=0.5, level=0.012, use=CIVIC, cool=0.5)
    z1, z2 = FLOOR[1], FLOOR[2]
    for ring, court, hidden in (
        (NORTH_WING, [(157.1, 514.7), (158.6, 502)], [(170, 491), (186, 483), (191, 480)]),
        (SOUTH_WING, [(147.7, 469.3), (140.3, 461.6), (131.8, 458.4)], [(166, 478), (149.4, 478), (187, 471)]),
    ):
        r = ccw(ring)
        open_, joined = edge_at(ring, *court), edge_at(ring, *hidden)
        terrace(b, ring, z2, skip=joined, soffit=False)
        for i, (p, q) in enumerate(zip(r, np.roll(r, -1, 0))):
            a, c = (p[0], -p[1]), (q[0], -q[1])
            if i in joined:  # mostly inside the tower, but open to a glance from below the bridge
                b.wall(a, c, 68 - NAVD, z2, **conc)
                continue
            if i not in open_:
                b.wall(a, c, 68 - NAVD, z2 - DROP, **conc)
                continue
            d = (q - p) / np.linalg.norm(q - p)
            o = np.array([d[1], -d[0]])
            pp, qq = p - o * 1.6, q - o * 1.6
            back = (pp[0], -pp[1]), (qq[0], -qq[1])
            b.wall(*back, z1 + RISE - 0.3, z2 - DROP, part=glass, color=(66, 60, 54), ao=0.55)
            b.wall(*back, FLOOR[0] - 0.9, z1 - DROP, part=shop, color=(96, 84, 70), ao=0.6)
            b.wall(a, c, z1 - DROP, z1 + RISE, **conc)
            for lo, face in ((z1 + RISE, 1), (z1 - DROP, -1), (z2 - DROP, -1)):
                q4 = [up(p, lo), up(q, lo), up(qq, lo), up(pp, lo)]
                quad(b, q4 if face > 0 else q4[::-1], color=CONC if face > 0 else DARK, mat=CONCRETE, ao=1.0 if face > 0 else 0.45)
            for t in (0.0, 1.0):  # solid ends of the slots
                e, back_ = p + (q - p) * t, pp + (qq - pp) * t
                q4 = [up(e, 71 - NAVD), up(back_, 71 - NAVD), up(back_, z2 - DROP), up(e, z2 - DROP)]
                quad(b, q4, **conc)
                quad(b, q4[::-1], **conc)
            n = max(2, int(np.linalg.norm(q - p) / 6.5))
            for k in range(1, n):
                m = p + (q - p) * k / n - o * 0.9
                b.box(up(m, (FLOOR[0] - 1 + z1 - DROP) / 2), (0.6, z1 - DROP - FLOOR[0] + 1, 0.6), yaw=float(np.arctan2(-d[1], d[0])), color=CONC, mat=CONCRETE)
    # stair heads, planters and lamps on the terraces
    for (e, n), size in (((192, 484), (5.2, 1.4, 4.0)), ((187.5, 466.6), (5.0, 1.4, 5.0))):
        b.box((e, 80.9 - NAVD + 1.5, -n), (size[0], 3.0, size[2]), yaw=np.radians(17.4), color=CONC, mat=CONCRETE)
    for e, n in ((166, 514), (171, 506), (180, 497), (160, 462), (150, 456), (172, 458)):
        lamp_post(fine, (e, n), 80.9 - NAVD, h=3.0, globe=0.22, kcd=0.45, color=(30, 31, 32))
    for e, n, turn in ((112, 462.4, 0.36), (119, 459.6, 0.36), (125, 457.3, 0.36), (178, 509, 1.1), (165, 519, -0.3)):
        fine.box((e, 81.2 - NAVD, -n), (2.6, 0.62, 0.9), yaw=turn, color=(196, 158, 92), mat=WOOD)


def pavilion(b, fine, roof, base):
    """A square room with a roof that rises from the river towards the terrace, glass under a deep tan band."""
    lo, hi = 78.2 - NAVD, 82.0 - NAVD
    w, n, e, s = [np.array(p, float) for p in roof]  # w to s is the low side over the river, n to e the high one
    glass = b.glazing(1.6, 4.2, 1.5, 4.1, recess=0.06, mull=(0, 0), bar=0.06, frame=(58, 50, 42), glass=(26, 30, 32), mirror=0.45, blinds=0.1, level=0.012, use=CIVIC, cool=0.2)
    run, wide = np.linalg.norm(n - w), np.linalg.norm(s - w) * 0.62
    quad(b, [up(w, lo), up(s, lo), up(e, hi), up(n, hi)], uv=[(0, 0), (wide, 0), (wide, run), (0, run)], color=(98, 102, 102), mat=CORRUGATED)
    ring = ccw([w, n, e, s])
    across = np.linalg.inv(np.stack([n - w, s - w], 1))
    height = lambda p: lo + (hi - lo) * float(np.clip(np.round((across @ (p - w))[0], 1), 0, 1))
    deep = 1.35
    for p, q in zip(ring, np.roll(ring, -1, 0)):
        hp, hq = height(p), height(q)
        quad(b, [up(p, hp - deep), up(q, hq - deep), up(q, hq + 0.14), up(p, hp + 0.14)], uv=[(0, 0), (9, 0), (9, 1.4), (0, 1.4)], **conc)
        t = (q - p) / np.linalg.norm(q - p)
        o = np.array([t[1], -t[0]])
        a, c = p - o * 0.22, q - o * 0.22
        quad(b, [up(q, hq + 0.14), up(p, hp + 0.14), up(a, hp + 0.14), up(c, hq + 0.14)][::-1], color=(210, 192, 164), mat=CONCRETE)
        level = min(hp, hq) - deep
        if max(hp, hq) - level > deep + 0.5:  # the sides under the slope: solid at the high end, glass at the low one
            low, high = (p, q) if hp < hq else (q, p)
            split = low + (high - low) * 0.5
            seg = [(p, split), (split, q)] if hp < hq else [(p, split), (split, q)]
            for (g, h), is_glass in zip(seg, (True, False) if hp < hq else (False, True)):
                g2, h2 = g - o * 0.35, h - o * 0.35
                yg, yh = height(g) - deep, height(h) - deep
                if is_glass:
                    b.wall((g2[0], -g2[1]), (h2[0], -h2[1]), base + 0.9, min(yg, yh), part=glass, color=(60, 52, 44), ao=0.7)
                    quad(b, [up(g2, min(yg, yh)), up(h2, min(yg, yh)), up(h2, yh), up(g2, yg)], color=(60, 52, 44), ao=0.6)
                    b.wall((g2[0], -g2[1]), (h2[0], -h2[1]), base - 6, base + 0.9, **conc)
                else:
                    quad(b, [up(g, base - 6), up(h, base - 6), up(h, yh), up(g, yg)], uv=[(0, 0), (6, 0), (6, 9), (0, 9)], **conc)
                    m = split - o * 0.26
                    b.box(up(m, (base - 6 + height(split) - deep) / 2), (0.5, height(split) - deep - base + 6, 0.5), yaw=float(np.arctan2(-t[1], t[0])), skip=("+y", "-y"), **conc)
        elif hp < (lo + hi) / 2:  # towards the river
            g, h = p - o * 0.5, q - o * 0.5
            b.wall((g[0], -g[1]), (h[0], -h[1]), base + 0.9, level, part=glass, color=(60, 52, 44), ao=0.7)
            b.wall((p[0], -p[1]), (q[0], -q[1]), base - 6, base + 0.9, **conc)
            quad(b, [up(p, base + 0.9), up(q, base + 0.9), up(h, base + 0.9), up(g, base + 0.9)], **conc)
        else:
            b.wall((p[0], -p[1]), (q[0], -q[1]), base - 1, level, **conc)
    for p in (w, s):
        m = p + (np.mean(ring, 0) - p) / np.linalg.norm(np.mean(ring, 0) - p) * 0.55
        b.box(up(m, (base - 1 + lo - deep) / 2), (0.8, lo - deep - base + 1.2, 0.8), yaw=np.radians(26), color=CONC, mat=CONCRETE)


def build():
    b, fine = MeshBuilder("terminal"), MeshBuilder("terminal-fine")
    b.ground = fine.ground = 71.6 - NAVD
    tower(b, fine)
    wings(b, fine)
    pavilion(b, fine, SOUTH_ROOF, 71.6 - NAVD)
    pavilion(b, fine, NORTH_ROOF, 71.6 - NAVD)
    # light strips along both short edges of the north roof, the terrace triangles behind both roofs
    w, n, e, s = [np.array(p, float) for p in NORTH_ROOF]
    lo, hi = 78.2 - NAVD, 82.0 - NAVD
    for p, q, d in ((w, n, (s - w)), (s, e, (w - s))):
        d = d / np.linalg.norm(d)
        a, c = p + d * 0.5 + (q - p) * 0.03, p + d * 0.5 + (q - p) * 0.97
        ya, yc = lo + (hi - lo) * 0.03 + 0.05, lo + (hi - lo) * 0.97 + 0.05
        pts = [up(a, ya), up(c, yc), up(c + d * 1.3, yc), up(a + d * 1.3, ya)]
        if np.cross(np.subtract(pts[1], pts[0]), np.subtract(pts[2], pts[0]))[1] < 0:
            pts = pts[::-1]
        quad(b, pts, color=(150, 182, 206), mat=GLASS)
    for tri in ([(89.4, 471.9), (100, 470.4), (101.9, 458.7), (100.2, 451.2)], [(97, 543.7), (110.6, 538.9), (110.6, 534.4), (107.6, 523)]):
        terrace(b, tri, FLOOR[2], skip=edge_at(tri, (101, 464.5) if tri[0][1] < 500 else (110.6, 536.6)), soffit=False)
        r = ccw(tri)
        for p, q in zip(r, np.roll(r, -1, 0)):
            b.wall((p[0], -p[1]), (q[0], -q[1]), 70 - NAVD, FLOOR[2] - DROP, **conc)
    # sun roof beside the north pavilion
    p = [(100.6, 548.6), (116.4, 543.8), (117.2, 540.6), (101.2, 545.4)]
    hip(b, p, 75.4 - NAVD, 0.9, over=0.3, color=(38, 128, 118), mat=CORRUGATED)
    under(b, Polygon(p).buffer(0.3, join_style="mitre"), 75.4 - NAVD, color=(70, 104, 98), mat=PAINT, ao=0.7)
    for q in p:
        b.beam(up(q, 71 - NAVD), up(q, 75.4 - NAVD), 0.14, 0.14, up=(1, 0, 0), color=(200, 198, 190), mat=PAINT)
    return b, fine
