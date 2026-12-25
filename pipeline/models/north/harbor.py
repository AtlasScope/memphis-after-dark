"""Mud Island: Harbor Town's square with its inn, shops and school, and the show houses at the main gate.

The other houses of Harbor Town come from the city's general buildings, which know its porches and colours.
"""
import numpy as np
import shapely

from kit import *  # noqa: F403

PAINTED = (226, 216, 194)  # the inn's painted brick
WARM = (162, 88, 66)
BOTTLE = (36, 80, 74)  # cast iron, shutters, window frames
SEA = (112, 172, 162)  # metal roofs over the corners
SHINGLE = (124, 119, 114)
TRIM = (238, 235, 226)
WHITE = {"color": (236, 234, 226), "mat": PAINT}
IRON = {"color": (30, 32, 34), "mat": PAINT}


def coped(b, F, u, v0, v1, y, h):
    """White parapet over a gable end: two sloping copings that meet at the ridge."""
    m = (v0 + v1) / 2
    for v in (v0, v1):
        b.beam(F.at(u, v, y + 0.2), F.at(u, m, y + h + 0.25), 0.5, 0.4, caps=True, color=TRIM, mat=STONE)


def dormer(b, F, u, v, y, w, h, back, part, up_v=1):
    """Small gabled window standing on a roof whose eave lies on the side up_v (+1: v rises towards the eave)."""
    side = "n" if up_v > 0 else "s"
    face = Face(F, side, v)
    a, c = face.span(u - w / 2, u + w / 2)
    n = np.asarray(F.v) * up_v
    ra, rc = a - n * back, c - n * back
    for p, q in ((c, rc), (ra, a)):
        front(b, [p, q], y, y + h, color=SHINGLE)
    front(b, [a, c], y, y + h, part=part, rows=1, cols=1, **WHITE)
    m = (np.asarray(a) + c) / 2
    t = (np.asarray(c) - a) / w
    o = 0.22
    p = [up(a - t * o + n * o, y + h - 0.12), up(m + n * o, y + h + 0.75), up(c + t * o + n * o, y + h - 0.12)]
    r = [up(a - t * o - n * back, y + h - 0.12), up(m - n * (back + 0.9), y + h + 0.75), up(c + t * o - n * back, y + h - 0.12)]
    b.flat([*p, *r], [(0, 1, 4, 3), (1, 2, 5, 4)], color=SHINGLE)
    b.flat([up(a, y + h), up(c, y + h), up(m, y + h + 0.68)], [(0, 1, 2)], **WHITE)


def shops_row(S, id, name, detail, center, v0, v1, halves, street, signs, dormers):
    """Shops with two floors of flats over them: two gabled halves and a low glass link, galleries at the back."""
    F = S.frame(*center, -10.0)
    g = level(73.3)
    b, f = S.on(g)
    y = lambda k: g + k
    brick = {"color": WARM, "mat": BRICK}
    stone = {"color": TRIM, "mat": STONE}
    shop = b.glazing(bay=6.4, storey=4.2, w=5.0, h=3.1, lift=-0.25, recess=0.25, mull=(1.25, 2.35), bar=0.07, frame=BOTTLE, glass=(46, 56, 56), mirror=0.12, blinds=0.0, use=SHOP, shop=True, level=0.035, cool=0.25, seed=0.31)
    flat = b.glazing(bay=3.2, storey=2.85, w=1.5, h=1.75, recess=0.16, mull=(0.75, 0.88), bar=0.06, frame=(236, 234, 226), glass=(52, 62, 66), mirror=0.22, blinds=0.55, use=FLATS, seed=0.33)
    small = b.glazing(bay=1.4, storey=1.5, w=0.95, h=1.2, recess=0.05, mull=(0.48, 0.6), bar=0.07, frame=(240, 238, 230), glass=(52, 62, 66), mirror=0.2, blinds=0.5, use=FLATS, seed=0.35)
    fronts = 0 if street == "s" else 2
    line = v0 if street == "s" else v1
    face = Face(F, street, line, brick)
    back = Face(F, "n" if street == "s" else "s", v1 if street == "s" else v0, brick)
    for u0, u1 in halves:
        q = F.rect(u0, v0, u1, v1)
        n = int(round((u1 - u0) / 6.4))
        for i in range(4):
            e = [q[i], q[(i + 1) % 4]]
            on, long_ = i == fronts, i in (0, 2)
            front(b, e, g - 1.5, y(0.35), **stone)
            front(b, e, y(0.35), y(4.3), part=shop if on else flat if long_ else 0, cols=n if on else 2 * n, rows=1, **brick)
            front(b, e, y(4.3), y(4.75), **stone)
            front(b, e, y(4.75), y(10.45), part=flat, rows=2, cols=2 * n if long_ else 4, **brick)
            if long_:
                ledge(b, e, y(10.1), y(10.5), 0.28, **stone)
        gable(b, q, y(10.45), 4.75, over=0.42, thick=0.22, wall=(WARM, BRICK), color=SHINGLE)
        m = (v0 + v1) / 2
        for u, side in ((u0, "w"), (u1, "e")):
            coped(b, F, u, v0, v1, y(10.45), 4.75)
            end = Face(F, side, u)
            for s in (-1.0, 1.0):
                pane3(b, end, m + s, y(11.6), 0.95, 1.2, small, brick)
        for k in range(n + 1):
            s = u0 + (u1 - u0) * k / n
            s0, s1 = np.clip((s - 0.42, s + 0.42), u0, u1)
            face.pier(b, s0, s1, g - 0.4, y(4.3), 0.2, **brick)
            f.box(face.at((s0 + s1) / 2, y(3.1), 0.36), (0.2, 0.42, 0.2), yaw=F.heading, color=(255, 214, 158), mat=LAMP, light=0.55, prog=WITH_LAMPS)
        for k in range(n):
            s = u0 + (u1 - u0) * (k + 0.5) / n
            if (k + int(u0)) % 3 != 1:
                a, c = face.span(s - 2.5, s + 2.5, 0.02)
                awning(b, a, c, y(3.9), out=1.5, drop=0.8, color=((40, 78, 66), (118, 36, 44), (206, 196, 172), (52, 66, 92))[(k * 5 + int(abs(u0))) % 4])
            if dormers:
                dormer(b, F, s, line - 1.7, y(11.35), 1.7, 1.7, 2.6, small, 1)
            # Iron balconies under every second pair of windows.
            if k % 2 == 0:
                for h in (4.75, 7.6):
                    b.box(face.at(s, y(h + 0.06), 0.45), (3.6, 0.12, 0.9), yaw=F.heading, **IRON)
                    pts = [face.plan(s - 1.8, 0.0), face.plan(s - 1.8, 0.88), face.plan(s + 1.8, 0.88), face.plan(s + 1.8, 0.0)]
                    railing(f, [(*p, y(h + 0.12)) for p in pts], h=1.0, color=IRON["color"], step=0.2)
        # Galleries along the back: white decks on posts, stairs in white boxes at the ends.
        for h in (4.6, 7.45, 10.3):
            back.ledge(b, u0, u1, y(h - 0.2), y(h), 2.0, **WHITE)
        for k in range(2 * n + 1):
            s = u0 + (u1 - u0) * k / (2 * n)
            b.box(back.at(np.clip(s, u0 + 0.1, u1 - 0.1), y(5.15), 1.88), (0.2, 10.3, 0.2), yaw=F.heading, **WHITE)
        for h in (4.6, 7.45):
            railing(f, [(*back.plan(u0, 1.9), y(h)), (*back.plan(u1, 1.9), y(h))], h=1.0, color=(232, 230, 222), step=0.3)
    lo, hi = halves[0][1], halves[1][0]
    for s in (halves[0][0] + 4.0, (lo + hi) / 2, halves[1][1] - 4.0):
        box = [back.plan(s - 2.8, 0.0), back.plan(s + 2.8, 0.0), back.plan(s + 2.8, 4.0), back.plan(s - 2.8, 4.0)]
        q = ccw(box)
        front(b, [*q, q[0]], g - 1.0, y(10.6), color=(228, 225, 216), mat=PAINT)
        lid(b, q, y(10.6), color=(208, 206, 198))
    q = F.rect(lo, v0 + 1.4, hi, v1 - 1.4)
    link = b.glazing(bay=1.6, storey=3.4, w=1.55, h=3.2, recess=0.03, mull=(0, 2.2), bar=0.06, frame=BOTTLE, glass=(52, 66, 64), mirror=0.3, blinds=0.0, use=SHOP, level=0.02, cool=0.2, seed=0.39)
    front(b, [*q, q[0]], g - 1.0, y(0.2), **stone)
    front(b, [*q, q[0]], y(0.2), y(7.0), part=link, rows=2, **WHITE)
    lid(b, q, y(7.0), color=(120, 128, 122))
    right = face.right
    for u, words, font, rgb, cap in signs:
        wide = text_length(words, cap, font, 700, 0.04)
        b.box(face.at(u, y(4.5), 0.1), (wide + 0.8, cap * 1.9, 0.2), yaw=F.heading, color=(34, 40, 40), mat=PAINT)
        f.text(words, face.at(u, y(4.5) - cap / 2, 0.21), right=right, cap=cap, font=font, weight=700, spacing=0.04, depth=0.06, color=rgb, mat=LAMP, light=0.1, prog=WITH_POWER)
    S.place(id, name, detail, F.rect(halves[0][0], v0 - 2.4, halves[1][1], v1 + 2.4), g, y(15.2))


