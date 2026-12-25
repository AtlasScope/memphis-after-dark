"""Colossus 1: the former Electrolux plant and everything built round it since 2024, and the water recycling plant."""
import numpy as np
import shapely

from . import first_year, plan, stock
from .halls import (FOOT, barrel_tent, dock, door, flat_hall, gabled, hip_tent, on_wall, ridged, roof_unit, shade, wallpack)
from .heights import ground_at
from .kit import (C, GALV, LOUVRE, MEMBRANE, PANEL, RIBBED, SEAMED, SOLAR, STEEL, WRAPPED, container, deck, ladder, pipe, quad, rail, tank)
from .site import Site
from .steel import (aframe, bus_duct, crane, pipe_rack, substation)
from arch import Frame, ccw, grow, sweep, up
from mesh_format import CONCRETE, LAMP, MATTE, OFFICE, PAINT, PLANTING, RUBBER, WINDOW, WITH_LAMPS

O = plan.objects()
F = Frame(-8793.0, -9431.0, -5.7)  # the plant's own axes: u to the east-south-east, v to the north
YAW = np.radians(5.7)
BASE = plan.y(64.8)
g = lambda p: plan.y(float(ground_at(p[0], p[1])))


def uv(p):
    d = np.asarray(p, float) - F.c
    return float(d @ F.u), float(d @ F.v)


def rect(name):
    q = np.array([uv(p) for p in plan.ring(name)])
    return (*q.min(0), *q.max(0))


def halls(s):
    m, near = s.main(), s.fine("halls")
    line = lambda n: [(u, h) for u, h in O[n]["roofline"]["points"]]
    roofs = {}
    for name in ("c1_north_hall", "c1_middle_strip", "c1_south_hall", "c1_sw_annex", "c1_north_hall_west"):
        u0, v0, u1, v1 = rect(name)
        roofs[name] = (ridged(m, F, u0, v0, u1, v1, BASE, line(name), roof_mat=MEMBRANE if "annex" in name else SEAMED), (u0, v0, u1, v1))
    # South-east annex: roof on columns, walls only to the north and west
    u0, v0, u1, v1 = rect("c1_se_annex")
    h = O["c1_se_annex"]["height_m"]
    deck(m, F.rect(u0, v0, u1, v1), BASE + h, -5.7, color=C["roof_greywhite"], mat=MEMBRANE)
    deck_low = [up(p, BASE + h - 0.5) for p in F.rect(u0, v0, u1, v1)]
    m.flat(deck_low, [(3, 2, 1, 0)], color=(120, 120, 114), ao=0.5)
    for a, c in ((F(u0, v0), F(u1, v0)), (F(u1, v0), F(u1, v1)), (F(u1, v1), F(u0, v1)), (F(u0, v1), F(u0, v0))):
        m.wall((a[0], -a[1]), (c[0], -c[1]), BASE + h - 1.4, BASE + h + 0.1, color=C["wall_cream_metal"], mat=PANEL)
    a, c = F(u0, v1), F(u0, v0)
    m.wall((a[0], -a[1]), (c[0], -c[1]), BASE - 2, BASE + h - 1.4, color=C["wall_cream_metal"], mat=PANEL, ao=FOOT(BASE))
    for u in np.linspace(u0 + 0.3, u1 - 0.3, 5):
        for v in (v0 + 0.3, (v0 + v1) / 2):
            m.beam(F.at(u, v, BASE - 0.5), F.at(u, v, BASE + h - 0.5), 0.4, 0.4, up=(1, 0, 0.01), color=C["wall_cream_metal"], mat=PAINT)

    # Gutters, downpipes and doors where a shed like this has them; not surveyed
    for name, sides in (("c1_north_hall", "we"), ("c1_south_hall", "we"), ("c1_middle_strip", "w"), ("c1_sw_annex", "w")):
        top, (u0, v0, u1, v1) = roofs[name]
        for side in sides:
            u, o = (u0, -1) if side == "w" else (u1, 1)
            for v in np.arange(v0 + 5, v1 - 2, 11.0):
                near.beam(F.at(u + o * 0.1, v, BASE), F.at(u + o * 0.1, v, top(u) - 0.3), 0.14, 0.14, up=(1, 0, 0.01), color=shade(C["wall_cream_metal"], 0.86), mat=PAINT)
    for u, v, t, big in ((-90, None, -F.u, True), (-60, None, -F.u, False), (-30, None, -F.u, True), (0, None, -F.u, False), (28, None, -F.u, False)):
        p = F(u, rect("c1_north_hall")[3])
        door(near, p, t, BASE) if not big else on_wall(near, p, t, 4.2, BASE, BASE + 4.6, color=(196, 196, 188), mat=RIBBED)
    u0, v0, u1, v1 = rect("c1_south_hall")
    for u in (-88, -62, -36, -10, 16, 38):
        p = F(u, v0)
        door(near, p, F.u, BASE)
        wallpack(near, F(u + 13, v0), F.u, BASE + 6.2)
    for v in (v0 + 16, v0 + 58, v0 + 100):
        on_wall(near, F(u0, v), -F.v, 4.4, BASE, BASE + 4.8, color=(192, 192, 184), mat=RIBBED)
        door(near, F(u0, v + 6), -F.v, BASE)
    for v in np.arange(v0 + 10, v1, 24):
        wallpack(near, F(u1, v), F.v, BASE + 14.6)
    # Louvre bands low on the south hall, dark from the air
    for u in np.arange(u0 + 8, u1 - 40, 26):
        on_wall(near, F(u, v0), F.u, 6.0, BASE + 9.5, BASE + 11.5, color=(116, 120, 118), mat=LOUVRE)

    # Six docks in the east wall of the north hall
    for e, n, _ in O["c1_dock_doors"]["instances"]:
        u, v = uv((e, n))
        dock(m, near, F(rect("c1_north_hall")[2], v), F.v, BASE + 1.2)
    u, v = uv(O["c1_dock_doors"]["instances"][3][:2])
    trailer_at = F(rect("c1_north_hall")[2] + 8.6, v)
    m.box(up(trailer_at, BASE + 2.55), (2.6, 2.75, 13.6), yaw=YAW + np.pi / 2, color=(232, 232, 228), mat=PANEL)
    for k in (-5.2, -4.0, 4.6):
        q = F(rect("c1_north_hall")[2] + 8.6 + k, v)
        near.box(up(q, BASE + 0.5), (2.4, 1.0, 1.0), yaw=YAW + np.pi / 2, color=(28, 28, 29), mat=RUBBER)

    gas_lines(near, roofs)
    # Rooftop air handlers, measured one by one
    for e, n, su, sv, h, top in O["c1_rooftop_units"]["instances"]:
        big = su * sv > 9
        y = BASE + top - 0.05
        tone = (106, 101, 92) if n < -9330 or e < -8720 else (150, 150, 142)
        u, v = uv((e, n))
        if u > 64 and v > -36:  # on the office
            tone = (128, 130, 116) if su * sv > 60 else (206, 206, 200)
        roof_unit(m, near if big else None, (e, n), (su, sv, h), YAW, y, color=tone)


