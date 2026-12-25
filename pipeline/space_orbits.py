"""A short formula for near-circular orbits, and the fit of its numbers to better orbit models.

The app moves a satellite with eight numbers: the node, the inclination, the angle travelled from the node, its rate, how
that changes and how the change changes, and two small parts of the eccentricity. The bulge of the Earth turns the plane
and adds wobbles of a few kilometres; both follow from the inclination and the height. src/geo/orbits.ts is the same
formula.
"""
import numpy as np

MU, RE, J2 = 398600.8, 6378.135, 1.082616e-3  # WGS 72, as SGP4 has them: km3/s2, km
DAY = 86400.0
TAU = 2 * np.pi


def bulge(a):
    """Size of the wobbles, a pure number of about 0.0005."""
    return 0.5 * J2 * (RE / a) ** 2


def size(n, i):
    """Mean radius in km of an orbit that goes round n times a day, node to node."""
    a = (MU / (n * TAU / DAY) ** 2) ** (1 / 3)
    return a * (1 + bulge(a) * (7 * np.cos(i) ** 2 - 1) / 2)


def node_rate(n, i):
    """Radians a day that the plane turns. The small second part is SGP4's too: without it a week costs five kilometres."""
    k, c = bulge((MU / (n * TAU / DAY) ** 2) ** (1 / 3)), np.cos(i)
    return -3 * k * n * TAU * c * (1 - k * (0.298 + 6.138 * c * c))


def wobble(u, i, a):
    """Changes of the angle travelled, the radius, the node and the inclination within each half turn."""
    k, c, s = bulge(a), np.cos(i), np.sin(i)
    return -0.25 * k * (7 * c * c - 1) * np.sin(2 * u), 0.5 * k * a * s * s * np.cos(2 * u), 1.5 * k * c * np.sin(2 * u), 1.5 * k * c * s * np.cos(2 * u)


def place(o, t):
    """Positions in km (true equator, mean equinox) of orbits o = node, i, u, n, dn, ex, ey, bend at days t; arrays broadcast."""
    node, i, u0, n, dn, ex, ey, bend = [np.asarray(v)[..., None] for v in o]
    u = u0 + TAU * (n * t + 0.5 * dn * t * t + bend * t**3 / 6)
    a = size(n + dn * t + 0.5 * bend * t * t, i)
    du, dr, dnode, di = wobble(u, i, a)
    rate = node_rate(n, i)
    r = a * (1 - ex * np.cos(u) - ey * np.sin(u)) + dr
    w = u + 2 * (ex * np.sin(u) - ey * np.cos(u)) + du
    q, j = node + rate * t + dnode, i + di
    return np.stack([r * (np.cos(w) * np.cos(q) - np.sin(w) * np.cos(j) * np.sin(q)), r * (np.cos(w) * np.sin(q) + np.sin(w) * np.cos(j) * np.cos(q)), r * np.sin(w) * np.sin(j)], -1)