def pane3(b, face, s, y, w, h, part, skin):
    """One window set on a wall that has none of its own."""
    a, c = face.span(s - w / 2 - 0.22, s + w / 2 + 0.22, 0.03)
    return front(b, [a, c], y - 0.15, y + h + 0.15, part=part, rows=1, cols=1, **skin)


def arcade(b, f, face, s0, s1, y, h, out, n, roof_rgb):
    """Pavement roof on cast-iron columns, open below."""
    a, c = face.span(s0, s1, out)
    d, e = face.span(s0, s1, 0.0)
    b.flat([up(a, y + h), up(c, y + h), up(e, y + h + 0.7), up(d, y + h + 0.7)], [(0, 1, 2, 3)], color=roof_rgb, mat=CORRUGATED)
    b.flat([up(a, y + h - 0.35), up(c, y + h - 0.35), up(e, y + h - 0.35), up(d, y + h - 0.35)], [(3, 2, 1, 0)], color=(214, 208, 192))
    b.beam(up(a, y + h - 0.18), up(c, y + h - 0.18), 0.22, 0.4, caps=True, color=BOTTLE, mat=PAINT)
    for p, q in ((d, a), (c, e)):
        b.flat([up(p, y + h - 0.35), up(q, y + h - 0.35), up(q, y + h + (0.0 if q is a else 0.7)), up(p, y + h + (0.7 if p is d else 0.0))], [(0, 1, 2, 3)], color=BOTTLE, mat=PAINT)
    for k in range(n + 1):
        p = face.plan(s0 + 0.2 + (s1 - s0 - 0.4) * k / n, out - 0.15)
        b.lathe([(0.2, -0.3), (0.2, 0.5), (0.11, 0.62), (0.09, h - 0.6), (0.17, h - 0.35)], center=up(p, y), sides=8, color=BOTTLE, mat=PAINT)
    for k in range(n):
        p = face.plan(s0 + (s1 - s0) * (k + 0.5) / n, out * 0.5)
        f.box(up(p, y + h - 0.42), (0.34, 0.12, 0.34), color=(255, 218, 164), mat=LAMP, light=0.9, prog=WITH_LAMPS)