# Gas mains along the roofs, by hall: where they lie across it (u), from where to where (v), as the picture of June 2025 shows
MAINS = {"c1_north_hall": [(-36.0, -1, 147)], "c1_middle_strip": [(-37.9, -35, -2)], "c1_south_hall": [(-53.9, -157, -42), (34.7, -157, -55)]}


def gas_lines(b, roofs):
    """Pipes on sleepers from the mains to the air handlers, one along every row of them."""
    kw = dict(up=(0, 1, 0.01), color=(150, 148, 138), mat=PAINT)
    units = np.array([(*uv((e, n)), su, sv) for e, n, su, sv, _, _ in O["c1_rooftop_units"]["instances"] if su * sv > 9])
    for name, mains in MAINS.items():
        top, (u0, v0, u1, v1) = roofs[name]
        bends = [p[0] for p in O[name]["roofline"]["points"]]
        here = units[(units[:, 0] > u0) & (units[:, 0] < min(u1, 101)) & (units[:, 1] > v0) & (units[:, 1] < v1)]
        for u, a, c in mains:
            b.beam(F.at(u, a, top(u) + 0.3), F.at(u, c, top(u) + 0.3), 0.26, 0.26, **kw)
        for u, v, su, sv in here:
            # From the next main to the west, or from the first one; north of the units beside it, south of those beyond
            west = [x for x, _, _ in mains if x < u]
            main = west[-1] if west else mains[0][0]
            row = here[(np.abs(here[:, 1] - v) < 3) & ((here[:, 0] > main) == (u > main))]
            row = row[[([x for x, _, _ in mains if x < q] or [mains[0][0]])[-1] == main for q in row[:, 0]]]
            if abs(u - main) < np.abs(row[:, 0] - main).max() - 0.1:
                continue  # the farthest of its row draws the pipe for all
            beyond = main == mains[-1][0] and u > main
            at = v + (-1 if beyond else 1) * (sv / 2 + 0.55)
            ends = sorted({main, u, *[x for x in bends if min(main, u) < x < max(main, u)]})
            for p, q in zip(ends, ends[1:]):
                b.beam(F.at(p, at, top(p) + 0.22), F.at(q, at, top(q) + 0.22), 0.2, 0.2, **kw)


def office(s):
    m, near = s.main(), s.fine("halls")
    u0, v0, u1, v1 = rect("c1_office")
    wall, navy = (212, 212, 204), C["accent_navy"]
    flat_hall(m, F.rect(u0, v0, u1, v1), BASE, 6.7, wall=wall, roof=C["roof_white"], turn=-5.7, parapet=0.55, trim=(226, 226, 222))
    z = lambda navd: plan.y(navd)
    t = F.v
    vd = uv((-8671.0, -9415.0))[1]
    a, c = F(u1, v0), F(u1, v1)
    # Navy stripe on three sides, a thin dark band below it on the east front
    for p, q in ((F(u0, v0), F(u1, v0)), (F(u1, v0), F(u1, v1)), (F(u1, v1), F(u0, v1))):
        quad(m, (p[0], -p[1]), (q[0], -q[1]), z(70.7), z(71.4), out=0.03, color=navy, mat=PAINT)
    quad(m, (a[0], -a[1]), (c[0], -c[1]), z(68.95), z(69.4), out=0.03, color=(64, 70, 76), mat=PAINT)
    # Glass front north of the door, a pale wall with a hedge south of it
    p, q = F(u1, vd + 2.0), F(u1, v1 - 1.2)
    quad(m, (p[0], -p[1]), (q[0], -q[1]), z(65.45), z(68.9), out=0.04, color=(40, 48, 56), mat=WINDOW)
    n = int((v1 - 1.2 - vd - 2) / 1.6)
    for k in range(n + 1):
        w = F(u1 + 0.07, vd + 2.0 + (v1 - 3.2 - vd) * k / n)
        near.beam(up(w, z(65.45)), up(w, z(68.9)), 0.07, 0.1, up=(1, 0, 0.01), color=(196, 200, 202), mat=PAINT)
    for zz in (65.45, 67.7, 68.9):
        near.beam(F.at(u1 + 0.07, vd + 2, z(zz)), F.at(u1 + 0.07, v1 - 1.2, z(zz)), 0.1, 0.07, color=(196, 200, 202), mat=PAINT)
    on_wall(m, F(u1, vd), t, 3.4, BASE, BASE + 3.4, out=0.06, color=(236, 236, 234), mat=PAINT)
    on_wall(m, F(u1, vd), t, 2.6, BASE, BASE + 2.9, out=0.08, color=(40, 48, 56), mat=WINDOW)
    for k in np.arange(v0 + 2, vd - 3, 2.2):
        near.box(F.at(u1 + 1.6, k, BASE + 0.5), (1.2, 1.0, 2.1), yaw=YAW, color=(58, 74, 44), mat=PLANTING, skip=("-y",))
    for k in np.arange(v0 + 8, vd - 3, 9):
        on_wall(near, F(u1, k), t, 1.6, BASE + 1.0, BASE + 2.6, color=(40, 48, 56), mat=WINDOW)
    # Entrance canopy: white roof, blue fascia, square columns
    ring = plan.ring("c1_office_entry")
    h = O["c1_office_entry"]["height_m"]
    y = BASE + h
    deck(m, ring, y, -5.7, color=(236, 236, 232), mat=MEMBRANE)
    m.flat([up(k, y - 0.8) for k in ccw(ring)], [(3, 2, 1, 0)], color=(206, 206, 202), ao=0.6)
    r = ccw(ring)
    for p, q in zip(r, np.roll(r, -1, 0)):
        m.wall((p[0], -p[1]), (q[0], -q[1]), y - 0.85, y + 0.05, color=navy, mat=PAINT)
        near.wall(*[(k[0], -k[1]) for k in (p, q)], y + 0.0, y + 0.16, color=(236, 236, 234), mat=PAINT)
    for p in grow(r, -0.9):
        m.beam(up(p, BASE - 0.3), up(p, y - 0.8), 0.6, 0.6, up=(1, 0, 0.01), color=(234, 234, 230), mat=PAINT)
    # Dock box north of it, small domes on the roof
    flat_hall(m, plan.ring("c1_dock_north"), BASE, 2.6, wall=wall, roof=C["roof_white"], turn=-5.7)
    for i in range(7):
        for j in range(3):
            c = F.at(u0 + 14 + j * 11, v0 + 36 + i * 9.5, BASE + 6.7)
            near.lathe([(0.75, 0), (0.75, 0.18), (0.6, 0.42), (0.3, 0.58), (0.01, 0.62)], center=c, sides=10, color=(228, 230, 230), mat=PAINT)


