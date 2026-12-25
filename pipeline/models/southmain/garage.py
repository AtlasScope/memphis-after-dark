"""Parking deck of the light, gas and water company between Main and Front Street, with its customer office on the ground floor.
Plan, deck and ramp come from the 2017 survey, bays and parapets from the street picture of its corner on Main Street."""
from southmain.kit import *  # noqa: F403
from southmain.paintings import quilt
from southmain.site import landmark

CONC = dict(color=(156, 148, 132), mat=CONCRETE)
DARK = paint(44, 44, 46)
STOREY, DECK = 3.1, 17.3


@landmark("mlgw_garage", "beale")
def mlgw_garage(p):
    """Five decks between solid parapets round a long ramp, a stair tower on every cut-off corner. v = 0 is Dr. M. L. King Avenue."""
    r = p.outline()
    k = int(np.argmin([abs(a[0]) + abs(a[1]) for a in r]))
    r = [tuple(q) for q in np.roll(r, -k, 0)]
    south, corner_se, main, _, north, _, front, _ = p.faces(r)
    for f in (south, main, north, front):
        n = int(round(f.L / 8.0))
        f.win(0, f.L, 5.05, 5.05 + 4 * STOREY, 4, n, dict(w=f.L / n - 0.42, h=1.42, recess=1.2, deck=True, use=PARKING, bar=0.002), **CONC)
        f.wall(0, f.L, 5.05 + 4 * STOREY, DECK + 1.0, **CONC)
        f.blocks([(f.L * k / n - 0.21, f.L * k / n + 0.21, -1.5, DECK + 0.3) for k in range(1, n)], 0.07, faces="flrt", fine=True, **CONC)
        f.blocks([(0, f.L, DECK + 0.92, DECK + 1.0)], 0.04, -0.2, faces="ftb", **CONC)
    # Ground floor: the customer office looks at Main Street, cars go in from both ends, the avenue has a bare wall with a door.
    pane = dict(h=3.0, mull=(1.5, 0.8), recess=0.25, bar=0.07, frame=DARK["color"], use=OFFICE, level=0.017, blinds=0.15)
    for f, gate in ((south, None), (main, 31.0), (north, None), (front, 19.0)):
        spans = [(0, f.L)] if gate is None else [(0, gate), (gate + 7.0, f.L)]
        for a, b in spans:
            if f is main and b - a > 20:
                y = f.lowest(a, b)
                f.wall(a, b, -3.0, y + 0.45, **CONC)
                f.win(a, b, y + 0.45, 4.2, 1, 6, pane | dict(w=(b - a) / 6 - 0.8), **CONC)
                f.wall(a, b, 4.2, 5.05, **CONC)
            else:
                f.wall(a, b, -3.0, 5.05, **CONC)
        if gate is not None:
            f.wall(gate, gate + 7.0, 3.4, 5.05, **CONC)
            f.hollow(gate, gate + 7.0, -3.0, 3.4, 8.0, sides="lrt", light=0.0008, prog=WITH_LAMPS, **CONC)
            f.wall(gate, gate + 7.0, -3.0, 3.4, -8.0, light=0.0008, prog=WITH_LAMPS, **CONC)
            f.blocks([(gate + 0.3, gate + 6.7, 2.7, 3.1)], 0.25, 0.1, faces="flrtb", **paint(214, 176, 60))
    main.text("DOWNTOWN COMMUNITY OFFICE", 15.0, 4.36, 0.36, 0.05, "barlow", weight=600, color=(40, 84, 150), mat=PAINT, fine=True, depth=0.03, curve=2)
    y = south.low(94.0)
    door(south, 93.2, 95.0, y + 0.05, y + 2.3, 0.03, DARK["color"], leaves=2, solid=DARK)
    # The top deck with the ramp that comes up through it.
    u0, u1, v0, v1 = 24.2, 88.5, 17.3, 36.1
    well = box(u0, v0, u1, v1)
    lid(p.b, poly(r).difference(well), DECK, color=(134, 128, 116), mat=CONCRETE)
    at = lambda u, v, y: (u, y, -v)
    quads(p.b, [[at(u0, v0, DECK - 3.2), at(u1, v0, DECK), at(u1, v1, DECK), at(u0, v1, DECK - 3.2)]], color=(126, 121, 110), mat=CONCRETE)
    quads(p.b, [[at(u0, v0, DECK - 3.2), at(u0, v1, DECK - 3.2), at(u0, v1, DECK), at(u0, v0, DECK)]], ao=0.6, **CONC)
    for v, s in ((v0, 1), (v1, -1)):
        q = [at(u0, v, DECK - 3.2), at(u0, v, DECK), at(u1, v, DECK), at(u1, v, DECK)]
        quads(p.b, [q if s > 0 else q[::-1]], ao=0.6, **CONC)
        p.b.box((sum((u0, u1)) / 2, DECK + 0.4, -v), (u1 - u0, 0.8, 0.2), skip=("-y",), **CONC)
    p.b.box((u0, DECK + 0.4, -(v0 + v1) / 2), (0.2, 0.8, v1 - v0), skip=("-y",), **CONC)
    # White lines of the stalls, seen from above only.
    lines = []
    for v in (0.6, v0 - 5.4, v1 + 0.8, 44.0):
        lines += [box(u - 0.06, v, u + 0.06, v + 4.6) for u in np.arange(12.0, 92.0, 2.7)]
    for g in lines:
        lid(p.d, g, DECK + 0.02, color=(170, 166, 156), mat=PAINT)
    # Stair towers, a storey higher than the deck, folded round the corners.
    towers = []
    for i in range(1, 8, 2):
        a, b = np.array(r[i]), np.array(r[(i + 1) % 8])
        before, after = np.array(r[i - 1]) - a, np.array(r[(i + 2) % 8]) - b
        path = shapely.LineString([a + before / np.linalg.norm(before) * 2.8, a, b, b + after / np.linalg.norm(after) * 2.8])
        ring = ccw(path.buffer(2.6, single_sided=True, join_style="mitre").union(path.buffer(-0.3, single_sided=True, join_style="mitre")).buffer(0).simplify(0.02).exterior.coords[:-1])
        towers.append(ring)
        for f in p.faces(ring):
            f.wall(0, f.L, -3.0, 20.4, **CONC)
            if f.L > 2.5:
                f.blocks([(0, f.L, h - 0.02, h + 0.02) for h in np.arange(2.9, 20, 2.92)], 0.012, faces="f", fine=True, **tone(CONC, 0.62))
        roof(p.b, ring, 19.7, 20.4, 0.25, (150, 146, 136), CONC)
    # The picture on the tower at Main Street: a quilt of our own in the colours of the mural that tells the city's civil rights story.
    ring = towers[0]
    f = min(p.faces(ring), key=lambda g: np.linalg.norm(np.array(g.plan(g.L / 2, 0)) - np.array(corner_se.plan(corner_se.L / 2, 0.3))))
    quilt(f, 0.12, f.L - 0.12, 0.35, 19.95, 3, [(84, 58, 122), (128, 40, 66), (206, 120, 122), (86, 176, 170), (52, 40, 78), (214, 176, 158)])
    unit(p, 29.8, 20.6, 3.4, 4.8, DECK - 3.0, DECK - 0.3)
    p.place(r, 20.4, basis="measured")