def fit(r, v, t, weight):
    """Numbers of the short formula for S satellites seen at K moments: r, v of shape S, K, 3 in km and km/s, t in days.

    `weight` says how much each moment counts.
    """
    s, k = r.shape[:2]
    root = np.sqrt(weight)
    mean = lambda y: (y * weight).sum(1) / weight.sum()
    straight = lambda y: np.linalg.lstsq(line * root[:, None], (y * root).T, rcond=None)[0].T
    radius = np.linalg.norm(r, axis=2)
    h = np.cross(r, v)
    incl = np.arccos(h[..., 2] / np.linalg.norm(h, axis=2))
    node = np.unwrap(np.arctan2(h[..., 0], -h[..., 1]), axis=1)
    line = np.stack([np.ones(k), t], 1)
    a, i, n0 = mean(radius), mean(incl), straight(node)
    speed = np.linalg.norm(v, axis=2)
    turning = np.sqrt(MU / (1 / (2 / radius - speed**2 / MU)) ** 3) * DAY
    for _ in range(3):
        q = n0[:, :1] + n0[:, 1:] * t
        c, sn = np.cos(i)[:, None], np.sin(i)[:, None]
        along = r[..., 0] * np.cos(q) + r[..., 1] * np.sin(q)
        across = -r[..., 0] * c * np.sin(q) + r[..., 1] * c * np.cos(q) + r[..., 2] * sn
        u = np.arctan2(across, along)
        du, dr, dnode, di = wobble(u, i[:, None], a[:, None])
        i, n0 = mean(incl - di), straight(node - dnode)
        # Whole turns between one moment and the next follow from the speed.
        angle = u - du - c * dnode
        turned = np.empty_like(angle)
        turned[:, 0] = angle[:, 0]
        for m in range(1, k):
            expect = turned[:, m - 1] + 0.5 * (turning[:, m] + turning[:, m - 1]) * (t[m] - t[m - 1])
            turned[:, m] = angle[:, m] + TAU * np.round((expect - angle[:, m]) / TAU)
        level = radius - dr
        a = mean(level)
        cu, su = np.cos(turned), np.sin(turned)
        m = np.zeros((s, 2 * k, 7))
        m[:, :k, 0], m[:, :k, 1], m[:, :k, 2], m[:, :k, 3], m[:, :k, 4], m[:, :k, 6] = 1, t, t * t / 2, 2 * su, -2 * cu, t**3 / 6
        m[:, k:, 3], m[:, k:, 4], m[:, k:, 5] = -cu, -su, 1
        y = np.concatenate([turned, level / a[:, None] - 1], 1)
        mt = np.swapaxes(m * np.tile(weight, 2)[:, None], 1, 2)
        x = np.linalg.solve(mt @ m, mt @ y[..., None])[..., 0]
    return n0[:, 0] % TAU, i, x[:, 0] % TAU, x[:, 1] / TAU, x[:, 2] / TAU, x[:, 3], x[:, 4], x[:, 6] / TAU


def to_teme(r, jd):
    """Turns J2000 positions into the frame of the formula: precession (IAU 1976) and the largest terms of nutation."""
    t = (np.asarray(jd) - 2451545.0) / 36525
    sec = np.pi / 648000
    z1, z2, th = [(p * t + q * t * t) * sec for p, q in ((2306.2181, 0.30188), (2306.2181, 1.09468), (2004.3109, -0.42665))]

    def about(axis, angle):
        c, s, o, e = np.cos(angle), np.sin(angle), np.zeros_like(angle), np.ones_like(angle)
        rows = {"x": [[e, o, o], [o, c, s], [o, -s, c]], "y": [[c, o, -s], [o, e, o], [s, o, c]], "z": [[c, s, o], [-s, c, o], [o, o, e]]}[axis]
        return np.moveaxis(np.array(rows), 2, 0)

    d = np.radians
    om, ls, lm = d(125.04452 - 1934.136261 * t), d(280.4665 + 36000.7698 * t), d(218.3165 + 481267.8813 * t)
    psi = (-17.2 * np.sin(om) - 1.32 * np.sin(2 * ls) - 0.23 * np.sin(2 * lm) + 0.21 * np.sin(2 * om)) * sec
    eps0 = d(23.439291 - 0.0130042 * t)
    eps = eps0 + (9.2 * np.cos(om) + 0.57 * np.cos(2 * ls) + 0.1 * np.cos(2 * lm) - 0.09 * np.cos(2 * om)) * sec
    m = about("z", -z2) @ about("y", th) @ about("z", -z1)
    m = about("x", -eps) @ about("z", -psi) @ about("x", eps0) @ m
    # The mean equinox: right ascension without the part of nutation that sidereal time leaves out.
    m = about("z", psi * np.cos(eps)) @ m
    return np.einsum("kij,kj->ki", m, r)
