"""The upper end of McKellar Lake: the great derrick on its circular track, the repair yard for towboats with its floating docks,
and the chemical landing between them.

Plans from the 0.3 m aerial picture of 10 June 2025 (USGS NAIP). The derrick leans in that picture; its true shape was worked
out from the lean and the shadow of its head together, which agree with the height in the FAA's obstacle file to a metre or two.
"""
import numpy as np
import shapely

from kit import CONC, RUST, WHITE, Works, boxes, level, shell, tubes
from quay import MUD, RIVER, SHEET_PILE, P, crane, float_, truss, way

RED, WINCH = (176, 42, 40), (122, 78, 60)


def derrick(w):
    """A triangular base turns on three round rails. On it stand a four-legged mast and, hinged at the front, an A-shaped boom,
    all of white pipe two metres thick."""
    hub, turn = np.array([-7641.5, -6684.3]), np.radians(23.5)
    f, r = way(turn)
    g = float(level(-7641, -6684))
    y = g + 0.5
    at = lambda a, s, z: np.array([*(hub + f * a + r * s), y + z])  # metres to the front, to the right, up
    pipe = lambda A, C, R, **k: tubes(w.b, P(w, np.array(A)), P(w, np.array(C)), np.broadcast_to(R, len(A)), sides=12, color=WHITE, mat=1, **k)
    shell(w.b, w.p(*hub, 0), [(21.2, g - 0.8), (21.2, g + 0.35), (19.2, g + 0.35), (19.2, g - 0.8)], 64, color=CONC, mat=11, smooth=False)
    for q in (19.6, 20.2, 20.8):
        shell(w.b, w.p(*hub, 0), [(q + 0.1, g + 0.35), (q + 0.1, g + 0.52), (q - 0.1, g + 0.52), (q - 0.1, g + 0.35)], 64, color=RUST, mat=2, smooth=False)
    # Spokes keep the base centred on the pin in the middle.
    a = turn + np.radians(np.arange(8) * 45 + 5)
    u = np.stack([np.sin(a), np.cos(a)], 1)
    pipe([(*(hub + v * 2.2), y + 0.8) for v in u], [(*(hub + v * 19.3), y + 0.8) for v in u], 0.32)
    shell(w.b, w.p(*hub, 0), [(2.6, g - 0.4), (2.6, y + 1.5), (2.1, y + 1.9), (0.05, y + 1.9)], 20, color=WHITE, mat=1)
    # Base: feet of the boom at the front, winches and ballast at the back.
    F = [at(18.1, s * 9.75, 2.6) for s in (1, -1)]
    B = [at(-21.0, s * 3.9, 2.6) for s in (1, -1)]
    pipe([F[0], F[0], F[1], F[0], F[1]], [F[1], B[0], B[1], (F[1] + B[1]) / 2, (F[0] + B[0]) / 2], [1.0, 1.0, 1.0, 0.5, 0.5])
    for q in F + B:  # trucks on the rails
        d = q[:2] - hub
        boxes(w.b, w.p(*q[:2], y + 0.85), (6.4, 1.3, 1.9), heading=float(np.arctan2(d[0], d[1])), color=(206, 206, 200))
        boxes(w.b, w.p(*q[:2], y + 1.9), (3.0, 1.2, 2.2), heading=float(np.arctan2(d[0], d[1])), color=WHITE)
    boxes(w.b, w.p(*at(-22.6, 0, 0)[:2], y + 3.6), (10.6, 1.2, 9.4), heading=turn, color=(214, 214, 208), floor=True)
    boxes(w.b, w.p(*at(-25.6, 0, 0)[:2], y + 2.4), (10.2, 2.6, 2.8), heading=turn, color=(186, 184, 176), mat=11)
    for i, s in enumerate((-3.4, -1.15, 1.15, 3.4)):
        q = at(-22.4 + (i % 2) * 1.2, s, 5.4)
        e = np.array([*r, 0]) * 0.85
        tubes(w.b, w.p(*(q - e)), w.p(*(q + e)), 1.15, sides=14, color=WINCH, mat=1)
        for k in (-1, 1):
            boxes(w.b, w.p(*(q + e * k * 1.08)), (0.16, 2.9, 2.9), heading=turn, color=(206, 206, 200))
    boxes(w.b, w.p(*at(-19.2, 2.6, 0)[:2], y + 5.6), (3.6, 2.8, 2.6), heading=turn, color=(224, 224, 218))
    w.rails([tuple(at(a_, s, 4.2)) for a_, s in ((-18, -5.2), (-27.2, -5.2), (-27.2, 5.2), (-18, 5.2))], mid=False)
    w.block(shapely.Polygon([tuple(at(a_, s, 0)[:2]) for a_, s in ((-18, -5.2), (-27.2, -5.2), (-27.2, 5.2), (-18, 5.2))]), y + 7)
    # Mast.
    A = at(7.0, 0, 51.0)
    pipe(F + B, [A + (*(r * s * 0.8), 0) for s in (1, -1, 1, -1)], 0.98, r1=0.8)
    e = lambda t, q: q + (A - q) * t
    pipe([e(0.42, F[0]), e(0.42, B[0]), e(0.42, F[0]), e(0.42, F[1])], [e(0.42, F[1]), e(0.42, B[1]), e(0.42, B[0]), e(0.42, B[1])], 0.42)
    boxes(w.b, w.p(*A[:2], A[2] + 0.4), (4.4, 2.6, 3.0), heading=turn, color=WHITE)
    boxes(w.b, w.p(*A[:2], A[2] + 1.8), (6.0, 0.16, 5.4), heading=turn, color=(150, 146, 140), floor=True)
    w.rails([tuple(A + (*(f * a_ + r * s), 1.9)) for a_, s in ((-2.7, -3), (2.7, -3), (2.7, 3), (-2.7, 3), (-2.7, -3))], b=w.b, color=RED, post=2.0)
    # Boom: two legs that meet under the red head.
    T = at(43.0, -0.6, 57.0)
    legs = [T + (*(r * s * 0.9 - f * 0.8), -1.8) for s in (1, -1)]
    pipe(F, legs, 0.92, r1=0.7)
    m = [F[i] + (legs[i] - F[i]) * t for t in (0.36, 0.7) for i in (0, 1)]
    pipe([m[0], m[2]], [m[1], m[3]], [0.42, 0.34])
    d = (T - (F[0] + F[1]) / 2) / np.linalg.norm(T - (F[0] + F[1]) / 2)
    n = np.cross((*r, 0), d)  # away from the ground, in the plane of the boom's travel
    for s in (-1, 1):
        c = T + np.array([*r, 0]) * s * 1.25
        q = np.array([c - d * 4.6 - n * 0.6, c - d * 4.2 + n * 0.9, c + n * 2.0, c + d * 1.1, c - n * 1.7])
        Q = P(w, q)
        w.b.flat(np.concatenate([Q, Q]), [(0, 1, 2, 3, 4), (9, 8, 7, 6, 5)], color=RED, mat=1)
    e = np.array([*r, 0]) * 1.2
    tubes(w.b, P(w, np.array([T - e, T - d * 1.6 + n * 0.8 - e])), P(w, np.array([T + e, T - d * 1.6 + n * 0.8 + e])), np.array([1.0, 0.8]), sides=16, color=(64, 62, 60), mat=2)
    # Ropes: mast to boom, boom to hook.
    s = np.linspace(-0.8, 0.8, 4)[:, None] * np.array([*r, 0])
    H = np.array([T[0], T[1], y + 9.0])
    tubes(w.b, P(w, np.concatenate([A + s + (0, 0, 1.4), T + s])), P(w, np.concatenate([T + s + n * 0.9, H + s * 0.6])), 0.07, sides=4, color=(56, 54, 52), mat=1)
    boxes(w.b, w.p(*H), (2.2, 2.4, 1.0), heading=turn, color=RED)
    boxes(w.b, w.p(H[0], H[1], H[2] - 2.4), (1.0, 2.6, 0.5), heading=turn, color=(150, 40, 38))
    # The owner's name climbs the right leg of the boom.
    p, q = F[0], legs[0]
    u = (q - p) / np.linalg.norm(q - p)
    o = np.array([*r, 0]) - u * np.dot((*r, 0), u)
    o /= np.linalg.norm(o)
    v = np.cross(o, u)
    X = lambda v_: np.array([v_[0], v_[2], -v_[1]])
    for i, c in enumerate("BARNHART"):
        m = p + (q - p) * (0.24 + i * 0.068) + o * 0.9 - v * 0.62
        w.b.text(c, w.p(*m), right=X(u), up=X(v), cap=1.25, font="archivo-black", depth=0.05, color=(52, 54, 58), mat=1)
    w.lamp(*at(-22, 0, 0)[:2], y + 8.6, "led", 900)
    w.lamp(*at(17, 0, 0)[:2], y + 6.0, "led", 900)
    w.lamp(*A[:2], A[2] + 3.4, "led", 700)
    boxes(w.f, w.p(*hub, y + 3), (14, 3, 36), heading=turn, color=(200, 200, 194))
    for a_, c in [(q, A) for q in F + B] + [(q, T) for q in F]:
        tubes(w.f, w.p(*a_[:, None]), w.p(*c[:, None]), 0.8, sides=4, color=(206, 206, 200), mat=1)
    # The wharf: cells of sheet piles side by side, filled, with the river's scallops between them.
    a, c, top = np.array([-7698.0, -6681.5]), np.array([-7611.0, -6729.0]), float(level(-7655, -6698))
    for i, t in enumerate(np.linspace(0, 1, 9)):
        q = w.p(*(a + (c - a) * t), 0)
        shell(w.b, q, [(6.6, -9), (6.6, 3.2), (6.6, 6.4), (6.6, 9.2)], 24, color=MUD, mat=12, stain=0.1, seed=i)
        shell(w.b, q, [(6.6, 9.2), (6.6, top)], 24, color=SHEET_PILE, mat=12, stain=0.14, seed=i + 20)
        shell(w.b, q, [(6.6, top), (6.45, top + 0.12), (0.02, top + 0.06)], 24, color=(168, 164, 154), mat=0, smooth=False)
    q = [np.array([-7669.5, -6706.5]), np.array([-7655.0, -6717.0])]
    tubes(w.b, w.p(*np.array([(*q[0], 8.4), (*q[0], -8), (*q[1], -8)]).T), w.p(*np.array([(*q[1], 8.4), (*q[0], 9.6), (*q[1], 9.6)]).T), np.array([0.55, 0.7, 0.7]), sides=10, color=(188, 178, 140), mat=1)
    # Rings of steel plate waiting on the yard, and a round pit that a pressure vessel was once built in.
    for e_, n_, rad in ((-7656.2, -6646.8, 2.2), (-7655.0, -6652.4, 2.5), (-7662.4, -6656.8, 2.4)):
        z = float(level(e_, n_))
        shell(w.b, w.p(e_, n_, 0), [(rad, z - 0.2), (rad, z + 2.0), (rad - 0.12, z + 2.0), (rad - 0.12, z + 0.1)], 24, color=(172, 168, 160), mat=1, smooth=False)
    z = float(level(-7606, -6691))
    shell(w.b, w.p(-7606, -6691, 0), [(5.6, z - 0.4), (5.6, z + 0.6), (4.6, z + 0.6), (4.6, z + 0.1), (0.05, z + 0.08)], 28, color=(158, 134, 110), mat=11, smooth=False)
    # The city's list of buildings has the wharf as a house.
    w.plans.append([(-7726, -6650), (-7690, -6655), (-7640, -6660), (-7598, -6688), (-7586, -6742), (-7625, -6750), (-7726, -6692)])
    w.place("ichabod", "Ichabod, the 1,250-ton derrick", "Barnhart Crane and Rigging lifts here what is too heavy for any road: a turning derrick with an A-shaped boom, on three rails laid in a circle.",
            "Shape worked out from lean and shadow in the aerial picture of 10 June 2025, height from the FAA's obstacle file, capacity, name and rails from the Corps of Engineers' port series. Which way the boom points is as in that picture.",
            [(-7675, -6735), (-7605, -6735), (-7605, -6632), (-7675, -6632)], y + 59)


