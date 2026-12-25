"""What stands beside the tracks: the lorry gate of the yard on Lamar Avenue, the shops, tower and turntable of Harrison Yard and
the shops of Tennessee Yard.

Outlines from the 1.2 m aerial picture of June 2025 (USDA NAIP), heights from the 2017 laser survey. Containers, cranes and
trains move and are drawn elsewhere (yards.py, src/world/Trains.ts); light towers belong to pipeline/lights.py.
"""
import numpy as np
import shapely

from kit import CONC, CORRUGATED, GALV, PAINT, WHITE, YELLOW, Works, bars, boxes, level, quads, shell, tubes
from yards import LAMAR

LIGHT, IVORY, TARRED = (206, 208, 204), (204, 198, 184), (120, 112, 104)


def gate():
    """Ten lanes under one roof, and the portal in front of it whose cameras read the numbers of containers and chassis."""
    e0, n0, h = LAMAR
    at = lambda t, s: (e0 + np.sin(h) * t + np.cos(h) * s, n0 + np.cos(h) * t - np.sin(h) * s)
    w = Works("industry.yards-lamar", *at(-270, 196), mid=None, fine=350)
    g = float(level(*at(-262, 196)))
    c = at(-261, 197.5)
    long_ = h + np.pi / 2  # its length runs across the tracks
    boxes(w.b, w.p(*c, g + 6.55), (11.4, 0.9, 54.5), heading=long_, color=(196, 200, 198), mat=CORRUGATED, floor=True)
    boxes(w.b, w.p(*c, g + 7.03), (11.9, 0.1, 55), heading=long_, color=(204, 212, 214))
    w.block(shapely.Polygon(w.rect(*c, 54.5, 11.4, long_)), g + 6.5, 0.6)
    lanes = np.arange(172.2, 226, 5.4)
    p = np.array([at(t, s) for s in lanes for t in (-265.4, -256.6)])
    boxes(w.b, w.p(*p.T, g + 3.0), (0.3, 6.4, 0.3), heading=h, color=WHITE)
    q = np.array([at(-262, s) for s in lanes])
    boxes(w.b, w.p(*q.T, g + 0.1), (1.0, 0.36, 15), heading=long_ - np.pi / 2, color=CONC, mat=11)
    q = np.array([at(-262.5, s) for s in lanes[:7]])
    boxes(w.b, w.p(*q.T, g + 1.5), (0.8, 2.4, 1.6), heading=h, color=(212, 210, 200))
    q = np.array([at(-266.3, s + 2.7) for s in lanes[:-1]])  # a light over each lane, green while it is open
    boxes(w.b, w.p(*q.T, g + 6.5), (0.5, 0.5, 0.16), heading=h + np.pi / 2, color=(70, 220, 120), light=0.2, prog=2)
    for s in lanes[:-1]:
        for t in (-264, -258):
            w.lamp(*at(t, s + 2.7), g + 6.0, "led", 520)
    s = np.arange(171.5, 224, 3.5)
    y = g + 7.0
    A, C = [], []
    for t in (-290.3, -287.7):
        A += [w.p(*at(t, 171), y), w.p(*at(t, 171), y + 1.3)]
        C += [w.p(*at(t, 223), y), w.p(*at(t, 223), y + 1.3)]
        A += [w.p(*at(t, a), y + (1.3 if i % 2 else 0)) for i, a in enumerate(s[:-1])]
        C += [w.p(*at(t, a), y + (0 if i % 2 else 1.3)) for i, a in enumerate(s[1:])]
    bars(w.b, np.array(A), np.array(C), 0.16, color=(178, 184, 186))
    p = np.array([at(t, a) for a in (171, 188.5, 206, 223) for t in (-290.3, -287.7)])
    boxes(w.b, w.p(*p.T, g + 3.9), (0.3, 8.6, 0.3), heading=h, color=(178, 184, 186))
    q = np.array([at(-289, a + 1) for a in s[:-1]])
    boxes(w.d, w.p(*q.T, g + 6.8), (0.5, 0.45, 0.9), heading=h, color=(40, 42, 44))
    for a in s[::3]:
        w.lamp(*at(-289, a), g + 6.6, "led", 900)
    w.hall([at(-649, 173), at(-634, 173), at(-634, 184), at(-649, 184)], 7.6, wall=LIGHT, roof=(212, 214, 212), pitch=0.8, doors=1)
    w.place("intermodal-gate", "Lorry gate on Lamar Avenue", "Cameras on the portal read the numbers of box and chassis while the lorry rolls through; under the roof the driver is told where to put it.",
            "Outlines from the aerial picture of June 2025, heights from the 2017 laser survey. That cameras read the numbers is how BNSF describes its gates; the lanes' equipment is reconstructed.",
            [at(-292, 170), at(-254, 170), at(-254, 226), at(-292, 226)], g + 9)
    return w