def inn(S):
    """River Inn of Harbor Town: painted brick on four floors, green iron, a roof terrace towards the Mississippi."""
    F = S.frame(455.8, 1808.3, -10.0)
    g = level(73.1)
    b, f = S.on(g)
    y = lambda k: g + k
    wall = {"color": PAINTED, "mat": BRICK}
    trim = {"color": (232, 226, 210), "mat": STONE}
    ring = [F(*p) for p in ((-4.6, -11.4), (10.2, -11.4), (10.2, 10.2), (-4.8, 10.2), (-7.6, 7.4), (-7.6, -8.2))]
    low = b.glazing(bay=3.0, storey=4.0, w=1.9, h=2.7, lift=-0.1, recess=0.22, mull=(0.63, 1.9), bar=0.07, frame=BOTTLE, glass=(48, 56, 54), mirror=0.12, blinds=0.1, use=HOTEL, shop=True, level=0.03, cool=0.1, seed=0.51)
    room = b.glazing(bay=3.0, storey=3.4, w=1.35, h=2.1, recess=0.2, mull=(0.68, 0.7), bar=0.07, frame=BOTTLE, glass=(50, 60, 62), mirror=0.22, blinds=0.6, use=HOTEL, seed=0.53)
    n = len(ring)
    for i in range(n):
        e = [ring[i], ring[(i + 1) % n]]
        ln = float(np.hypot(*np.subtract(e[1], e[0])))
        cols = max(1, int(round(ln / 3.0)))
        front(b, e, g - 1.5, y(0.4), **trim)
        front(b, e, y(0.4), y(4.4), part=low, rows=1, cols=cols, **wall)
        front(b, e, y(4.4), y(4.8), **trim)
        front(b, e, y(4.8), y(15.0), part=room, rows=3, cols=cols, **wall)
        ledge(b, e, y(4.4), y(4.8), 0.12, **trim)
        front(b, e, y(15.0), y(15.9), **wall)
    sweep(b, ring, [(0.0, -0.9), (0.18, -0.75), (0.45, -0.35), (0.5, 0.0), (-0.35, 0.0), (-0.35, -0.9)], y=y(15.9), **trim)
    deck = F.rect(-6.9, -7.6, 0.6, 9.4)
    lid(b, ring, y(15.0), color=(214, 212, 206))
    # Raised corners: the lift and stair over the middle, a green-roofed one over the entrance.
    for r, h, rgb in ((F.rect(1.0, 1.6, 10.0, 8.4), 18.2, None), (F.rect(4.4, -11.2, 10.0, -7.4), 17.0, SEA)):
        q = ccw(r)
        front(b, [*q, q[0]], y(14.9), y(h), color=PAINTED, mat=BRICK)
        if rgb:
            hip(b, r, y(h), 1.5, over=0.5, color=rgb, mat=CORRUGATED)
        else:
            roof(b, q, y(h - 0.6), parapet=0.6, wall=PAINTED, color=(206, 204, 198), mat=BRICK)
    # Shutters and iron balconies.
    for side, line, centres in (("w", -7.6, (-6.6, -3.6, -0.6, 2.4, 5.4)), ("s", -11.4, (-3.0, 0.0, 3.0, 6.0, 8.8))):
        face = Face(F, side, line)
        for k, s in enumerate(centres):
            for h in (4.8, 8.2, 11.6):
                if (k + int(h)) % 2:
                    for ds in (-1.0, 1.0):
                        f.box(face.at(s + ds, y(h + 1.75), 0.04), (0.55 if side == "s" else 0.08, 2.15, 0.08 if side == "s" else 0.55), yaw=F.heading, color=BOTTLE, mat=PAINT)
                else:
                    b.box(face.at(s, y(h + 0.35), 0.5), (2.5 if side == "s" else 1.0, 0.12, 1.0 if side == "s" else 2.5), yaw=F.heading, **IRON)
                    pts = [face.plan(s - 1.25, 0.0), face.plan(s - 1.25, 0.95), face.plan(s + 1.25, 0.95), face.plan(s + 1.25, 0.0)]
                    railing(f, [(*p, y(h + 0.41)) for p in pts], h=1.0, color=IRON["color"], step=0.13)
    arcade(b, f, Face(F, "w", -7.6), -8.0, 7.2, y(0), 4.0, 3.6, 5, BOTTLE)
    # Hanging canopy over the doors: green frame, white board, the inn's round seals.
    s_ = Face(F, "s", -11.4)
    b.box(s_.at(3.4, y(4.75), 1.25), (8.4, 1.2, 2.5), yaw=F.heading, color=(58, 86, 82), mat=PAINT)
    board_ = Face(F, "s", -13.92)
    right = s_.right
    plate(b, shapely.box(-2.5, -0.46, 2.5, 0.46), board_.at(3.4, y(4.75)), right, depth=0.04, color=(242, 240, 232), mat=LAMP, light=0.05, prog=WITH_POWER)
    f.text("River Inn", board_.at(3.4, y(4.47), 0.05), right=right, cap=0.56, font="cinzel", weight=700, spacing=0.02, depth=0.03, color=(26, 30, 32), mat=PAINT)
    for s in (3.4 - 3.35, 3.4 + 3.35):
        plate(b, shapely.box(-0.55, -0.46, 0.55, 0.46), board_.at(s, y(4.75)), right, depth=0.04, color=(242, 240, 232), mat=LAMP, light=0.05, prog=WITH_POWER)
        ring_ = shapely.Point(0, 0).buffer(0.38, quad_segs=5)
        plate(f, ring_, board_.at(s, y(4.75), 0.05), right, depth=0.02, color=(24, 112, 74), mat=PAINT)
        f.text("RI", board_.at(s, y(4.6), 0.075), right=right, cap=0.3, font="cinzel", weight=700, depth=0.02, color=(240, 240, 232), mat=PAINT)
    for k in range(4):
        f.box(s_.at(0.4 + 2.0 * k, y(4.13), 1.3), (0.24, 0.04, 0.24), yaw=F.heading, color=(255, 226, 178), mat=LAMP, light=1.6, prog=WITH_LAMPS)
        a = s_.at(-0.5 + 2.6 * k, y(5.3), 2.4)
        f.beam(a, s_.at(-0.5 + 2.6 * k, y(7.0), 0.05), 0.04, 0.04, color=(50, 60, 60), mat=METAL)
    doors = b.glazing(bay=1.2, storey=2.9, w=1.12, h=2.75, recess=0.12, mull=(0.37, 0.55), bar=0.07, frame=(168, 98, 46), glass=(86, 70, 50), mirror=0.1, blinds=0.0, use=HOTEL, level=0.05, cool=0.0, seed=0.57)
    s_.pier(b, 4.4, 7.2, y(0.05), y(3.8), 0.1, color=(160, 92, 44), mat=WOOD)
    Face(F, "s", -11.52).wall(b, 4.6, 7.0, y(0.05), y(2.95), part=doors, rows=1, cols=2, color=(160, 92, 44), mat=WOOD)
    f.text("50", s_.at(7.9, y(2.55), 0.02), right=right, cap=0.2, font="cinzel", weight=700, depth=0.03, color=(190, 150, 70), mat=METAL)
    # Roof terrace: planters, coloured umbrellas, strings of lamps.
    railing(f, [(*p, y(15.9)) for p in (F(-7.4, -8.0), F(-7.4, 7.2), F(-4.7, 9.9))], h=0.7, color=IRON["color"], step=0.2)
    lid(b, deck, y(15.12), color=(168, 142, 112), mat=WOOD)
    b.prism(shapely.Polygon(ccw(F.rect(-7.0, -10.4, 1.5, -2.4))), y(17.9), y(18.1), bottom=True, color=(240, 238, 232), mat=PAINT)
    for u in (-6.6, 1.2):
        for v in (-8.0, -2.8):
            b.box(F.at(u, v, y(16.5)), (0.16, 2.9, 0.16), yaw=F.heading, **WHITE)
    for k, (u, v) in enumerate(((-5.2, 0.4), (-2.0, 1.6), (-5.0, 4.0), (-1.8, 5.2), (-4.4, 7.4))):
        f.tube([F.at(u, v, y(15.1)), F.at(u, v, y(17.5))], 0.03, sides=5, color=(120, 100, 80), mat=WOOD)
        f.lathe([(1.35, 0.0), (0.0, 0.55)], center=F.at(u, v, y(17.0)), sides=8, color=((196, 60, 54), (232, 186, 66), (44, 120, 116))[k % 3])
        f.lathe([(0.42, 0.0), (0.42, 0.05), (0.0, 0.05)], center=F.at(u, v, y(15.85)), sides=8, color=(90, 72, 58), mat=WOOD)
    for v in (0.0, 3.0, 6.0, 9.0):
        for k in range(7):
            u = -7.2 + 1.25 * k
            f.box(F.at(u, v, y(18.0 - 0.45 * np.sin(np.pi * k / 6))), (0.09, 0.12, 0.09), color=(255, 206, 140), mat=LAMP, light=1.1, prog=WITH_LAMPS)
    equipment(f, F.rect(-3.0, -11.0, 10.0, 10.0), y(15.0), seed=61, density=1.4, keep=[deck, F.rect(1.0, 1.6, 10.0, 8.4), F.rect(-7.0, -10.4, 1.5, -2.4), F.rect(4.4, -11.2, 10.0, -7.4)], big=False)
    S.place("mi-river-inn", "River Inn of Harbor Town", "A hotel of 28 rooms, opened in 2007, with a terrace on the roof for the sunset over the river.", ring, g, y(18.2))