def staff_gate(m, near):
    """Two lanes from the road, each closed by a sliding gate, a booth on the strip between them. Read off the photograph of
    September 2026; only the southern gate has the green lights."""
    y = plan.y(64.5)
    kw = dict(color=C["fence_black"], mat=PAINT)
    a, c = (np.asarray(p, float) for p in O["c1_staff_gate"]["posts"])
    for p in (a, c):
        m.box(up(p, y + 2.1), (0.34, 4.2, 0.34), **kw)
        for sgn in (-1, 1):
            m.box(up(p + [sgn * 0.18, 0], y + 2.2), (0.05, 3.7, 0.12), color=(70, 255, 150), mat=LAMP, light=1.1, prog=WITH_LAMPS)
    island, post, walk, corner = np.array([-8511.2, -9372.6]), np.array([-8511.1, -9364.9]), np.array([-8511.2, -9363.7]), np.array([-8511.3, -9361.0])
    for p in (island, post, walk, corner):
        m.box(up(p, y + 1.35), (0.2, 2.7, 0.2), **kw)
    for p, q, bays in ((a, c, 4), (island, post, 4), (post, walk, 1)):
        for h in (0.25, 2.25):
            near.beam(up(p, y + h), up(q, y + h), 0.09, 0.14, **kw)
        for i in range(bays):
            f, t = p + (q - p) * i / bays, p + (q - p) * (i + 1) / bays
            near.beam(up(f, y + 0.25), up(f, y + 2.25), 0.07, 0.07, up=(1, 0, 0.01), **kw)
            near.beam(up(f, y + (0.25 if i % 2 else 2.25)), up(t, y + (2.25 if i % 2 else 0.25)), 0.06, 0.06, **kw)
    # Booth with a pointed metal roof
    b = np.array([-8515.6, -9374.6])
    wide = lambda r: [b + [-r, -r], b + [r, -r], b + [r, r], b + [-r, r]]
    for p, q in zip(wide(1.25), np.roll(wide(1.25), -1, 0)):
        m.wall((p[0], -p[1]), (q[0], -q[1]), y - 0.3, y + 2.6, part=m.glazing(bay=1.25, storey=2.9, w=0.95, h=1.1, lift=0.3, recess=0.04, frame=(40, 42, 44), use=OFFICE, blinds=0.1, level=0.012), color=(96, 100, 104), mat=PAINT)
    from arch import hip

    hip(m, np.array(wide(1.7)), y + 2.55, 1.15, over=0.1, color=(118, 126, 134), mat=RIBBED)


def gate_house(m, near):
    """Main gate on Paul R. Lowry Road: a sunk roof behind a fascia that leans outward, a glazed guard house in its shade, yellow
    railings, barrier arms on both sides. Proportions from the photograph of September 2026."""
    r = ccw(plan.ring("c1_gate_canopy"))
    y, mid = BASE, r.mean(0)
    top = y + 4.7
    sweep(m, r, [(-0.85, 3.05), (0.0, 4.7), (-0.3, 4.7), (-0.3, 4.1)], y, color=(196, 200, 204), mat=PAINT)
    deck(m, grow(r, -0.3), y + 4.12, 0, color=C["roof_white"], mat=MEMBRANE, ao=0.9)
    m.flat([up(k, y + 3.06) for k in grow(r, -0.84)], [(3, 2, 1, 0)], color=(150, 150, 146), light=0.03, ao=0.6)
    for (de, dn), size in (((-2.6, 2.4), (2.4, 1.5, 2.0)), ((3.6, -1.6), (1.3, 0.9, 1.1))):
        m.box(up(mid + [de, dn], y + 4.12 + size[1] / 2), size, color=(150, 156, 148), mat=GALV, skip=("-y",))
    # Guard house: a parapet wall, glass all round, a dark band above it
    hut = grow(r, -2.5)
    for p, q in zip(hut, np.roll(hut, -1, 0)):
        m.wall((p[0], -p[1]), (q[0], -q[1]), y - 0.4, y + 0.95, color=(196, 198, 196), mat=PANEL)
        m.wall((p[0], -p[1]), (q[0], -q[1]), y + 0.95, y + 2.3, part=m.glazing(bay=1.5, storey=1.35, w=1.42, h=1.25, recess=0.05, frame=(60, 64, 68), use=OFFICE, blinds=0.05, level=0.014), color=(60, 64, 68), mat=PAINT)
        m.wall((p[0], -p[1]), (q[0], -q[1]), y + 2.3, y + 3.06, color=(30, 32, 35), mat=PAINT)
    for p in grow(r, -1.2):
        m.beam(up(p, y - 0.3), up(p, y + 3.06), 0.36, 0.36, up=(1, 0, 0.01), color=(226, 226, 220), mat=PAINT)
    # Yellow railings at both ends, where the lanes part
    for e, out in ((r[:, 0].min(), -1), (r[:, 0].max(), 1)):
        line = [np.array([e - out * 1.0, n]) for n in np.linspace(r[:, 1].min() + 1.0, r[:, 1].max() - 1.0, 11)]
        for q in line:
            near.lathe([(0.09, 0), (0.09, 1.12), (0.01, 1.18)], center=up(q, y), sides=7, color=C["stair_yellow"], mat=PAINT)
        for h in (0.12, 1.0):
            near.beam(up(line[0], y + h), up(line[-1], y + h), 0.07, 0.07, color=C["stair_yellow"], mat=PAINT)
    # Barrier arms, striped red and white, over the lanes north and south of the house
    for e, n, way in ((-8584.0, r[:, 1].max() + 0.4, 1), (-8600.0, r[:, 1].min() - 0.4, -1)):
        for lane in range(2):
            q = np.array([e, n + way * lane * 5.4])
            m.box(up(q, y + 0.55), (0.34, 1.1, 0.34), color=C["stair_yellow"], mat=PAINT, skip=("-y",))
            for k in range(8):
                a, c = q + [0, way * (0.2 + 0.6 * k)], q + [0, way * (0.8 + 0.6 * k)]
                near.beam(up(a, y + 0.98), up(c, y + 0.98), 0.05, 0.11, color=(206, 44, 36) if k % 2 else (236, 236, 232), mat=PAINT)
            near.box(up(q, y + 1.17), (0.14, 0.12, 0.14), color=(255, 132, 48), mat=LAMP, light=1.2, prog=WITH_LAMPS)