def repair(w):
    """Floating docks, workshops and barges side by side, all moored to the bank by two steel ramps."""
    t = np.radians(32.5)
    d, o = way(t)
    rust, deck = (122, 92, 76), (138, 100, 78)
    put = lambda e, n, L, wide, **k: float_(w, np.array([e, n]) + d * L / 2, np.array([e, n]) - d * L / 2, wide, **{"lamps": 0, "rails": False, "color": rust, "deck": deck, **k})
    cross = lambda e, n, L, wide, **k: float_(w, np.array([e, n]) - o * L / 2, np.array([e, n]) + o * L / 2, wide, **{"lamps": 0, "rails": False, "color": rust, "deck": deck, **k})
    put(-7535.2, -6817.2, 74, 13.5, high=1.6, lamps=3, rails=True)
    cross(-7489.5, -6814.5, 60, 15, high=1.6, deck=(84, 86, 98), lamps=3, rails=True)
    for a, c in (((-7506.5, -6772.5), (-7515.0, -6786.0)), ((-7477.5, -6792.5), (-7487.0, -6807.0))):
        truss(w, (*a, float(level(*a)) + 0.2), (*c, RIVER + 1.8), 4.4, 1.5, color=(128, 88, 70), step=3.0)
    # The two docks: a deck that is sunk under a boat and pumped out again, between two walls that stay above water.
    for e, n, L, wide, high in ((-7522.3, -6833.2, 43.5, 15.2, 5.4), (-7493.0, -6845.8, 38, 24, 6.6)):
        m = np.array([e, n])
        boxes(w.b, w.p(e, n, RIVER + 0.1), (wide, 1.5, L), heading=t, color=(118, 78, 62), floor=True)
        for s in (-1, 1):
            q = m + o * s * (wide / 2 - 1.1)
            boxes(w.b, w.p(*q, RIVER + high / 2), (2.2, high, L * 0.96), heading=t, color=(136, 94, 78))
            boxes(w.b, w.p(*q, RIVER + high + 0.04), (2.4, 0.1, L * 0.96), heading=t, color=(150, 122, 100))
            w.rails([(*(m + o * s * (wide / 2 - 0.2) + d * x), RIVER + high) for x in (-L * 0.47, L * 0.47)], mid=False)
            w.lamp(*q, RIVER + high + 5, "led", 900)
        w.block(shapely.Polygon(w.rect(e, n, L, wide, t)), RIVER + 1, 0.4)
    put(-7509.5, -6837.0, 37, 9.5, high=1.5, color=(132, 80, 66), deck=(144, 88, 70))
    # Workshops under a white roof, and the office at their upper end.
    m, *_ = put(-7472.3, -6854.3, 52, 16, high=1.5, house=(0, 49, 14.4, 7.0, (214, 214, 206)), lamps=0)
    for x in np.arange(-20, 21, 4.0):
        boxes(w.b, w.p(*(m + d * x + o * 2.6), RIVER + 8.64), (2.6, 0.1, 0.8), heading=t, color=(120, 124, 120))
    put(-7455.6, -6821.8, 15, 14, high=1.5, house=(0, 12.6, 11.6, 4.6, (218, 218, 212)), rails=True)
    # What lies outside of them: hulls that wait, and the barges the yard works from.
    put(-7541.0, -6867.5, 30, 14, high=1.8)
    put(-7526.0, -6876.0, 46, 8.5, high=1.6, color=(150, 126, 98), deck=(164, 140, 110))
    put(-7510.5, -6878.0, 34, 14, high=1.6, deck=(128, 98, 80))
    put(-7497.0, -6881.0, 32, 4.5, high=2.2, color=(140, 116, 96))
    cross(-7455.0, -6887.0, 36, 8, high=1.7, color=(158, 134, 104), deck=(172, 148, 116))
    cross(-7576.0, -6824.5, 50, 13, high=1.7, color=(136, 118, 100), deck=(150, 130, 106))
    cross(-7567.0, -6814.0, 40, 11, high=1.7, color=(206, 206, 200), deck=(190, 190, 184))
    for x, c in ((-13, (48, 62, 92)), (-7, (48, 62, 92)), (4, (170, 160, 140)), (10, (54, 66, 92))):
        q = np.array([-7567.0, -6814.0]) + o * x
        boxes(w.b, w.p(*q, RIVER + 2.9), (4.6, 2.4, 5.4), heading=t, color=c)
    crane(w, -7571.0, -6828.0, RIVER + 1.7, t + 2.2, boom=24, angle=30, color=(196, 170, 160), crawler=True, size=0.8)
    crane(w, -7531.0, -6884.0, RIVER + 1.6, t + 2.9, boom=20, angle=38, color=RED, crawler=True, size=0.8)
    w.plans.append([(-7560, -6790), (-7470, -6795), (-7425, -6830), (-7440, -6930), (-7560, -6930)])
    w.place("repair-yard", "Repair yard for towboats", "Boats and barges are lifted out of the water here by two floating docks, one of 1,000 and one of 500 tons.",
            "Outlines from the aerial picture of 10 June 2025; the docks' capacity and the owner, Wepfer Marine, from the Corps of Engineers' port series. Heights assumed. Boats lie where they lay in that picture only by chance.",
            [(-7600, -6812), (-7520, -6782), (-7440, -6820), (-7440, -6900), (-7540, -6900)], RIVER + 11, RIVER)