def harrison():
    """Shops, tower and turntable in the middle of Harrison Yard."""
    w = Works("industry.yards-harrison", -1000, -8220, mid=None, fine=500)
    old, white, blue = (150, 124, 104), (210, 212, 210), (150, 162, 172)
    a = np.radians
    # The office with its tower, from which one saw the whole hump once.
    w.hall(w.rect(-1230, -8053, 45, 21, a(75)), 4.8, wall=IVORY, roof=white, windows=(3.2, 3.6, 2.0, 1.5), mat=11)
    w.hall(w.rect(-1238, -8052, 11, 9, a(75)), 13.2, wall=IVORY, roof=white, windows=(2.6, 4.2, 2.2, 1.9), mat=11)
    y = float(level(-1238, -8052))
    ring = np.array(w.rect(-1238, -8052, 12.4, 10.4, a(75)))
    for p, q in zip(ring, np.roll(ring, -1, 0)):  # the band of windows on top is still lit at night
        quads(w.b, [[w.p(*p, y + 13.6), w.p(*q, y + 13.6), w.p(*q, y + 15.6), w.p(*p, y + 15.6)]], color=(150, 176, 178), both=True, mat=3, light=0.0016, prog=2)
    w.b.prism(shapely.Polygon(w.here([tuple(q) for q in w.rect(-1238, -8052, 14, 12, a(75))])), y + 15.6, y + 16.1, color=white, mat=PAINT)
    # Car shop: a long white shed with one track through each half.
    w.hall(w.rect(-843, -8107, 97, 32, a(76)), 10.2, wall=LIGHT, roof=white, pitch=1.6, band=(2.4, 1.2, 2.4))
    w.hall(w.rect(-848.5, -8087, 95, 9, a(76)), 4.6, wall=LIGHT, roof=(196, 200, 200))
    # Diesel shop, with the vents through which engines smoke when they are tried out.
    w.hall(w.rect(-725, -8247, 41, 34, a(53)), 12.2, wall=old, roof=(206, 206, 200), mat=9, vents=4)
    w.hall([(-1150, -8265), (-1062, -8264.5), (-1062, -8277), (-1150, -8277.5)], 8.0, wall=old, roof=(210, 216, 214), pitch=1.4, mat=9)
    w.hall([(-1160, -8375), (-1062, -8374), (-1062, -8438), (-1160, -8439)], 11.4, wall=old, roof=(170, 175, 182), mat=9, vents=5)
    w.hall([(-1160, -8439), (-1062, -8438), (-1062, -8450), (-1160, -8451)], 7.4, wall=old, roof=(176, 178, 180), mat=9)
    w.hall([(-1157, -8360), (-1078, -8359), (-1078, -8374), (-1157, -8375)], 4.2, wall=LIGHT, roof=(204, 206, 204))
    w.hall([(-1185, -8415), (-1160, -8415), (-1160, -8425), (-1185, -8425)], 9.6, wall=LIGHT, roof=(204, 206, 204))
    w.hall(w.rect(-1229, -8364, 26, 12, a(90)), 4.6, wall=blue, roof=(196, 200, 200), pitch=1.0, doors=2)
    w.hall(w.rect(-1042, -8373, 13, 12, 0), 4.6, wall=blue, roof=(196, 200, 200), pitch=0.8, doors=1)
    w.hall(w.rect(-865, -8235, 12, 8, a(60)), 4.0, wall=LIGHT, roof=white, pitch=0.6)
    # Turntable: a pit with its bridge, and behind it a fan of dark strips where the stalls of a roundhouse must have been.
    e, n, r = -985.0, -8277.0, 15.2
    g = float(level(e, n + 30))
    shell(w.b, w.p(e, n, 0), [(r + 0.7, g - 0.4), (r + 0.7, g + 0.3), (r, g + 0.3), (r, g - 1.6)], 40, color=CONC, mat=11, smooth=False)
    shell(w.b, w.p(e, n, 0), [(r, g + 0.06), (0.05, g + 0.02)], 40, color=(108, 102, 94), mat=0)
    turn = a(107)
    d, o = np.array([np.sin(turn), np.cos(turn)]), np.array([np.cos(turn), -np.sin(turn)])
    m = np.array([e, n])
    boxes(w.b, w.p(e, n, g + 0.28), (4.4, 0.4, 2 * r - 0.8), heading=turn, color=(96, 84, 74), floor=True)
    for s in (-0.72, 0.72):
        A, C = m + o * s - d * (r - 0.4), m + o * s + d * (r - 0.4)
        bars(w.b, w.p(*A[:, None], g + 0.56), w.p(*C[:, None], g + 0.56), 0.09, 0.16, color=(150, 142, 134), mat=2)
    A = [m + o * 2.2 * s + d * k for s in (-1, 1) for k in (-5, 5)]
    tubes(w.b, w.p(*np.array(A).T, g + 0.4), np.repeat(w.p(*m[:, None], g + 6.6), 4, 0), 0.12, sides=5, color=GALV)  # mast for its current
    boxes(w.b, w.p(*(m + d * 11 + o * 3.2), g + 1.9), (1.9, 2.6, 2.2), heading=turn, color=YELLOW)
    w.lamp(*m, g + 6.9, "led", 700)
    A, C, Q = [], [], []
    for t in np.linspace(a(-74), a(74), 21):
        d, o = np.array([np.sin(t), np.cos(t)]), np.array([np.cos(t), -np.sin(t)])
        for s in (-0.72, 0.72):
            A.append(m + d * 28 + o * s), C.append(m + d * 51 + o * s)
        Q.append([w.p(*(m + d * k + o * s), g + 0.05) for k, s in ((28, 1.5), (28, -1.5), (51, -1.5), (51, 1.5))])
    A, C = np.array(A), np.array(C)
    quads(w.b, Q, color=(84, 72, 62), both=True, mat=0)
    bars(w.m, w.p(*A.T, g + 0.12), w.p(*C.T, g + 0.12), 0.09, 0.14, color=(110, 86, 72), mat=2)
    # Fuel for the engines, in a walled basin.
    for e, n, r, h in ((-812, -8211, 8.0, 12.0), (-843, -8205, 6.0, 9.6), (-850, -8222, 5.0, 9.6)):
        w.tank(e, n, r, h, "cone", color=(206, 204, 196))
    ring = np.array([(-835, -8200), (-826, -8191), (-797, -8191), (-788, -8200), (-788, -8226), (-797, -8235), (-826, -8235), (-835, -8226)], float)
    y = float(level(-812, -8230))
    for p, q in zip(ring, np.roll(ring, -1, 0)):
        c = (p + q) / 2
        boxes(w.b, w.p(*c, y + 0.4), (0.35, 1.5, float(np.linalg.norm(q - p))), heading=float(np.arctan2(*(q - p))), color=CONC, mat=11)
    w.place("harrison-yard", "Harrison Yard", "Known as Johnston Yard until 2009, when Canadian National had rebuilt it for 100 million dollars. The turntable is still in its pit; the fan of dark strips behind it is all that is left of the roundhouse.",
            "Outlines from the aerial picture of June 2025, heights from the 2017 laser survey, history from Canadian National's press notice of September 2009. That a roundhouse stood there is concluded from the strips.",
            [(-1255, -8035), (-790, -8070), (-690, -8250), (-1060, -8455), (-1190, -8440)], 34)
    return w