def grounds(s):
    """Tanks, pump house, gates, guard house, island: here since the plant was built or before 2025."""
    m, near = s.main(), s.fine("grounds")
    o = O["c1_fire_tank"]
    tank(m, o["centre"], o["diameter_m"], o["height_m"], plan.y(64.4), roof=1.2, fine=near)
    p = np.asarray(o["centre"], float)
    for k in np.arange(1.5, 12, 1.5):
        near.lathe([(6.32, k - 0.04), (6.36, k), (6.32, k + 0.04)], center=up(p, plan.y(64.4)), sides=32, color=shade(C["tank_white"], 0.9), mat=PAINT)
    t = np.array([np.cos(0.6), np.sin(0.6)])
    near.beam(up(p + t * 5.4, plan.y(64.4) + 12.2), up(p + t * 5.4, plan.y(64.4) + 15.4), 0.07, 0.07, up=(1, 0, 0.01), color=STEEL, mat=GALV)
    q = p + t * 5.4
    near.lathe([(0.24, 0), (0.05, 1.7)], center=(q[0], plan.y(64.4) + 14.9, -q[1]), sides=8, color=(214, 96, 30), mat=PAINT)
    ring = plan.ring("c1_pump_house")
    y = plan.y(64.4)
    gabled(m, ring, y, 5.7, 6.7, wall=(206, 198, 182), wall_mat=PANEL, roof=C["roof_greywhite"])
    r = ccw(ring)
    e = [k for k in range(4) if abs(r[k][0] - r[(k + 1) % 4][0]) < 1 and r[k][0] > -8700][0]
    a, c = r[e], r[(e + 1) % 4]
    d = (c - a) / np.linalg.norm(c - a)
    on_wall(m, a + d * 7, d, 3.4, y, y + 3.6, color=(120, 86, 58), mat=RIBBED)
    door(near, a + d * 14, d, y)
    gate_house(m, near)
    # The island in the entrance drive: grass until it was paved black
    from .ground import teardrop

    tr = teardrop(48)
    mid = tr.mean(0)
    y = g(mid) + 0.05
    black = s.main("c1_island")
    black.prism(shapely.Polygon(tr), y - 0.4, y + 0.12, color=C["sign_black"], mat=PAINT)
    o = O["c1_logo_island"]
    h = np.radians(o["heading_deg"])
    a, k = np.array([np.sin(h), np.cos(h)]), np.array([np.cos(h), -np.sin(h)])
    c = np.asarray(o["centre"], float) + a * 1.0
    mk = lambda x, z: c + k * x * 0.36 + a * z * 0.36
    # A plain abstract mark: two crossing strokes, not anybody's logo
    for pts in ([(-9, -11), (-5.4, -11), (9, 11), (5.4, 11)], [(-9, 11), (-5.4, 11), (-1.9, 5.6), (-3.7, 2.9)], [(9, -11), (5.4, -11), (1.9, -5.6), (3.7, -2.9)]):
        q = [mk(z, x) for x, z in pts]
        black.prism(shapely.Polygon(q), y + 0.12, y + 0.15, color=C["sign_white"], mat=PAINT)
    staff_gate(s.main("c1_works"), s.fine("grounds", "c1_works"))


def power(s):
    """Yards that take 161 kV: the one in the north-east served the factory; where the northern one stands trucks were parked until 2023."""
    for name, when, turn, bays, lines, seed in (("c1_sub_north", "c1_sub1", -3.7, 3, 2, 1), ("c1_sub_northeast", "always", -5.2, 2, 1, 2), ("c1_sub_southeast", "c1_sub2", -3.7, 3, 1, 3)):
        o = O[name]
        y = plan.y(o["base_elev_m"])
        m, near = s.main(when), s.fine("power", when)
        keep = []
        if name == "c1_sub_southeast":
            keep = [[(-8600, -9546), (-8480, -9546), (-8480, -9500), (-8600, -9500)]]
        substation(m, near, plan.ring(name), y, turn, bays=bays, lines=lines, seed=seed, keep=keep)
    m, near = s.main("c1_sub2"), s.fine("power", "c1_sub2")
    y = plan.y(64.4)
    # Pull-off frames over the five transformers
    for k in range(4):
        e0 = -8571.0 + k * 17.0
        aframe(m, (e0, -9546.0), (e0 + 13.0, -9546.6), y, 13.5)
    # Buses, by the photographs older ones in the north, the rest new since 2025
    for name, when in (("c1_bus_north", "c1_bus_north"), ("c1_bus_west", "c1_bus_west"), ("c1_bus_south", "c1_bus_south"), ("c1_bus_south_east", "c1_bus_south_east")):
        o = O[name]
        bus_duct(s.main(when), s.fine("power", when), o["path"], plan.y(64.5), h=o["height_m"], width=2.6, tubes=4, tube=0.17, base=g)
    for path in O["c1_bus_south_east_drops"]["paths"]:
        p = [(path[0][0], path[0][1]), (path[1][0], path[1][1])]
        bus_duct(s.main("c1_bus_south_east"), s.fine("power", "c1_bus_south_east"), p, plan.y(64.4), h=6.6, width=1.4, tubes=2, tube=0.15, step=8, base=g)
    # Tapered steel poles by the south-east field; the towers in the north belong to src/world/Grid.ts
    m = s.main("c1_sub2")
    for p in O["c1_pylons"]["instances"][3:]:
        y = g(p)
        m.tube([up(p, y - 0.5), up(p, y + 30)], [0.75, 0.36], sides=10, color=(176, 180, 180), mat=GALV)
        for h, L in ((20, 2.6), (23.5, 2.6), (27, 2.2)):
            for sx in (-1, 1):
                m.beam(up(p, y + h), up((p[0] + sx * L * 0.2, p[1] + sx * L), y + h + 0.5), 0.22, 0.26, color=(176, 180, 180), mat=GALV)