def corner(S):
    """The block opposite the inn: brick, three floors, an iron arcade for the grill on the corner."""
    F = S.frame(447.7, 1768.0, -10.0)
    g = level(73.2)
    b, f = S.on(g)
    y = lambda k: g + k
    brick, trim = {"color": WARM, "mat": BRICK}, {"color": TRIM, "mat": STONE}
    ring = [F(*p) for p in ((-3.0, -12.0), (11.0, -12.0), (11.0, 12.0), (-2.6, 12.0), (-6.2, 8.6), (-6.2, -8.8))]
    low = b.glazing(bay=3.4, storey=3.9, w=2.6, h=2.9, lift=-0.2, recess=0.22, mull=(0.87, 2.0), bar=0.07, frame=BOTTLE, glass=(48, 56, 54), mirror=0.12, blinds=0.0, use=SHOP, shop=True, level=0.03, cool=0.1, seed=0.61)
    room = b.glazing(bay=3.4, storey=3.2, w=1.7, h=1.9, recess=0.18, mull=(0.85, 0.95), bar=0.07, frame=(236, 234, 226), glass=(50, 60, 62), mirror=0.22, blinds=0.55, use=FLATS, seed=0.63)
    n = len(ring)
    for i in range(n):
        e = [ring[i], ring[(i + 1) % n]]
        cols = max(1, int(round(float(np.hypot(*np.subtract(e[1], e[0]))) / 3.4)))
        front(b, e, g - 1.5, y(0.3), **trim)
        front(b, e, y(0.3), y(4.2), part=low, rows=1, cols=cols, **brick)
        front(b, e, y(4.2), y(4.7), **trim)
        front(b, e, y(4.7), y(11.1), part=room, rows=2, cols=cols, **brick)
        front(b, e, y(11.1), y(12.0), **brick)
    sweep(b, ring, [(0.0, -0.8), (0.16, -0.65), (0.4, -0.3), (0.45, 0.0), (-0.35, 0.0), (-0.35, -0.9)], y=y(12.0), **trim)
    lid(b, ring, y(11.1), color=(206, 205, 200))
    r = F.rect(2.4, 6.6, 11.0, 12.0)
    q = ccw(r)
    front(b, [*q, q[0]], y(11.0), y(13.2), **brick)
    hip(b, r, y(13.2), 2.0, over=0.5, color=(70, 122, 126), mat=CORRUGATED)
    equipment(f, ring, y(11.1), seed=63, density=2.4, keep=[r], big=False)
    west = Face(F, "w", -6.2)
    arcade(b, f, west, -8.6, 8.4, y(0), 3.9, 3.8, 5, BOTTLE)
    edge = Face(F, "w", -10.0)
    b.box(edge.at(-0.1, y(4.35), 0.1), (0.16, 0.95, 4.2), yaw=F.heading, color=BOTTLE, mat=PAINT)
    f.text("Tug’s", edge.at(-0.1, y(4.08), 0.2), right=west.right, cap=0.6, font="oswald", weight=700, spacing=0.05, depth=0.05, color=(250, 240, 214), mat=LAMP, light=0.12, prog=WITH_POWER)
    S.place("mi-tugs", "51 Harbor Town Square", "Flats over Tug’s Casual Grill, whose covered tables look towards the Greenbelt and the river.", ring, g, y(15.2))


def centre(S):
    """Harbor Town Centre of 1999: two flat-roofed cubes of brick joined by a glass stair."""
    F = S.frame(558.1, 1752.0, -10.0)
    g = level(73.2)
    b, f = S.on(g)
    y = lambda k: g + k
    brick, trim = {"color": (176, 112, 84), "mat": BRICK}, {"color": TRIM, "mat": STONE}
    shop = b.glazing(bay=5.6, storey=4.0, w=4.5, h=3.0, lift=-0.2, recess=0.25, mull=(1.5, 2.3), bar=0.08, frame=(44, 48, 50), glass=(46, 56, 58), mirror=0.12, blinds=0.0, use=SHOP, shop=True, level=0.035, cool=0.3, seed=0.65)
    office = b.glazing(bay=2.8, storey=3.5, w=1.8, h=2.0, recess=0.2, mull=(0.9, 1.35), bar=0.07, frame=(44, 48, 50), glass=(48, 60, 66), mirror=0.28, blinds=0.4, use=OFFICE, seed=0.67)
    for u0, u1 in ((-19.4, -3.6), (2.2, 19.6)):
        q = F.rect(u0, -10.6, u1, 8.8)
        for i in range(4):
            e = [q[i], q[(i + 1) % 4]]
            n = int(round((u1 - u0) / 5.6))
            front(b, e, g - 1.5, y(0.3), **trim)
            front(b, e, y(0.3), y(4.3), part=shop if i != 0 else office, rows=1, cols=n if i != 0 else 2 * n, **brick)
            front(b, e, y(4.3), y(4.8), **trim)
            front(b, e, y(4.8), y(11.6), part=office, rows=2, cols=2 * n, **brick)
            front(b, e, y(11.6), y(12.6), **brick)
        roof(b, q, y(11.6), parapet=1.0, wall=brick["color"], mat=BRICK, color=(62, 62, 66), cap=TRIM)
        equipment(f, q, y(11.6), seed=int(u1) + 70, density=1.6, big=False)
        face = Face(F, "n", 8.8, brick)
        for k in range(3):
            s = u0 + (u1 - u0) * (k + 0.5) / 3
            a, c = face.span(s - 2.2, s + 2.2, 0.02)
            awning(b, a, c, y(3.9), out=1.4, drop=0.7, color=((46, 54, 60), (126, 44, 40), (46, 54, 60))[k])
    q = F.rect(-3.6, -8.4, 2.2, 7.0)
    glass = b.glazing(bay=1.45, storey=3.6, w=1.4, h=3.5, recess=0.03, mull=(0, 2.4), bar=0.06, frame=(60, 66, 68), glass=(50, 64, 66), mirror=0.35, blinds=0.0, use=OFFICE, level=0.02, cool=0.4, seed=0.69)
    front(b, [*q, q[0]], g - 1.0, y(0.2), **trim)
    front(b, [*q, q[0]], y(0.2), y(11.0), part=glass, rows=3, **brick)
    lid(b, q, y(11.0), color=(70, 70, 74))
    north = Face(F, "n", 8.8)
    for u, words, cap in ((-11.5, "J. Woods", 0.6), (10.9, "Kinfolk", 0.6)):
        f.text(words, north.at(u, y(4.35), 0.06), right=north.right, cap=cap, font="josefin-sans", weight=700, spacing=0.05, depth=0.06, color=(250, 238, 208), mat=LAMP, light=0.1, prog=WITH_POWER)
    # Timber trellises over the tables at the east end.
    for u, v in ((24.0, 2.6), (22.6, -5.6)):
        for du in (-1.7, 1.7):
            for dv in (-2.4, 2.4):
                b.box(F.at(u + du, v + dv, y(1.3)), (0.2, 3.0, 0.2), yaw=F.heading, color=(98, 72, 56), mat=WOOD)
            b.beam(F.at(u + du, v - 2.8, y(2.85)), F.at(u + du, v + 2.8, y(2.85)), 0.14, 0.24, caps=True, color=(98, 72, 56), mat=WOOD)
        for k in range(9):
            f.beam(F.at(u - 2.2, v - 2.6 + 0.65 * k, y(3.05)), F.at(u + 2.2, v - 2.6 + 0.65 * k, y(3.05)), 0.08, 0.16, caps=True, color=(104, 78, 60), mat=WOOD)
    S.place("mi-town-centre", "Harbor Town Centre", "Two brick cubes of shops and offices joined by a glass stair, opened in 1999.", F.rect(-19.4, -10.6, 19.6, 8.8), g, y(12.6))