def tennessee():
    """The shops of Tennessee Yard, once the Frisco railroad's."""
    w = Works("industry.yards-tennessee", 14960, -12970, mid=None, fine=500)
    wall = (164, 156, 144)
    w.hall([(15007, -12901), (15144, -12932), (15141, -12963), (15003, -12930)], 9.8, wall=wall, roof=(182, 168, 166), pitch=0.6)
    w.hall([(14988, -12978), (15025, -12986), (15022, -13000), (14985, -12992)], 5.4, wall=LIGHT, roof=(214, 214, 210), pitch=0.8)
    w.hall(w.rect(14836, -13085, 105, 14, np.radians(131.9)), 10.4, wall=wall, roof=(204, 202, 196), pitch=1.8, doors=3, band=(2.2, 1.0, 2.2))
    w.hall(w.rect(14785, -13039, 33, 10, np.radians(131)), 5.0, wall=LIGHT, roof=(214, 214, 210), pitch=0.8)
    w.hall([(14976, -12886), (15006, -12892), (15003, -12903), (14973, -12898)], 4.4, wall=wall, roof=(180, 172, 160))
    w.hall([(14901, -12865), (14939, -12873), (14935, -12890), (14897, -12881)], 6.8, wall=(150, 120, 100), roof=(146, 108, 88), pitch=1.4, doors=2)
    # Where the old turntable was, only the round pit is left.
    g = float(level(14997, -13262))
    shell(w.b, w.p(14997, -13280, 0), [(12.8, g - 0.4), (12.8, g + 0.3), (12.1, g + 0.3), (12.1, g - 1.4)], 32, color=TARRED, mat=11, smooth=False)
    w.tank(14540, -12834, 10.5, 9.0, "cone", color=WHITE)
    w.place("tennessee-yard", "Tennessee Yard", "Engines are looked after here. Next door the cranes of the container yard run on five hundred metres of rail for every train they unload.",
            "Outlines from the aerial picture of June 2025, heights from the 2017 laser survey, name and operator (BNSF) from OpenStreetMap.",
            [(14765, -13020), (14895, -12860), (15005, -12880), (15145, -12940), (15140, -12965), (15030, -13000), (14885, -13130)], float(level(14960, -12970)) + 13)
    return w


def build():
    return [gate(), harrison(), tennessee()]