def cooling(s):
    m, near = s.main("c1_evap"), s.fine("cooling", "c1_evap")
    y = plan.y(64.4)
    ring = ccw(plan.ring("c1_evap_north"))
    # Pipes and catwalk of the north bank
    a, c = np.array([-8863.0, -9235.4]), np.array([-8735.0, -9248.2])
    pipe_rack(m, near, [a, c], y, h=3.4, width=2.0, pipes=((-0.55, 0.42), (0.45, 0.42)), step=7.0, base=g)
    rail(near, [(*p, y + 5.6) for p in (ring[0], ring[1], ring[2], ring[3], ring[0])])
    for k in range(0, 26, 3):
        e, n, _ = O["c1_evap_north"]["instances"][k]
        pipe(near, [up((e + 0.2, n - 4.6), y + 3.8), up((e + 0.1, n - 3.4), y + 3.8), up((e, n - 2.1), y + 3.0)], 0.2, sides=6)
    for n in ("c1_tank_1", "c1_tank_2"):
        o = O[n]
        tank(m, o["centre"], o["diameter_m"], o["height_m"], plan.y(64.3), roof=0.6, sides=24, fine=near)
    # Seven large towers
    m, near = s.main("c1_towers"), s.fine("cooling", "c1_towers")
    o = O["c1_tank_3"]
    tank(m, o["centre"], o["diameter_m"], o["height_m"], plan.y(64.3), roof=0.8, sides=28, fine=near)
    y = plan.y(64.6)
    G = Frame(-8680.0, -9548.7, -5.7)
    # Black mains in front of the louvres, on goalposts, turning in at the south end
    for off, r, h in ((9.2, 0.55, 0.9), (10.6, 0.55, 0.9), (9.9, 0.40, 4.4)):
        m.tube([G.at(off, 50, y + h), G.at(off, -54, y + h)], r, sides=9, color=C["pipe_black"], mat=PAINT)
    pipe(m, [G.at(9.9, -54, y + 0.9), G.at(9.9, -58, y + 0.9), G.at(9.9, -58, y + 5.2), G.at(-8, -58, y + 5.2)], 0.6, sides=9)
    pipe(m, [G.at(12.0, -50, y + 0.9), G.at(12.0, -61, y + 0.9), G.at(12.0, -61, y + 5.2), G.at(-8, -61, y + 5.2)], 0.6, sides=9)
    for v in np.arange(-52, 52, 7.4):
        for sx in (8.2, 11.8):
            m.beam(G.at(sx, v, y - 0.3), G.at(sx, v, y + 4.0), 0.2, 0.2, up=(1, 0, 0.01), color=STEEL, mat=GALV)
        m.beam(G.at(8.0, v, y + 3.9), G.at(12.0, v, y + 3.9), 0.2, 0.24, color=STEEL, mat=GALV)
        near.beam(G.at(8.2, v, y + 0.2), G.at(11.8, v, y + 3.8), 0.09, 0.09, color=STEEL, mat=GALV)
    for v in np.linspace(-44, 44, 7):
        pipe(near, [G.at(9.9, v + 1.5, y + 4.4), G.at(7.6, v + 1.5, y + 4.4), G.at(7.3, v + 1.5, y + 6.8)], 0.26, sides=7)
        pipe(near, [G.at(9.2, v - 2, y + 0.9), G.at(7.4, v - 2, y + 0.9)], 0.34, sides=7, steps=2)
    # Pump skids: galvanised frames full of pipe
    for v in np.linspace(-36, 36, 5):
        c = (19.5, v)
        w, L, h = 7.5, 10.5, 3.6
        for i in (-1, 1):
            for j in (-1, -0.33, 0.33, 1):
                m.beam(G.at(c[0] + i * w / 2, c[1] + j * L / 2, y - 0.2), G.at(c[0] + i * w / 2, c[1] + j * L / 2, y + h), 0.18, 0.18, up=(1, 0, 0.01), color=(196, 200, 200), mat=PAINT)
            m.beam(G.at(c[0] + i * w / 2, c[1] - L / 2, y + h), G.at(c[0] + i * w / 2, c[1] + L / 2, y + h), 0.18, 0.2, color=(196, 200, 200), mat=PAINT)
            m.beam(G.at(c[0] + i * w / 2, c[1] - L / 2, y + h * 0.55), G.at(c[0] + i * w / 2, c[1] + L / 2, y + h * 0.55), 0.14, 0.16, color=(196, 200, 200), mat=PAINT)
        for j in (-1, -0.33, 0.33, 1):
            m.beam(G.at(c[0] - w / 2, c[1] + j * L / 2, y + h), G.at(c[0] + w / 2, c[1] + j * L / 2, y + h), 0.18, 0.2, color=(196, 200, 200), mat=PAINT)
        for k in range(4):
            x = c[0] - w / 2 + 1.2 + k * 1.7
            m.tube([G.at(x, c[1] - L / 2 - 0.6, y + (1.0 if k % 2 else 2.7)), G.at(x, c[1] + L / 2 + 0.6, y + (1.0 if k % 2 else 2.7))], 0.26, sides=7, color=(188, 192, 192) if k % 2 else C["pipe_black"], mat=PAINT)
        for k in (-1, 0, 1):
            q = (c[0] + 1.0, c[1] + k * 3.0)
            near.tube([G.at(q[0] - 1.4, q[1], y + 0.75), G.at(q[0] + 0.3, q[1], y + 0.75)], 0.36, sides=9, color=(58, 88, 128), mat=PAINT)
            near.tube([G.at(q[0] + 0.3, q[1], y + 0.75), G.at(q[0] + 0.9, q[1], y + 0.75)], 0.5, sides=9, color=(150, 156, 158), mat=PAINT)
            near.box(G.at(q[0] - 0.3, q[1], y + 0.2), (2.8, 0.4, 1.0), yaw=YAW, color=(150, 148, 142), skip=("-y",))
    hip_tent(m, F.rect(*[k for k in (uv((-8659, -9500))[0], uv((-8659, -9500))[1] - 4, uv((-8659, -9500))[0] + 8, uv((-8659, -9500))[1] + 4)]), y, 2.8, 4.6)