def canopy(b, f, outer, inner, y, h, rise, n):
    """Pale green metal roof on white posts, from the shop wall down to its outer edge. Both lines run the same way."""
    b.flat([up(outer[0], y + h), up(outer[1], y + h), up(inner[1], y + h + rise), up(inner[0], y + h + rise)], [(0, 1, 2, 3), (2, 1, 0, 3)], color=(156, 196, 188), mat=CORRUGATED)
    b.beam(up(outer[0], y + h - 0.16), up(outer[1], y + h - 0.16), 0.2, 0.34, caps=True, **WHITE)
    for k in range(n + 1):
        p, q = (np.asarray(e[0]) + np.subtract(e[1], e[0]) * k / n for e in (outer, inner))
        b.box(up(p + (q - p) * 0.06, y + h / 2 - 0.3), (0.32, h + 0.3, 0.32), **WHITE)
        if k < n:
            m = np.subtract(outer[1], outer[0]) / n / 2 + (q - p) * 0.5
            f.box(up(p + m, y + h + rise * 0.5 - 0.12), (0.3, 0.06, 0.3), color=(255, 230, 188), mat=LAMP, light=1.4, prog=WITH_POWER)


def market(S):
    """The grocery: one tall storey, white roof, green metal canopies on its two street corners."""
    F = S.frame(566.6, 1792.2, -10.0)
    g = level(73.2)
    b, f = S.on(g)
    y = lambda k: g + k
    # The published outline includes the canopy on the corner; the wall behind it was read from the June 2025 photograph.
    ring = S.local([(547.0, 1781.2), (561.7, 1778.6), (577.1, 1775.5), (583.1, 1780.0), (583.6, 1786.6), (584.0, 1804.7), (578.0, 1804.7), (578.0, 1807.0), (561.2, 1805.8), (554.4, 1801.7), (547.7, 1803.0), (543.7, 1781.8)])
    q = ccw(ring)
    brick, trim = {"color": (176, 106, 78), "mat": BRICK}, {"color": TRIM, "mat": STONE}
    shop = b.glazing(bay=4.6, storey=3.7, w=3.6, h=2.8, lift=-0.15, recess=0.2, mull=(1.2, 2.1), bar=0.07, frame=(230, 228, 220), glass=(48, 58, 58), mirror=0.12, blinds=0.0, use=SHOP, shop=True, level=0.04, cool=0.35, seed=0.71)
    n = len(q)
    middle = np.mean(q, 0)
    for i in range(n):
        e = [q[i], q[(i + 1) % n]]
        d = np.subtract(e[1], e[0])
        o = out_of(d / np.hypot(*d))
        glazed = np.hypot(*d) > 5 and (o[0] > 0.5 or o[1] < -0.5) and np.mean(e, 0)[0] > middle[0] - 14
        front(b, e, g - 1.5, y(0.3), **trim)
        front(b, e, y(0.3), y(4.0), part=shop if glazed else 0, rows=1, **brick)
        front(b, e, y(4.0), y(5.7), **brick)
        ledge(b, e, y(4.0), y(4.3), 0.1, **trim)
    roof(b, q, y(4.9), parapet=0.8, wall=brick["color"], mat=BRICK, color=(234, 233, 229), cap=TRIM)
    equipment(f, q, y(4.9), seed=73, density=0.6, big=False)
    canopy(b, f, S.local([(579.3, 1772.3), (586.1, 1777.4)]), S.local([(577.1, 1775.4), (583.2, 1780.0)]), g, 3.2, 0.9, 2)
    canopy(b, f, S.local([(579.6, 1811.2), (560.4, 1809.7)]), S.local([(578.6, 1807.0), (561.2, 1805.9)]), g, 3.2, 0.9, 5)
    canopy(b, f, S.local([(583.5, 1807.2), (579.6, 1811.2)]), S.local([(582.6, 1804.8), (578.6, 1807.0)]), g, 3.2, 0.9, 1)
    # Brick piers under a thin beam along the east pavement.
    a, c = (np.asarray(p) for p in S.local([(584.6, 1782.4), (585.1, 1803.4)]))
    b.beam(up(a, y(3.35)), up(c, y(3.35)), 0.5, 0.35, caps=True, color=(156, 196, 188), mat=PAINT)
    for k in range(10):
        b.box(up(a + (c - a) * k / 9, y(1.5)), (0.5, 3.4, 0.5), yaw=F.heading, **brick)
    a, c = (np.asarray(p) for p in S.local([(577.1, 1775.5), (583.1, 1780.0)]))
    t = (c - a) / np.hypot(*(c - a))
    m = (a + c) / 2 + np.asarray(out_of(t)) * 0.16
    f.text("CORDELIA’S", up(m, y(4.75)), right=(t[0], 0, -t[1]), cap=0.62, font="josefin-sans", weight=700, spacing=0.06, depth=0.08, color=(232, 244, 236), mat=LAMP, light=0.08, prog=WITH_POWER)
    S.place("mi-market", "Cordelia’s Market", "The grocery of Harbor Town since 1998, named after Cordelia Turley, the mother of the man who developed the island.", ring, g, y(5.7))