def soda(w):
    """Domed tanks behind the bank, the long pipe bridge and its two pontoons."""
    g = float(level(-7315, -6810))
    alu = (188, 192, 194)
    for e, n in ((-7330.5, -6800.6), (-7315.5, -6809.6), (-7300.0, -6818.7)):
        w.tank(e, n, 7.3, 14.4, "cone", rise=2.0, color=alu, top_color=(198, 202, 204), stair=False, girder=False, base=g)
    for e, n in ((-7320.0, -6818.8), (-7316.2, -6821.2), (-7312.3, -6823.5), (-7308.4, -6825.9), (-7304.5, -6828.3), (-7300.7, -6830.7)):
        w.tank(e, n, 1.9, 5.4, "cone", rise=0.5, color=WHITE, stair=False, girder=False)
    for e, n in ((-7295.6, -6798.2), (-7292.4, -6800.1), (-7289.1, -6802.2), (-7299.4, -6803.6), (-7285.9, -6804.1), (-7296.2, -6805.6), (-7282.9, -6806.1), (-7293.0, -6807.6), (-7289.8, -6809.6), (-7286.8, -6811.6)):
        w.tank(e, n, 1.7, 9.4, "cone", rise=0.5, color=(212, 214, 210), stair=False, girder=False)
    truss(w, (-7332, -6799, g + 17.0), (-7299, -6819.5, g + 17.0), 1.4, 1.2)
    a, m, c = (-7288.5, -6830.0, float(level(-7288, -6830)) + 0.8), (-7331.5, -6898.0, 11.5), (-7350.0, -6931.5, RIVER + 3.2)
    truss(w, a, m, 2.2, 2.0, step=3.0)
    truss(w, m, c, 2.2, 2.0, step=3.0)
    q = np.array([(-7331.5 + x, -6898.0 + z) for x, z in ((-1.6, 1.0), (1.6, -1.0))])
    tubes(w.b, w.p(*q.T, -6), w.p(*q.T, 12.5), 0.35, sides=8, color=(108, 88, 74), mat=1)
    p = np.array([a, m, c])
    for s in (-0.6, 0.0, 0.6):
        w.b.tube(w.p(p[:, 0] + s, p[:, 1] - s * 0.6, p[:, 2] + 0.35), 0.13, sides=6, color=alu, mat=1)
    float_(w, (-7371, -6915), (-7326.5, -6943), 9.5, high=1.6, color=(112, 78, 64), deck=(108, 76, 64), lamps=1)
    float_(w, (-7383, -6927.5), (-7352, -6948), 16, high=1.6, color=(120, 84, 68), deck=(136, 96, 78), house=(-4, 6, 4.6, 3.0, (206, 200, 170)), lamps=1)
    w.plans += [[(-7394, -6903), (-7318, -6903), (-7318, -6962), (-7394, -6962)], [(-7342, -6791), (-7322, -6791), (-7288, -6812), (-7288, -6835), (-7305, -6835), (-7342, -6812)]]
    w.place("caustic-soda-dock", "Caustic soda landing", "Barges bring caustic soda here; it runs through pipes on a bridge 120 metres long into three tanks behind the bank, 1.4 million gallons in all.",
            "Outlines from the aerial picture of 10 June 2025, tank heights from the 2017 laser survey; cargo and capacity from the Corps of Engineers' port series, which lists the dock for Vertex Chemical.",
            [(-7340, -6795), (-7280, -6795), (-7280, -6835), (-7345, -6950), (-7380, -6940)], g + 17)


def build():
    w = Works("industry.lake", -7490, -6790, mid=None, fine=600)
    derrick(w), repair(w), soda(w)
    return [w]