def batteries(s):
    """Cable trays, switchboxes and the odd buildings beside the battery yards."""
    m, near = s.main("c1_batt_2025"), s.fine("grounds", "c1_batt_2025")
    y = plan.y(64.3)
    flat_hall(m, plan.ring("c1_south_building"), y, 5, wall=(178, 184, 184), roof=(188, 190, 186), wall_mat=RIBBED)
    door(near, (-8822.1, -9676), (0, 1), y)
    c = plan.instances("c1_tanks_horizontal")
    for e, n, _ in c:
        q = np.array([e, n])
        m.tube([up(q + [0, -5.6], y + 2.1), up(q + [0, -5.0], y + 2.1), up(q + [0, 5.0], y + 2.1), up(q + [0, 5.6], y + 2.1)], [0.8, 1.5, 1.5, 0.8], sides=16, color=C["tank_white"], mat=PAINT)
        for d in (-3.4, 3.4):
            m.box(up(q + [0, d], y + 0.5), (2.4, 1.0, 0.4), color=(150, 148, 142), skip=("-y",))
    # Portable buildings and equipment in the courtyard south of the hall
    for e, n, L, W, H, turn, col in ((-8862, -9606, 12, 3, 3, 84, (222, 222, 216)), (-8842, -9608, 12, 3, 3, 84, (222, 222, 216)), (-8798, -9612, 6, 2.5, 2.6, 84, (70, 104, 140)), (-8790, -9620, 6, 2.5, 2.6, 84, (190, 190, 184)),
                                     (-8868, -9636, 9, 3, 3.2, 95, (214, 214, 208)), (-8780, -9600, 7, 3, 2.8, 5, (150, 156, 158))):
        container(m, (e, n), (L, W, H), np.radians(turn), y, col)


def domes(s):
    """Ground station: a pad for the ten spheres, which are drawn as instances, and two cabinets."""
    m, near = s.main("c1_domes"), s.fine("grounds", "c1_domes")
    o = O["c1_starlink_gateway"]
    y = plan.y(o["base_elev_m"])
    for e, n in o["cabinets"]:
        m.box(up((e, n), y + 1.25), (2.5, 2.5, 2.5), yaw=0.08, color=(216, 218, 214), mat=PANEL, skip=("-y",))
        near.box(up((e + 1.27, n), y + 1.2), (0.05, 1.9, 0.9), yaw=0.08, color=(150, 154, 154), mat=PAINT)
    for e, n, _ in o["instances"]:
        near.box(up((e, n), y + 0.1), (3.0, 0.24, 3.0), yaw=0.08, color=(176, 173, 164), skip=("-y",))