def school(S):
    """Maria Montessori School: cream wings under red metal roofs around a playground."""
    F = S.frame(636.8, 1813.7, -10.0)
    g = level(72.8)
    b, f = S.on(g)
    y = lambda k: g + k
    wall, red = {"color": (226, 216, 190), "mat": MATTE}, {"color": (164, 66, 70), "mat": CORRUGATED}
    win = b.glazing(bay=3.0, storey=3.3, w=1.7, h=1.8, recess=0.1, mull=(0.85, 0.9), bar=0.08, frame=(240, 238, 230), glass=(50, 60, 64), mirror=0.2, blinds=0.4, use=SCHOOL, seed=0.75)
    for u0, v0, u1, v1, eave, rise, along_u in ((-31.0, -10.4, -7.0, 0.0, 5.4, 3.2, True), (-19.4, -3.0, -8.6, 8.4, 5.4, 3.0, False), (13.8, -11.6, 26.0, 9.0, 4.6, 2.9, False), (14.6, -20.0, 26.4, -11.4, 5.0, 3.2, True)):
        q = F.rect(u0, v0, u1, v1)
        front(b, [*q, q[0]], g - 1.2, y(0.4), color=(150, 96, 76), mat=BRICK)
        front(b, [*q, q[0]], y(0.4), y(eave), part=win, rows=1, **wall)
        r = [q[0], q[1], q[2], q[3]] if along_u else [q[1], q[2], q[3], q[0]]
        gable(b, r, y(eave), rise, over=0.5, thick=0.2, wall=((236, 230, 212), MATTE), **red)
    q = F.rect(-6.4, 3.0, 13.6, 20.0)
    front(b, [*q, q[0]], g - 1.2, y(0.4), color=(150, 96, 76), mat=BRICK)
    front(b, [*q, q[0]], y(0.4), y(4.6), part=win, rows=1, **wall)
    hip(b, q, y(4.6), 3.6, over=0.6, **red)
    c = F.at(3.6, 11.5, y(7.7))
    b.box((c[0], c[1] + 0.5, c[2]), (1.5, 1.4, 1.5), yaw=F.heading, **WHITE)
    b.lathe([(1.2, 0.0), (0.0, 1.0)], center=(c[0], c[1] + 1.2, c[2]), sides=4, **red)
    S.place("mi-montessori", "Maria Montessori School", "Three wings round a playground beside the pond. Its small amphitheater on the harbor bank holds the River Series concerts.", F.rect(-31.0, -20.0, 26.4, 20.0), g, y(9))


def pavilion(S):
    """River Hall and the bandstand on the green in front of the inn."""
    g = level(72.7)
    b, f = S.on(g)
    y = lambda k: g + k
    F = S.frame(409.9, 1789.3, -9.0)
    pale = {"color": (150, 196, 180), "mat": CORRUGATED}
    q = F.rect(-6.2, -5.2, 5.8, 6.4)
    side = b.glazing(bay=2.4, storey=3.0, w=1.9, h=2.4, recess=0.15, mull=(0.95, 1.8), bar=0.08, frame=(238, 236, 228), glass=(48, 58, 58), mirror=0.15, blinds=0.1, use=HOTEL, level=0.03, cool=0.1, seed=0.81)
    front(b, [*q, q[0]], g - 1.0, y(0.2), color=(150, 96, 76), mat=BRICK)
    front(b, [*q, q[0]], y(0.2), y(3.2), part=side, rows=1, **WHITE)
    hip(b, q, y(3.2), 2.9, over=1.3, **pale)
    for v0, v1 in ((-9.4, -5.2), (6.4, 9.2)):
        r = F.rect(-3.4, v0, 2.8, v1)
        gable(b, [r[1], r[2], r[3], r[0]], y(3.0), 1.9, over=0.4, thick=0.18, wall=((236, 234, 226), PAINT), **pale)
        for u in (-3.1, 2.5):
            v = v0 + 0.3 if v0 < 0 else v1 - 0.3
            b.box(F.at(u, v, y(1.4)), (0.3, 3.2, 0.3), yaw=F.heading, **WHITE)
    p = S.local([(412.4, 1814.3)])[0]
    hexa = [(p[0] + 2.35 * np.cos(a), p[1] + 2.35 * np.sin(a)) for a in np.arange(6) * np.pi / 3 + 0.2]
    b.prism(shapely.Polygon(grow(hexa, 0.25)), g - 0.5, y(0.45), color=(196, 188, 172), mat=CONCRETE)
    green = {"color": (44, 104, 94), "mat": PAINT}
    for q in hexa:
        b.box(up(q, y(1.75)), (0.16, 2.7, 0.16), **green)
    b.lathe([(2.75, 0.0), (2.75, 0.18), (1.2, 1.15), (0.55, 1.6)], center=up(p, y(3.05)), sides=6, color=(50, 112, 100), mat=CORRUGATED)
    b.lathe([(0.45, 0.0), (0.45, 0.55), (0.75, 0.6), (0.0, 1.25)], center=up(p, y(4.6)), sides=6, **green)
    f.tube([up(p, y(5.8)), up(p, y(6.6))], [0.04, 0.01], sides=5, **green)
    railing(f, [(*q, y(0.45)) for q in hexa[1:]], h=0.95, color=green["color"], step=0.14)
    f.box(up(p, y(2.95)), (0.3, 0.12, 0.3), color=(255, 218, 164), mat=LAMP, light=1.2, prog=WITH_LAMPS)
    S.place("mi-river-hall", "River Hall", "A room for weddings and meetings on the green between the square and Island Drive.", F.rect(-7.5, -9.4, 7.0, 9.4), g, y(6.4))


def trellis(S, points, y):
    """One of the two curved white colonnades that mark the main gate."""
    b, f = S.main, S.fine
    line = np.asarray(smooth(S.local(points), 0.9))
    t = np.gradient(line, axis=0)
    t /= np.linalg.norm(t, axis=1, keepdims=True)
    n = np.stack([t[:, 1], -t[:, 0]], 1)
    for k in (-0.95, 0.95):
        edge = line + n * k
        ledge(b, [tuple(p) for p in edge], y + 4.1, y + 4.5, 0.13, 0.13, **WHITE)
        for i in range(0, len(line), 2):
            b.lathe([(0.24, -0.3), (0.24, 0.25), (0.17, 0.3), (0.15, 3.85), (0.24, 4.0), (0.24, 4.12)], center=up(edge[i], y), sides=10, **WHITE)
    for i in range(len(line)):
        b.beam(up(line[i] - n[i] * 1.5, y + 4.62), up(line[i] + n[i] * 1.5, y + 4.62), 0.12, 0.24, caps=True, **WHITE)
    for p in line[::3]:
        f.box(up(p, y + 4.05), (0.2, 0.12, 0.2), color=(255, 222, 174), mat=LAMP, light=0.8, prog=WITH_LAMPS)