def solar(s):
    """Modules leaning alternately east and west cover each block completely, as the preview of June 2026 shows."""
    m = s.main("c1_solar")
    near = s.fine("solar", "c1_solar")
    pitch, lean = 5.4, 2.36
    for ring in O["c1_solar"]["polygons"]:
        r = ccw(ring)
        k = int(np.argmin([p @ np.array([1.0, 1.0]) for p in r]))
        r = np.roll(r, -k, 0)
        t = (r[1] - r[0]) / np.linalg.norm(r[1] - r[0])
        n = np.array([-t[1], t[0]])
        W, L = float(np.linalg.norm(r[1] - r[0])), float(np.linalg.norm(r[2] - r[1]))
        c = max(1, int(W // pitch))
        for i in range(c):
            x = (W - c * pitch) / 2 + i * pitch
            for side in (-1, 1):
                mid = x + pitch / 2 + side * 0.03
                lo = mid + side * lean
                p0, p1 = r[0] + t * lo, r[0] + t * mid
                y0, y1 = g(p0) + 0.55, g(p1) + 0.98
                e0, e1 = g(p0 + n * L) + 0.55, g(p1 + n * L) + 0.98
                q = [up(p0, y0), up(p1, y1), up(p1 + n * L, e1), up(p0 + n * L, e0)]
                if side > 0:
                    q = [q[1], q[0], q[3], q[2]]
                nn = np.cross(np.subtract(q[1], q[0]), np.subtract(q[3], q[0]))
                m.add(q, np.tile(nn / np.linalg.norm(nn), (4, 1)), [(0, 1, 2), (0, 2, 3)], uv=[(0, 0), (2.38, 0), (2.38, L), (0, L)], color=C["pv_dark"], mat=SOLAR)
            for side in (0, 1):
                a = r[0] + t * (x + pitch / 2) + n * (L * side)
                near.beam(up(a, g(a) - 0.2), up(a, g(a) + 0.95), 0.1, 0.1, up=(1, 0, 0.01), color=STEEL, mat=GALV)
    # Inverter skids along the service road
    path = np.asarray(O["c1_solar_road"]["path"], float)
    pts, dirs = plan.along(path, 86.0, 40, 40)
    for p, t in zip(pts, dirs):
        q = p + np.array([-t[1], t[0]]) * 6.6
        m.box(up(q, g(q) + 1.35), (2.2, 2.5, 6.4), yaw=float(np.arctan2(t[0], t[1])), color=(222, 224, 220), mat=PANEL, skip=("-y",))
        near.box(up(q, g(q) + 0.06), (3.4, 0.2, 8.0), yaw=float(np.arctan2(t[0], t[1])), color=(170, 167, 158), skip=("-y",))


def crates(m, ring, base, pitch, size, h, heading, colours, seed, fill=1.0, near=None, jitter=0.12, stack=0.0, vary=0.05):
    """Rows of packed boxes in an outline; the contents are not known."""
    rng = np.random.default_rng(seed)
    poly = shapely.Polygon(ccw(ring))
    a = np.radians(heading)
    u, v = np.array([np.sin(a), np.cos(a)]), np.array([np.cos(a), -np.sin(a)])
    c = np.asarray(poly.centroid.coords[0])
    R = 90
    count = 0
    for i in np.arange(-R, R, pitch[0]):
        for j in np.arange(-R, R, pitch[1]):
            p = c + u * i + v * j
            if not poly.contains(shapely.Point(p)) or rng.random() > fill:
                continue
            col = colours[int(rng.integers(len(colours)))]
            k = 1 + (rng.random() < stack)
            hh = h * k * rng.uniform(1 - vary, 1 + vary)
            m.box(up(p + rng.normal(0, jitter, 2), base + hh / 2), (size[1], hh, size[0]), yaw=a + rng.normal(0, 0.012), skip=("-y",), color=shade(col, rng.uniform(0.9, 1.06)), mat=WRAPPED,
                  ao=lambda q: np.clip(0.55 + 0.45 * (q[:, 1] - base) / 1.6, 0, 1))
            count += 1
    return count


def stored(s):
    y = plan.y(64.5)
    white, dark, blue = (222, 226, 228), (66, 68, 62), (52, 82, 142)
    m = s.main("c1_crates")
    stock.laydown(m)
    crates(s.main("c1_crates_dark"), O["c1_crates_dark"]["polygon"], y, (4.0, 2.9), (3.6, 2.4), 2.5, 95.7, [dark, (74, 76, 70), (58, 60, 58)], 8)
    # Wrapped units set side by side without gaps: from afar one pale sheet with fine lines
    crates(s.main("c1_white_stack"), O["c1_white_stack"]["polygon"], plan.y(64.4), (5.62, 2.44), (5.58, 2.41), 2.85, 96, [(224, 230, 236), (230, 235, 240)], 9, jitter=0.0, vary=0.004)
    # South pad and yards, seen from above in June 2026
    crates(m, [(-8926, -9738), (-8903, -9738), (-8903, -9717), (-8925, -9717)], plan.y(64.1), (3.2, 2.4), (2.9, 2.1), 2.4, 95.7, [(178, 198, 214), (196, 210, 220)], 10, fill=0.9)
    crates(m, [(-8930, -9762), (-8870, -9760), (-8870, -9746), (-8930, -9748)], plan.y(64.1), (3.2, 2.4), (2.9, 2.1), 2.4, 95.7, [(178, 198, 214), white], 11, fill=0.75)
    crates(m, [(-8893, -9740), (-8870, -9740), (-8870, -9698), (-8893, -9698)], plan.y(64.1), (3.0, 2.2), (2.7, 1.9), 2.2, 95.7, [(48, 50, 52), dark], 12, fill=0.85)
    crates(m, [(-8890, -9677), (-8865, -9677), (-8865, -9663), (-8890, -9663)], plan.y(64.1), (3.0, 2.2), (2.7, 1.9), 2.4, 95.7, [(84, 82, 122), blue], 13, fill=0.9)
    crates(m, [(-8640, -9655), (-8608, -9655), (-8608, -9640), (-8640, -9640)], g((-8620, -9650)), (5.2, 2.6), (4.8, 2.2), 1.8, 100, [white, (190, 206, 218)], 14, fill=0.8)
    # Reels, pipes, containers and a crane in the northern yards
    o = np.asarray(O["c1_cable_reels"]["path"], float)
    for k in range(25):
        p = o[0] + (o[1] - o[0]) * (k + 0.5) / 25
        yy = g(p)
        m.tube([up(p + [0, -0.65], yy + 1.25), up(p + [0, 0.65], yy + 1.25)], 0.8, sides=8, caps=False, color=(40, 40, 42), mat=RUBBER)
        for d in (-0.65, 0.65):
            m.tube([up(p + [0, d - 0.05], yy + 1.25), up(p + [0, d + 0.05], yy + 1.25)], 1.25, sides=12, color=(150, 118, 82), mat=MATTE)
    for (e, n), turn in (((-8852, -9068), 20), ((-8850, -9093), 15), ((-8845, -9106), 22), ((-8584, -9654), 40)):
        yy = g((e, n))
        a = np.radians(turn)
        d, w = np.array([np.cos(a), np.sin(a)]), np.array([-np.sin(a), np.cos(a)])
        for row in range(3):
            for k in range(6 - row):
                q = np.array([e, n]) + w * (k - (5 - row) / 2) * 0.95
                m.tube([up(q - d * 6, yy + 0.45 + row * 0.8), up(q + d * 6, yy + 0.45 + row * 0.8)], 0.45, sides=7, color=(26, 27, 29), mat=PAINT)
    for (e, n, L, turn, col) in ((-8930, -9070, 12, 8, (206, 162, 40)), (-8926.5, -9070, 12, 8, (70, 120, 84)), (-8923, -9071, 12, 8, white), (-8932, -9086, 6, 95, white), (-8912, -9040, 12, 100, white), (-8892, -9030, 9, 96, white),
                                 (-8904, -9136, 12, 100, (176, 178, 174)), (-8934, -9160, 6, 10, (150, 60, 46)), (-8931, -9172, 6, 10, (60, 90, 130))):
        container(m, (e, n), (L, 2.44, 2.6), np.radians(turn), g((e, n)), col)
    # Laid-down equipment beside the main gate and in the contractor yard
    for (e, n, L, W, H, turn, col) in ((-8634, -9500, 12, 2.5, 2.7, 95, (214, 206, 180)), (-8634, -9512, 12, 2.5, 2.7, 95, (214, 206, 180)), (-8633, -9525, 12, 2.5, 2.7, 97, (214, 206, 180)), (-8632, -9538, 12, 2.5, 2.7, 97, (214, 206, 180)),
                                       (-8626, -9560, 6, 2.5, 2.6, 5, white), (-8622, -9560, 6, 2.5, 2.6, 5, white), (-8618, -9560, 6, 2.5, 2.6, 5, white), (-8614, -9560, 6, 2.5, 2.6, 5, white)):
        container(m, (e, n), (L, W, H), np.radians(turn), g((e, n)), col)
    for k, (e, n, turn) in enumerate(O["c1_cranes"]["instances"]):
        crane(m, (e, n), turn, g((e, n)), boom=35, angle=66 if k == 0 else 58)
    o = O["c1_north_tent"]
    barrel_tent(m, o["polygon"], plan.y(o["base_elev_m"]), o["height_m"], color=C["tent_white"], open_end=1, long=0)
    # Only the photograph of September 2026 shows this one
    o = O["c1_canopy_tent"]
    hip_tent(s.main("c1_canopy"), o["polygon"], plan.y(o["base_elev_m"]), 3.0, 5.0)
    for r in first_year.HALLS:
        gabled(s.main("c1_halls_then"), r, g(np.mean(r, 0)), 3.4, 4.6, wall=(214, 216, 212), roof=(232, 233, 230), along=0)


def water(s):
    """The water recycling plant on Riverport Road: two domed tanks and two basins under construction."""
    m, near = s.main("gw_site"), s.fine("water", "gw_site")
    y = plan.y(64.8)
    for n in ("gw_tank_1", "gw_tank_2"):
        o = O[n]
        r, h = o["diameter_m"] / 2, o["height_m"]
        c = up(o["centre"], y)
        m.lathe([(r, -1.5), (r, h)], center=c, sides=40, color=C["concrete_new"], mat=CONCRETE)
        dome = [(r + 0.15, h - 0.35), (r + 0.15, h), *[(r * np.cos(t), h + o["dome_rise_m"] * np.sin(t)) for t in np.linspace(0.05, np.pi / 2, 7)]]
        dome[-1] = (0.01, h + o["dome_rise_m"])
        m.lathe(dome, center=c, sides=40, color=(226, 226, 222), mat=PAINT)
        near.lathe([(0.8, 0), (0.8, 0.7), (1.0, 0.7), (0.01, 1.1)], center=(c[0], y + h + o["dome_rise_m"] - 0.1, c[2]), sides=10, color=STEEL, mat=GALV)
        t = np.array([0.6, -0.8])
        p = np.asarray(o["centre"], float) + t * (r + 0.15)
        ladder(near, p, t, y, y + h)
        for k in range(1, 6):
            near.lathe([(r + 0.0, h * k / 6 - 0.05), (r + 0.05, h * k / 6), (r, h * k / 6 + 0.05)], center=c, sides=40, color=shade(C["concrete_new"], 0.9), mat=CONCRETE)
    for n in ("gw_basin_1", "gw_basin_2"):
        r = ccw(O[n]["polygon"])
        inner, bottom = grow(r, -0.6), y - 4.6
        for p, q in zip(r, np.roll(r, -1, 0)):
            m.wall((p[0], -p[1]), (q[0], -q[1]), y - 5.2, y + 1.0, color=C["concrete_new"], mat=CONCRETE)
        for p, q in zip(inner, np.roll(inner, -1, 0)):
            m.wall((q[0], -q[1]), (p[0], -p[1]), bottom, y + 1.0, color=C["concrete_new"], mat=CONCRETE, ao=0.7)
        deck(m, shapely.Polygon(r, [inner[::-1]]), y + 1.0, color=(188, 187, 180), mat=CONCRETE)
        deck(m, inner, bottom, color=(150, 148, 140), mat=CONCRETE, ao=0.6)
        # Cross walls, the southern part still in orange plywood forms with bars standing out
        lo, hi = inner[:, 1].min(), inner[:, 1].max()
        for f, col in ((0.30, (206, 128, 62)), (0.62, C["concrete_new"])):
            line = shapely.LineString([(inner[:, 0].min() - 5, lo + (hi - lo) * f), (inner[:, 0].max() + 5, lo + (hi - lo) * f - 2.4)]).intersection(shapely.Polygon(inner))
            q = np.array(line.coords)
            m.beam(up(q[0], bottom + 2.6), up(q[1], bottom + 2.6), 0.5, 5.2, color=col, mat=MATTE if f < 0.5 else CONCRETE, caps=True)
            for t in np.linspace(0.02, 0.98, 40):
                z = q[0] + (q[1] - q[0]) * t
                near.beam(up(z, bottom + 5.2), up(z, bottom + 6.3), 0.03, 0.03, up=(1, 0, 0.01), color=(110, 78, 60), mat=PAINT)
        for k in np.linspace(0.05, 0.28, 6):
            p = np.array([inner[:, 0].min() + 0.35, lo + (hi - lo) * k])
            near.box(up(p + [0.5, 0], bottom + 2.4), (0.1, 4.6, 2.2), color=(206, 128, 62), mat=MATTE)
    pile = shapely.Polygon(ccw(O["gw_liner_pile"]["polygon"]))
    rng = np.random.default_rng(3)
    x0, y0, x1, y1 = pile.bounds
    for k in range(26):
        p = np.array([rng.uniform(x0, x1), rng.uniform(y0, y1)])
        if pile.contains(shapely.Point(p)):
            a = rng.uniform(1.2, 1.9)
            d = np.array([np.cos(a), np.sin(a)]) * 5
            m.tube([up(p - d, g(p) + 0.5 + rng.uniform(0, 0.8)), up(p + d, g(p) + 0.5 + rng.uniform(0, 0.8))], 0.42, sides=7, color=(24, 25, 27), mat=PAINT)
    for k, r in enumerate(O["gw_offices"]["polygons"]):
        if k < 2:
            flat_hall(m, r, y + 0.4, 3.1, wall=(222, 222, 216), roof=(232, 232, 228), wall_mat=RIBBED)
            q = ccw(r)
            door(near, (q[0] + q[3]) / 2 + [0, 2], (0, -1), y + 0.4)
        else:
            gabled(m, r, y, 3.4, 5.0, wall=(214, 216, 212))
    # Two signs on the fence near the entrance
    c = np.asarray(O["gw_sign"]["centre"], float)
    a = np.radians(O["gw_sign"]["facing_deg"])
    face = np.array([np.sin(a), np.cos(a)])
    t = np.array([-face[1], face[0]])
    for off, size, lines in ((0.0, (2.4, 1.8), (("COLOSSUS", 0.30, 0.55), ("WATER RECYCLING PLANT", 0.13, 0.2))), (3.0, (1.6, 0.8), (("WATER RECYCLING PLANT", 0.10, 0.02),))):
        p = c + t * off
        yy = g(p) + 1.6
        m.box(up(p, yy), (size[0], size[1], 0.06), yaw=float(np.arctan2(-t[1], t[0])), color=C["sign_black"], mat=PAINT)
        for txt, cap, dy in lines:
            q = p + face * 0.035
            near.text(txt, up(q, yy + dy - size[1] * 0.12), right=(t[0], 0, -t[1]), cap=cap, font="inter", weight=700, depth=0.01, color=C["sign_white"], mat=PAINT)


def build():
    s = Site("colossus.one", (-8800.0, -9400.0))
    for part in (halls, office, grounds, power, cooling, batteries, domes, solar, stored, water):
        part(s)
    return s