def domed_house(S):
    """The white house at the main gate: four tall columns, a green hipped roof and an iron walk around a small dome."""
    F = S.frame(464.25, 2142.35, -50.9)
    g = level(73.3)
    b, f = S.on(g)
    y = lambda k: g + k
    siding = {"color": (238, 236, 228), "mat": MATTE}
    green = {"color": (62, 100, 82), "mat": CORRUGATED}
    brick = {"color": (150, 76, 58), "mat": BRICK}
    win = b.glazing(bay=3.4, storey=3.4, w=1.15, h=2.1, recess=0.08, mull=(0.38, 0.7), bar=0.05, frame=(242, 240, 234), glass=(44, 52, 58), mirror=0.2, blinds=0.5, use=HOUSE, seed=0.83)
    body = [F(*p) for p in ((-7.7, 2.1), (7.6, 2.1), (7.6, 16.5), (-7.7, 16.5))]
    wing = [F(*p) for p in ((-0.8, 16.5), (7.6, 16.5), (7.6, 26.8), (-0.8, 26.8))]
    for q, h in ((body, 7.9), (wing, 6.4)):
        front(b, [*q, q[0]], g - 1.0, y(0.9), **brick)
        front(b, [*q, q[0]], y(0.9), y(h), part=win, rows=2, **siding)
    # Portico: a porch on both floors behind four columns that rise through them.
    deck = F.rect(-5.7, -0.9, 5.7, 2.1)
    b.prism(shapely.Polygon(ccw(deck)), g - 1.0, y(0.9), **brick)
    b.prism(shapely.Polygon(ccw(F.rect(-5.5, -0.5, 5.5, 2.1))), y(4.1), y(4.35), bottom=True, **WHITE)
    posts_ = (-5.1, -1.75, 1.75, 5.1)
    for u in posts_:
        b.box(F.at(u, -0.3, y(1.05)), (0.72, 0.3, 0.72), yaw=F.heading, **WHITE)
        b.box(F.at(u, -0.3, y(4.25)), (0.5, 6.1, 0.5), yaw=F.heading, **WHITE)
        b.box(F.at(u, -0.3, y(7.2)), (0.74, 0.24, 0.74), yaw=F.heading, **WHITE)
    head = [F(*p) for p in ((-5.7, 2.1), (-5.7, -0.75), (5.7, -0.75), (5.7, 2.1))]
    ledge(b, head, y(7.3), y(7.95), 0.0, 0.5, **WHITE)
    for floor in (0.9, 4.35):
        for u0, u1 in zip(posts_, posts_[1:]):
            if floor < 1 and u0 < 0 < u1:
                continue
            railing(f, [(*F(u0 + 0.25, -0.35), y(floor)), (*F(u1 - 0.25, -0.35), y(floor))], h=0.95, color=IRON["color"], step=0.12)
    for u in (-3.45, 3.45):  # shutters
        for h in (1.6, 5.0):
            for d in (-0.95, 0.95):
                f.box(F.at(u + d, 2.05, y(h + 1.0)), (0.5, 2.1, 0.07), yaw=F.heading, color=(34, 40, 38), mat=PAINT)
    b.box(F.at(0, 2.05, y(2.15)), (2.2, 2.5, 0.14), yaw=F.heading, **WHITE)
    b.box(F.at(0, 1.95, y(1.95)), (1.3, 2.1, 0.12), yaw=F.heading, color=(140, 26, 30), mat=PAINT)
    f.box(F.at(1.5, 1.8, y(2.9)), (0.18, 0.4, 0.18), color=(255, 212, 150), mat=LAMP, light=0.6, prog=WITH_LAMPS)
    for k in range(6):
        b.prism(shapely.Polygon(ccw(F.rect(-1.5, -2.7 + 0.3 * k, 1.5, -0.9))), g - 0.4, y(0.15 * (k + 1)), **brick)
    # Eaves with brackets, green metal roof up to a white crown with an iron railing, the dome on its drum.
    eave_ = [F(*p) for p in ((-8.2, 1.6), (-6.2, 1.6), (-6.2, -1.2), (6.2, -1.2), (6.2, 1.6), (8.1, 1.6), (8.1, 17.0), (-8.2, 17.0))]
    b.prism(shapely.Polygon(ccw(eave_)), y(7.9), y(8.3), bottom=True, **WHITE)
    crown = [F(*p) for p in ((-4.4, 4.4), (4.4, 4.4), (4.4, 12.6), (-4.4, 12.6))]
    skirt = [F(*p) for p in ((-8.2, 1.6), (8.1, 1.6), (8.1, 17.0), (-8.2, 17.0))]
    for i in range(4):
        a, c, d, e = skirt[i], skirt[(i + 1) % 4], crown[(i + 1) % 4], crown[i]
        b.flat([up(a, y(8.3)), up(c, y(8.3)), up(d, y(10.7)), up(e, y(10.7))], [(0, 1, 2, 3)], **green)
    b.flat([F.at(-6.2, -1.2, y(8.3)), F.at(6.2, -1.2, y(8.3)), F.at(4.2, 4.4, y(10.7)), F.at(-4.2, 4.4, y(10.7)), F.at(-6.2, 4.4, y(8.3)), F.at(6.2, 4.4, y(8.3))], [(0, 1, 2, 3), (4, 0, 3), (1, 5, 2)], **green)
    front(b, [*crown, crown[0]], y(10.6), y(11.2), **WHITE)
    sweep(b, crown, [(0.0, -0.35), (0.3, -0.12), (0.34, 0.05), (-0.2, 0.05)], y=y(11.2), **WHITE)
    lid(b, crown, y(11.2), color=(196, 194, 188))
    railing(f, [(*p, y(11.25)) for p in [*crown, crown[0]]], h=1.0, color=IRON["color"], step=0.13)
    # The dome is a helmet with a flared foot and raised seams, on a white drum with a window in every side.
    c = F.at(0.0, 8.5, y(11.2))
    b.lathe([(1.7, 0.0), (1.7, 1.25), (1.95, 1.35), (1.95, 1.5)], center=c, sides=8, smooth=False, **WHITE)
    for k in range(8):
        a = np.pi / 8 + k * np.pi / 4 + F.heading
        f.box((c[0] + 1.6 * np.cos(a), c[1] + 0.75, c[2] - 1.6 * np.sin(a)), (0.08, 0.8, 0.6), yaw=a, color=(46, 54, 60), mat=GLASS)
    helmet = [(2.15, 1.5), (1.86, 1.68), (1.74, 2.0), (1.66, 2.4), (1.48, 2.85), (1.2, 3.25), (0.84, 3.58), (0.44, 3.82), (0.16, 3.98), (0.12, 4.1)]
    b.lathe(helmet, center=c, sides=16, color=(120, 128, 130), mat=METAL)
    for k in range(8):
        a = k * np.pi / 4 + F.heading
        f.tube([(c[0] + r * np.cos(a), c[1] + h, c[2] - r * np.sin(a)) for r, h in helmet[1:-1]], 0.035, sides=4, color=(96, 104, 106), mat=METAL)
    f.lathe([(0.12, 4.1), (0.2, 4.2), (0.07, 4.4), (0.12, 4.5), (0.0, 5.3)], center=c, sides=8, color=(92, 98, 100), mat=METAL)
    b.box(F.at(7.4, 8.0, y(6.6)), (0.9, 13.4, 1.5), yaw=F.heading, **brick)
    hip(b, wing, y(6.4), 2.0, over=0.4, **green)
    S.place("mi-dome-house", "House with a dome, Harbor Town", "Four tall columns in front and an iron walk round the dome on top. The houses of Harbor Town were never meant to match.", [*body[:2], wing[1], wing[2], wing[3], wing[0], body[3]], g, y(15.4))


def round_house(S):
    """Its neighbour, a modern house drawn with a compass: a curved front, a roof terrace, a red rail and a blue pipe."""
    g = level(73.3)
    b, f = S.on(g)
    y = lambda k: g + k
    c0 = S.local([(484.5, 2139.2)])[0]
    ringpt = lambda r, a: (c0[0] + r * np.cos(np.radians(a)), c0[1] + r * np.sin(np.radians(a)))
    bow = lambda r, a0, a1, n=12: [ringpt(r, a) for a in np.linspace(a0, a1, n)]
    grey = {"color": (190, 194, 192), "mat": MATTE}
    tall = b.glazing(bay=1.25, storey=3.4, w=1.05, h=2.9, recess=0.06, mull=(0, 1.9), bar=0.05, frame=(240, 240, 236), glass=(40, 52, 58), mirror=0.3, blinds=0.2, use=HOUSE, seed=0.85)
    ribbon = b.glazing(bay=1.25, storey=2.0, w=1.15, h=1.8, recess=0.05, mull=(0, 0), bar=0.05, frame=(240, 240, 236), glass=(40, 52, 58), mirror=0.35, blinds=0.2, use=HOUSE, seed=0.87)
    low = bow(14.4, 201, 277)
    back = S.local([(491.2, 2128.4), (491.0, 2136.9), (488.7, 2140.6), (485.1, 2146.8), (478.2, 2141.3), (473.8, 2136.8)])
    front(b, low, g - 1.0, y(0.7), color=(150, 146, 138), mat=STONE)
    front(b, low, y(0.7), y(4.1), part=tall, rows=1, **WHITE)
    front(b, [low[-1], *back, low[0]], g - 1.0, y(7.95), **grey)
    front(b, [low[0], back[-1]], y(4.6), y(7.6), **grey)  # inside of the terrace's end wall
    ledge(b, bow(14.4, 201, 277), y(4.1), y(4.6), 0.9, 0.2, **WHITE)
    deck = [*bow(14.4, 201, 232, 6), *bow(10.6, 232, 201, 5), back[-1]]
    lid(b, deck, y(4.62), color=(176, 168, 156))
    up_ = [*bow(10.6, 201, 232, 5), *bow(14.4, 232, 277, 8)]
    front(b, up_[:6], y(4.6), y(7.6), part=tall, rows=1, **grey)
    front(b, up_[5:], y(4.6), y(5.6), **grey)
    front(b, up_[5:], y(5.6), y(7.6), part=ribbon, rows=1, **WHITE)
    # Flat ring of a roof that runs on over the terrace, hipped metal behind it.
    rim = [*bow(15.4, 200, 278, 16), *bow(12.6, 278, 200, 14)]
    b.prism(shapely.Polygon(rim).buffer(0), y(7.6), y(8.1), bottom=True, **WHITE)
    hull = [*up_, *back]
    top = ringpt(3.6, 215)
    q = ccw(hull)
    for a, c in zip(q, np.roll(q, -1, 0)):
        b.flat([up(a, y(7.95)), up(c, y(7.95)), up(top, y(10.9))], [(0, 1, 2)], color=(142, 164, 178), mat=CORRUGATED)
    for a in np.linspace(202, 276, 9):
        p = ringpt(15.05, a)
        b.lathe([(0.2, -0.6), (0.2, 7.6)], center=up(p, y(0)), sides=10, **WHITE)
    railing(f, [(*p, y(4.62)) for p in bow(15.0, 202, 231, 8)], h=1.0, color=(178, 36, 40), step=0.4)
    p = ringpt(12.4, 216)
    b.tube([up(p, y(4.6)), up(p, y(9.4))], 0.3, sides=12, color=(38, 124, 178), mat=PAINT)
    wall_ = bow(17.4, 203, 272, 14)
    ledge(b, wall_, g - 0.4, y(0.95), 0.2, 0.2, color=(154, 150, 142), mat=STONE)
    f.tube([up(top, y(10.8)), up(top, y(12.0))], 0.03, sides=5, **IRON)
    f.beam(up((top[0] - 0.5, top[1]), y(11.8)), up((top[0] + 0.5, top[1]), y(11.8)), 0.05, 0.3, caps=True, **IRON)
    S.place("mi-round-house", "Round house, Harbor Town", "White steel, curved glass and a blue chimney next to the house with the dome.", hull, g, y(10.9))


def build(S):
    inn(S)
    corner(S)
    shops_row(S, "mi-square-north", "Harbor Town Square, north side", "Flats over shops and an Italian restaurant, the middle of a neighborhood laid out like a small town.", (505.2, 1797.6), -8.5, 6.9, ((-37.8, -6.2), (0.2, 38.4)), "s", ((-24.8, "Spa & Wellness", "josefin-sans", (244, 238, 220), 0.42), (34.8, "COCOZZA", "bebas-neue", (250, 232, 200), 0.62)), False)
    shops_row(S, "mi-square-south", "Harbor Town Square, south side", "Flats with dormers over a pharmacy and small shops.", (498.3, 1761.0), -6.8, 8.3, ((-37.6, -6.4), (0.4, 38.2)), "n", ((-30.8, "The Ivory Closet", "playfair-display", (244, 238, 220), 0.42), (34.0, "PHARMACY", "josefin-sans", (220, 244, 228), 0.5)), True)
    centre(S)
    market(S)
    school(S)
    pavilion(S)
    domed_house(S)
    round_house(S)
    g = level(73.0)
    S.on(g)
    trellis(S, [(433.0, 2132.6), (433.6, 2129.6), (435.6, 2127.2), (438.6, 2125.8), (440.8, 2125.4)], g)
    trellis(S, [(439.8, 2103.4), (437.6, 2103.0), (434.8, 2101.6), (432.8, 2099.2), (432.2, 2096.2)][::-1], g)
