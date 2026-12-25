"""Trees grown bud by bud, for the near models and for the pictures of the distant ones.

Every year each bud measures its light in a grid of shade, the tree shares its strength among the buds that did
well, and those shoot towards the light; limbs that no longer earn their keep are shed. (After Palubicki and others,
"Self-organizing tree models for image synthesis", 2009; written from the paper.) The outline a species reaches in
the open or in a wood limits where buds may grow. Twigs are small templates set on the last shoots.

    python pipeline/tree_forms.py sheet.png [form ...]      a contact sheet of bare trees, to judge them by eye
"""
from __future__ import annotations

import sys
from dataclasses import dataclass, field

import numpy as np
from numba import njit

UP = 1  # model space here: x, y up, z


@dataclass
class Form:
    name: str
    height: float
    radius: float
    base: float  # height of the lowest limbs as a share of the tree
    profile: tuple[float, ...]  # crown radius from the lowest limbs to the top, as shares of `radius`
    years: int = 18
    lam: float = 0.5  # above a half the leader wins, below it the side shoots do
    alpha: float = 2.0
    step: float = 0.3
    angle: tuple[float, float] = (50, 10)
    light: float = 0.5  # how hard shoots turn to the light
    lift: tuple[float, float, float] = (0.6, 0.15, 0.05)  # upward pull on the trunk, on limbs, on finer wood
    shed: float = 0.12
    stems: int = 1
    lean: float = 0.03
    ring: float = 0.0  # several stems stand on a ring of this radius
    lobes: float = 1.0  # how far the outline strays from its profile; above 1 the top is uneven as well
    wobble: float = 0.09
    trunk: float = 0.3  # trunk radius at 1.4 m
    spray: str = 'oak'
    size: float = 0.9  # length of a twig spray, metres
    fill: float = 0.35  # chance of a side spray on thin wood, per half metre
    droop: float = 0.0
    seeds: tuple[int, ...] = (1,)
    evergreen: bool = False
    tips: int = 2600  # most sprays kept
    extra: dict = field(default_factory=dict)


FORMS: list[Form] = [
    # Willow oak and water oak, grown in the open: the tree of Memphis streets and parks.
    Form('oak', 21, 9.2, 0.17, (0.62, 0.9, 1, 0.98, 0.9, 0.74, 0.5, 0.12), years=21, lam=0.46, alpha=2.6, angle=(52, 11), light=0.42,
         lift=(0.3, 0.10, 0.02), shed=0.10, trunk=0.42, spray='oak', size=0.95, seeds=(3, 8)),
    # American elm and hackberry: limbs that rise together and arch out.
    Form('vase', 19, 9.0, 0.24, (0.22, 0.5, 0.78, 0.95, 1, 0.9, 0.62, 0.15), years=21, lam=0.47, angle=(38, 9), light=0.45,
         lift=(0.35, 0.16, -0.05), shed=0.11, trunk=0.34, spray='fine', size=0.95, droop=0.12, seeds=(5, 12), alpha=2.6),
    # Tulip poplar, sweetgum, red maple, ginkgo: a leader and an oval crown, rounded at the top once they are grown.
    Form('upright', 23, 6.0, 0.16, (0.5, 0.79, 0.95, 1, 0.98, 0.89, 0.71, 0.28), years=21, lam=0.535, angle=(55, 9), light=0.3,
         lift=(0.8, 0.32, 0.12), shed=0.10, trunk=0.32, spray='broad', size=0.85, seeds=(2, 9), alpha=2.4, lobes=1.5),
    # Cottonwood, sycamore, silver maple of the river bottoms: great limbs that rise from a short bole, no two crowns alike.
    Form('bottom', 27, 9.2, 0.2, (0.52, 0.82, 1, 0.98, 0.93, 0.81, 0.61, 0.24), years=24, lam=0.5, angle=(50, 13), light=0.38,
         lift=(0.58, 0.29, 0.10), shed=0.14, trunk=0.42, spray='broad', size=1.05, step=0.36, seeds=(4, 11), alpha=3.4, lobes=2.1),
    # Black willow at the water's edge, several stems from one root.
    Form('willow', 12, 5.4, 0.12, (0.5, 0.8, 0.98, 1, 0.92, 0.75, 0.48, 0.12), years=16, lam=0.49, angle=(36, 11), light=0.5,
         lift=(0.35, 0.14, 0.02), shed=0.09, stems=4, lean=0.3, trunk=0.13, spray='fine', size=0.85, wobble=0.12, tips=1900, seeds=(6,), ring=0.35, alpha=2.4),
    # Bald cypress of the bayous: a tapering spire, feathery in summer, bare in winter.
    Form('cypress', 24, 4.6, 0.12, (1, 0.98, 0.9, 0.78, 0.64, 0.48, 0.3, 0.05), years=22, lam=0.56, angle=(76, 8), light=0.25,
         lift=(1.2, 0.02, 0.02), shed=0.08, trunk=0.42, spray='cypress', size=0.62, tips=2400, seeds=(7,), alpha=2.5),
    # Loblolly pine: a straight mast below billows of dark tufts, broader in a park than in a stand.
    Form('pine', 24, 6.2, 0.38, (0.5, 0.82, 1, 1, 0.94, 0.8, 0.58, 0.2), years=24, lam=0.5, angle=(68, 12), light=0.4,
         lift=(0.9, 0.16, 0.10), shed=0.15, trunk=0.28, spray='pine', size=0.74, tips=2600, fill=1.0, evergreen=True, seeds=(3,), alpha=3.0, step=0.33),
    # Southern magnolia: a dark dense cone that keeps its skirts to the ground.
    Form('magnolia', 15, 5.6, 0.05, (0.92, 1, 0.98, 0.9, 0.77, 0.6, 0.38, 0.08), years=17, lam=0.53, angle=(62, 9), light=0.35,
         lift=(0.9, 0.12, 0.05), shed=0.05, trunk=0.3, spray='magnolia', size=0.62, tips=2600, fill=0.6, evergreen=True, seeds=(5,), alpha=2.4),
    # Crepe myrtle, redbud, dogwood: several slim stems and a low umbrella.
    Form('small', 6.2, 3.1, 0.2, (0.45, 0.75, 0.95, 1, 0.95, 0.8, 0.5, 0.15), years=15, lam=0.47, angle=(34, 9), light=0.4,
         lift=(0.35, 0.2, 0.05), shed=0.07, stems=4, lean=0.32, step=0.2, trunk=0.06, spray='fine', size=0.5, tips=900, seeds=(9,), ring=0.12, alpha=2.4),
    # Bradford pear: a tight upright egg of a tree.
    Form('pear', 11, 4.2, 0.14, (0.6, 0.92, 1, 0.95, 0.82, 0.62, 0.38, 0.08), years=19, lam=0.475, angle=(29, 6), light=0.3,
         lift=(0.45, 0.3, 0.16), shed=0.03, step=0.24, trunk=0.17, spray='fine', size=0.7, tips=1900, seeds=(4,), alpha=3.6),
    # Red cedar, holly, arborvitae: small dense evergreens.
    Form('cedar', 9, 2.7, 0.04, (0.95, 1, 0.95, 0.86, 0.72, 0.54, 0.33, 0.06), years=18, lam=0.555, angle=(58, 9), light=0.25,
         lift=(1.2, 0.2, 0.1), shed=0.03, step=0.17, trunk=0.13, spray='cedar', size=0.42, tips=1900, evergreen=True, seeds=(8,), alpha=2.6),
    # A street tree in its first ten years.
    Form('young', 6.0, 1.75, 0.3, (0.6, 0.95, 1, 0.9, 0.74, 0.55, 0.34, 0.08), years=13, lam=0.53, angle=(44, 9), light=0.3,
         lift=(1.0, 0.25, 0.1), shed=0.05, step=0.17, trunk=0.045, spray='fine', size=0.5, tips=330, fill=0.5, seeds=(6,), alpha=2.6),
    # Privet, sumac, young willow: undergrowth and hedgerow.
    Form('shrub', 3.2, 1.9, 0.0, (0.7, 0.95, 1, 0.92, 0.8, 0.66, 0.5, 0.25), years=12, lam=0.46, angle=(38, 13), light=0.4,
         lift=(0.45, 0.3, 0.12), shed=0.04, stems=9, lean=0.42, step=0.13, trunk=0.022, spray='fine', size=0.5, tips=650, seeds=(3,), alpha=2.6, ring=0.7, lobes=2.4),
]
BY_NAME = {f.name: f for f in FORMS}


@njit(cache=True)
def _noise(state):
    # xorshift: the same tree for the same seed on every machine
    x = state[0]
    x ^= (x << np.uint64(13)) & np.uint64(0xFFFFFFFFFFFFFFFF)
    x ^= x >> np.uint64(7)
    x ^= (x << np.uint64(17)) & np.uint64(0xFFFFFFFFFFFFFFFF)
    state[0] = x
    return float(x >> np.uint64(11)) / 9007199254740992.0


@njit(cache=True)
def _gauss(state):
    s = 0.0
    for _ in range(6):
        s += _noise(state)
    return (s - 3.0) * 1.4142


@njit(cache=True)
def _unit(x, y, z):
    d = (x * x + y * y + z * z) ** 0.5
    if d < 1e-9:
        return 0.0, 1.0, 0.0
    return x / d, y / d, z / d


@njit(cache=True)
def _side(dx, dy, dz, ang, roll):
    """A direction at `ang` to d, turned by `roll` about it."""
    if abs(dy) < 0.95:
        ux, uy, uz = _unit(dz, 0.0, -dx)
    else:
        ux, uy, uz = 1.0, 0.0, 0.0
        k = ux * dx + uy * dy + uz * dz
        ux, uy, uz = _unit(ux - k * dx, uy - k * dy, uz - k * dz)
    vx = dy * uz - dz * uy
    vy = dz * ux - dx * uz
    vz = dx * uy - dy * ux
    c, s = np.cos(roll), np.sin(roll)
    ca, sa = np.cos(ang), np.sin(ang)
    return _unit(dx * ca + (ux * c + vx * s) * sa, dy * ca + (uy * c + vy * s) * sa, dz * ca + (uz * c + vz * s) * sa)


@njit(cache=True)
def _grow(height, radius, base, prof, years, lam, alpha, step, ang, ang_sd, eps, lift, shed, stems, lean, wobble, ring, lobes, seed, cap):
    state = np.array([np.uint64(seed * 7919 + 104729)], dtype=np.uint64)
    for _ in range(8):
        _noise(state)
    cell = 1.13 * step
    nx = int((2.6 if lobes <= 1 else 3.2) * radius / cell) + 8
    ny = int(1.15 * height / cell) + 8
    ox = nx // 2
    shade = np.zeros((nx, ny, nx), np.float32)
    pos = np.zeros((cap, 3), np.float64)
    dr = np.zeros((cap, 3), np.float64)
    parent = np.full(cap, -1, np.int32)
    main = np.full(cap, -1, np.int32)  # next piece of the same axis
    lat = np.full(cap, -1, np.int32)  # first piece of the side branch
    bud = np.zeros((cap, 3), np.float64)  # direction of the side bud
    alive = np.zeros(cap, np.int8)  # 1 the side bud can still shoot
    order = np.zeros(cap, np.int16)
    Q = np.zeros(cap, np.float64)
    V = np.zeros(cap, np.float64)
    qlat = np.zeros(cap, np.float64)
    qend = np.zeros(cap, np.float64)
    size = np.zeros(cap, np.int32)
    n = 0
    for s in range(stems):
        a = 2.39996 * s + _noise(state)
        tilt = lean * (0.6 + 0.6 * _noise(state)) if stems > 1 else lean * _noise(state)
        dx, dy, dz = _unit(np.cos(a) * tilt, 1.0, np.sin(a) * tilt)
        pos[n] = (np.cos(a) * ring, 0.0, np.sin(a) * ring)
        dr[n] = (dx, dy, dz)
        n += 1
    roll = np.zeros(cap, np.float64)
    np_prof = len(prof)

    def outside(x, y, z, grown):
        h = height * grown
        t = (y / h - base * grown) / max(1e-3, 1.0 - base * grown)
        if t > 1.0:
            return True
        r = (x * x + z * z) ** 0.5
        if t < 0.0:
            return r > 0.16 * radius * grown and y < base * h * 0.9
        if lobes > 1.0:
            t *= 1.0 + 0.12 * (lobes - 1.0) * min(1.0, 2.0 * r / (radius * grown)) * (1.0 + np.sin(2.0 * np.arctan2(z, x) + 1.3 * seed))
            if t > 1.0:
                return True
        f = t * (np_prof - 1)
        i = min(int(f), np_prof - 2)
        e = prof[i] + (prof[i + 1] - prof[i]) * (f - i)
        # Lobes keep the outline from looking clipped.
        w = 1.0 + lobes * (0.13 * np.sin(3.0 * np.arctan2(z, x) + seed + 2.1 * t) + 0.09 * np.sin(5.0 * np.arctan2(z, x) - 1.7 * seed + 5.0 * t))
        return r > radius * grown * e * w

    qmax = 7
    for year in range(years):
        grown = min(1.0, 0.16 + 0.84 * ((year + 1) / years) ** 0.85)
        # shade cast by everything that carries leaves this year
        shade[:] = 0
        for i in range(n):
            if main[i] >= 0 and alive[i] == 0:
                continue
            gx = int(pos[i, 0] / cell + ox)
            gy = int(pos[i, 1] / cell)
            gz = int(pos[i, 2] / cell + ox)
            for q in range(qmax):
                y = gy - q
                if y < 0:
                    break
                ds = 0.22 * 1.85 ** (-q)
                for a in range(max(0, gx - q), min(nx, gx + q + 1)):
                    for b in range(max(0, gz - q), min(nx, gz + q + 1)):
                        shade[a, y, b] += ds
        # light at each bud
        for i in range(n):
            qlat[i] = 0
            qend[i] = 0
            gx = min(max(int(pos[i, 0] / cell + ox), 0), nx - 1)
            gy = min(max(int(pos[i, 1] / cell), 0), ny - 1)
            gz = min(max(int(pos[i, 2] / cell + ox), 0), nx - 1)
            q = max(1.0 - shade[gx, gy, gz] + 0.22, 0.0)
            if outside(pos[i, 0], pos[i, 1], pos[i, 2], grown):
                q = 0.0
            if main[i] < 0:
                qend[i] = q
            if alive[i] == 1 and lat[i] < 0:
                qlat[i] = q * 0.9
        for i in range(n - 1, -1, -1):
            q = qend[i] + qlat[i]
            c = 1
            if main[i] >= 0:
                q += Q[main[i]]
                c += size[main[i]]
            if lat[i] >= 0:
                q += Q[lat[i]]
                c += size[lat[i]]
            Q[i] = q
            size[i] = c
        # what a limb earns against what it costs
        if year > 2:
            for i in range(n):
                j = lat[i]
                if j >= 0 and size[j] > 3 and Q[j] / size[j] < shed * (0.8 + 0.4 * _noise(state)):
                    lat[i] = -1
                    alive[i] = 0
            keep = np.zeros(cap, np.int32) - 1
            m = 0
            for i in range(n):
                p = parent[i]
                ok = p < 0 or (keep[p] >= 0 and (main[p] == i or lat[p] == i))
                if not ok:
                    continue
                keep[i] = m
                m += 1
            for i in range(n):
                k = keep[i]
                if k < 0:
                    continue
                pos[k] = pos[i]
                dr[k] = dr[i]
                bud[k] = bud[i]
                alive[k] = alive[i]
                order[k] = order[i]
                roll[k] = roll[i]
                Q[k] = Q[i]
                qlat[k] = qlat[i]
                qend[k] = qend[i]
                parent[k] = keep[parent[i]] if parent[i] >= 0 else -1
                mm, ll = main[i], lat[i]
                main[k] = keep[mm] if mm >= 0 else -1
                lat[k] = keep[ll] if ll >= 0 else -1
            for i in range(m, n):
                main[i] = lat[i] = parent[i] = -1
                alive[i] = 0
            n = m
            for i in range(n - 1, -1, -1):
                q = qend[i] + qlat[i]
                if main[i] >= 0:
                    q += Q[main[i]]
                if lat[i] >= 0:
                    q += Q[lat[i]]
                Q[i] = q
        # strength flows from the root to the buds
        n0 = n
        for i in range(n0):
            if parent[i] < 0:
                V[i] = alpha * Q[i]
            qm = Q[main[i]] if main[i] >= 0 else qend[i]
            ql = Q[lat[i]] if lat[i] >= 0 else qlat[i]
            l = lam + (0.03 if order[i] == 0 else 0.0)
            d = l * qm + (1 - l) * ql
            vm = V[i] * l * qm / d if d > 1e-9 else 0.0
            vl = V[i] - vm if d > 1e-9 else 0.0
            for side in range(2):
                child = main[i] if side == 0 else lat[i]
                v = vm if side == 0 else vl
                if child >= 0:
                    V[child] = v
                    continue
                if side == 1 and alive[i] != 1:
                    continue
                k = int(v)
                if k < 1 or n + k >= cap:
                    continue
                k = min(k, 5)
                ln = step * min(v / k, 1.5) * (0.8 + 0.4 * _noise(state))
                if side == 0:
                    dx, dy, dz = dr[i, 0], dr[i, 1], dr[i, 2]
                    o = order[i]
                else:
                    dx, dy, dz = bud[i, 0], bud[i, 1], bud[i, 2]
                    o = order[i] + 1
                    alive[i] = 0
                last = i
                turn = roll[i]
                px, py, pz = pos[i, 0], pos[i, 1], pos[i, 2]
                up = lift[0] if o == 0 else (lift[1] if o == 1 else lift[2])
                for m in range(k):
                    gx = min(max(int(px / cell + ox), 1), nx - 2)
                    gy = min(max(int(py / cell), 1), ny - 2)
                    gz = min(max(int(pz / cell + ox), 1), nx - 2)
                    lx = shade[gx - 1, gy, gz] - shade[gx + 1, gy, gz]
                    ly = shade[gx, gy - 1, gz] - shade[gx, gy + 1, gz]
                    lz = shade[gx, gy, gz - 1] - shade[gx, gy, gz + 1]
                    gl = (lx * lx + ly * ly + lz * lz) ** 0.5
                    if gl > 1e-6:
                        lx, ly, lz = lx / gl, ly / gl, lz / gl
                    e = eps * (0.35 if o == 0 else 1.0)
                    dx, dy, dz = _unit(
                        dx + e * lx + wobble * _gauss(state),
                        dy + e * ly * 0.7 + up + wobble * _gauss(state),
                        dz + e * lz + wobble * _gauss(state),
                    )
                    px += dx * ln
                    py += dy * ln
                    pz += dz * ln
                    if py < 0.12:
                        break
                    if outside(px, py, pz, grown):
                        break
                    j = n
                    n += 1
                    pos[j] = (px, py, pz)
                    dr[j] = (dx, dy, dz)
                    parent[j] = last
                    order[j] = o
                    main[j] = lat[j] = -1
                    turn += 2.39996 + 0.35 * _gauss(state)
                    roll[j] = turn
                    a = (ang + ang_sd * _gauss(state)) * 0.0174533
                    bx, by, bz = _side(dx, dy, dz, a, turn)
                    bud[j] = (bx, by, bz)
                    low = py < base * height * 0.8
                    alive[j] = 0 if (o == 0 and stems == 1 and low) or o > 6 else 1
                    if last == i and side == 1:
                        lat[i] = j
                    else:
                        main[last] = j
                    last = j
    return pos[:n], dr[:n], parent[:n], main[:n], lat[:n], order[:n]


@dataclass
class Tree:
    """Axes as chains of nodes, and the sprays of twigs they carry."""

    form: Form
    node: np.ndarray  # (n, 4) x, y, z, radius
    tangent: np.ndarray  # (n, 3)
    first: np.ndarray  # segment i runs from node first[i] to node first[i] + 1
    order: np.ndarray  # of each segment: 0 trunk, 1 limb, ...
    spray: np.ndarray  # (m, 8) base x, y, z; direction x, y, z; length; template


def grow(form: Form, seed: int) -> Tree:
    f = form
    pos, dr, parent, main, lat, order = _grow(
        f.height, f.radius, f.base, np.array(f.profile, np.float64), f.years, f.lam, f.alpha, f.step, f.angle[0], f.angle[1], f.light,
        np.array(f.lift, np.float64), f.shed, f.stems, f.lean, f.wobble, f.ring, f.lobes, seed, 60000)
    n = len(pos)
    rng = np.random.default_rng(seed * 101 + 7)
    # The tree a species reaches: scale to the height asked for.
    pos = pos * (f.height / max(pos[:, 1].max(), 1e-3))
    wide = np.quantile(np.hypot(pos[:, 0], pos[:, 2]), 0.995)
    squash = np.clip(f.radius / wide, 0.7, 1.25)
    pos[:, 0] *= squash
    pos[:, 2] *= squash

    tip = main < 0
    # Weight of twigs beyond each node; radii follow the pipe model, tuned to the trunk the species carries.
    load = np.where(tip, 1.0, 0.0) + 0.12
    for i in range(n - 1, 0, -1):
        if parent[i] >= 0:
            load[parent[i]] += load[i]
    roots = np.flatnonzero(parent < 0)
    r_tip = 0.0052 if f.height > 8 else 0.0036
    total = load[roots].max()
    k = np.log(f.trunk / r_tip) / np.log(total / 1.12)
    rad = r_tip * (load / 1.12) ** k

    # Chains
    chains = []
    for s in range(n):
        p = parent[s]
        start = p < 0 or main[p] != s
        if not start:
            continue
        ids = [s]
        while main[ids[-1]] >= 0:
            ids.append(main[ids[-1]])
        P = pos[ids]
        R = rad[ids]
        if p >= 0:
            P = np.vstack([pos[p], P])
            R = np.concatenate([[min(R[0] * 1.12, rad[p])], R])
        o = order[s]
        if len(P) < 2:
            continue
        P, R = _smooth(P, R)
        keep = _simplify(P, R, tol=0.0016 * f.height * (0.45 if o < 2 else 1.0))
        P, R = P[keep], R[keep]
        if p < 0:
            P, R = _collar(P, R, f)
        chains.append((o, P, R, ids))
    nodes, tang, first, orders = [], [], [], []
    count = 0
    for o, P, R, ids in chains:
        T = np.gradient(P, axis=0)
        T /= np.linalg.norm(T, axis=1, keepdims=True) + 1e-9
        nodes.append(np.column_stack([P, R]))
        tang.append(T)
        first.extend(range(count, count + len(P) - 1))
        orders.extend([o] * (len(P) - 1))
        count += len(P)
    node = np.vstack(nodes)

    # Sprays: one on every tip, more along thin wood.
    base, dirs, ln = [], [], []
    thin = (rad < 0.02 * max(1, f.height / 18)) & (order > 0)
    for i in range(n):
        if tip[i]:
            base.append(pos[i] - dr[i] * f.size * 0.25)
            dirs.append(dr[i])
            ln.append(f.size * rng.uniform(0.8, 1.2))
        elif thin[i] and rng.random() < f.fill:
            ax = _any_side(dr[i], rng, np.radians(rng.uniform(35, 65)))
            base.append(pos[i])
            dirs.append(ax)
            ln.append(f.size * rng.uniform(0.6, 1.0))
    base, dirs, ln = np.array(base), np.array(dirs), np.array(ln)
    if len(base) > f.tips:
        pick = rng.permutation(len(base))[: f.tips]
        ln = ln * min(1.35, (len(base) / f.tips) ** 0.35)
        base, dirs, ln = base[pick], dirs[pick], ln[pick]
    dirs[:, 1] += (f.lift[2] if f.droop == 0 else -f.droop)
    dirs /= np.linalg.norm(dirs, axis=1, keepdims=True)
    spray = np.column_stack([base, dirs, ln, rng.integers(0, 4, len(base))])
    return Tree(f, node, np.vstack(tang), np.array(first), np.array(orders), spray)


def _collar(P, R, f):
    """Trees thicken where they meet the ground; bald cypress spreads into a buttress."""
    reach, swell = (1.5, 1.25) if f.name == 'cypress' else (0.16 + 0.75 * f.trunk, 0.6)
    y = np.array([0.0, 0.3, 0.8, 1.6, 2.8]) * reach
    y = y[y < P[1, 1] * 0.98] if P[1, 1] < 2.8 * reach else y
    a, b = P[0], P[1]
    t = y / max(b[1] - a[1], 1e-3)
    t = t[t < 0.98]
    P = np.vstack([a + (b - a) * t[:, None], P[1:]])
    R = np.concatenate([R[0] + (R[1] - R[0]) * t, R[1:]])
    return P, R * (1 + swell * np.exp(-P[:, 1] / reach))


def _any_side(d, rng, ang):
    v = rng.normal(size=3)
    v -= d * (v @ d)
    v /= np.linalg.norm(v) + 1e-9
    return d * np.cos(ang) + v * np.sin(ang)


def _smooth(P, R):
    if len(P) > 3:
        Q = P.copy()
        Q[1:-1] = 0.25 * P[:-2] + 0.5 * P[1:-1] + 0.25 * P[2:]
        P = Q
    return P, np.maximum.accumulate(R[::-1])[::-1]


def _simplify(P, R, tol):
    """Drop nodes that a straight tapered piece between its neighbours can stand in for."""
    keep = [0]
    i = 0
    n = len(P)
    while i < n - 1:
        j = n - 1
        while j > i + 1:
            a, b = P[i], P[j]
            t = np.linspace(0, 1, j - i + 1)[1:-1]
            line = a + (b - a) * t[:, None]
            d = np.linalg.norm(P[i + 1 : j] - line, axis=1)
            rr = R[i] + (R[j] - R[i]) * t
            if d.max() < tol + 0.35 * R[i:j].min() and np.abs(rr - R[i + 1 : j]).max() < 0.18 * R[i] + 0.002:
                break
            j -= 1
        keep.append(j)
        i = j
    return np.array(keep)


# ---------------------------------------------------------------------------------------------------------------
# Twig sprays: unit length along +y, a slight fan in x, a little depth in z.


@dataclass
class Spray:
    twig: np.ndarray  # (n, 8) a xyz, ra, b xyz, rb
    leaf: np.ndarray  # (m, 9) centre xyz, long half axis xyz, short half axis xyz


def spray(kind: str, k: int) -> Spray:
    rng = np.random.default_rng(1000 + 37 * k + sum(map(ord, kind)))
    twig: list = []
    leaf: list = []

    def shoot(p, d, length, r, level, bend=0.10, parts=5):
        pts = [np.array(p, float)]
        d = np.array(d, float)
        for _ in range(parts):
            d = d + rng.normal(0, bend, 3) * (1, 0.5, 0.6)
            d /= np.linalg.norm(d)
            pts.append(pts[-1] + d * length / parts)
        for i in range(parts):
            twig.append([*pts[i], r * (1 - 0.62 * i / parts), *pts[i + 1], r * (1 - 0.62 * (i + 1) / parts)])
        return np.array(pts)

    def at(pts, t):
        f = t * (len(pts) - 1)
        i = min(int(f), len(pts) - 2)
        d = pts[i + 1] - pts[i]
        return pts[i] + d * (f - i), d / np.linalg.norm(d)

    def side(d, ang, s, tilt):
        c, sn = np.cos(ang), np.sin(ang)
        v = np.array([d[0] * c + s * d[1] * sn, d[1] * c - s * d[0] * sn, d[2] + tilt])
        return v / np.linalg.norm(v)

    def put(p, d, ln, wd, roll):
        d = d / np.linalg.norm(d)
        w = np.cross(d, [np.sin(roll), 0.25, np.cos(roll)])
        w /= np.linalg.norm(w) + 1e-9
        leaf.append([*(p + d * ln * 0.55), *(d * ln * 0.5), *(w * wd * 0.5)])

    if kind in ('oak', 'fine', 'broad'):
        n1 = {'oak': 9, 'fine': 11, 'broad': 7}[kind]
        ang = {'oak': 44, 'fine': 38, 'broad': 48}[kind]
        ll, lw, per = {'oak': (0.125, 0.042, 14), 'fine': (0.092, 0.052, 15), 'broad': (0.17, 0.145, 6.5)}[kind]
        main = shoot((0, 0, 0), (rng.normal(0, 0.05), 1, 0), 0.96, 0.0052, 0, 0.09)
        shoots = [main]
        s = 1 if rng.random() < 0.5 else -1
        for i in range(n1):
            t = 0.08 + 0.84 * (i + rng.uniform(0, 0.8)) / n1
            p, d = at(main, t)
            ln = (0.5 - 0.3 * t) * rng.uniform(0.65, 1.15)
            q = shoot(p, side(d, np.radians(ang + rng.normal(0, 8)), s, rng.normal(0, 0.28)), ln, 0.0036, 1, 0.12, 4)
            shoots.append(q)
            s = -s
            u = s
            for _ in range(3 if kind != 'broad' else 2):
                p2, d2 = at(q, rng.uniform(0.2, 0.92))
                shoots.append(shoot(p2, side(d2, np.radians(ang + rng.normal(0, 10)), u, rng.normal(0, 0.3)), ln * rng.uniform(0.28, 0.5), 0.0026, 2, 0.12, 2))
                u = -u
        for q in shoots:
            ln = np.linalg.norm(np.diff(q, axis=0), axis=1).sum()
            for j in range(max(2, int(ln * per * 2.4))):
                p, d = at(q, rng.uniform(0.05, 1) ** 0.8)
                a = side(d, np.radians(rng.uniform(25, 75)), 1 if j % 2 else -1, rng.normal(0, 0.45))
                a = a + (0, -0.18, 0)
                g = rng.uniform(0.75, 1.2)
                put(p, a, ll * g, lw * g, rng.uniform(-0.9, 0.9))
    elif kind == 'cypress':
        main = shoot((0, 0, 0), (0, 1, 0), 0.95, 0.0042, 0, 0.06)
        s = 1
        for i in range(17):
            p, d = at(main, 0.05 + 0.93 * i / 17)
            ln = rng.uniform(0.2, 0.34) * (1.1 - 0.5 * i / 17)
            q = shoot(p, side(d, np.radians(56 + rng.normal(0, 8)), s, rng.normal(0, 0.2)), ln, 0.0024, 1, 0.1, 3)
            s = -s
            for j in range(7):
                p2, d2 = at(q, (j + 0.7) / 7.5)
                put(p2, side(d2, np.radians(50), 1 if j % 2 else -1, rng.normal(0, 0.2)), 0.1, 0.022, rng.uniform(-0.6, 0.6))
    elif kind == 'pine':
        # Needles in bundles along the last two years' shoots: loose brushes, not balls.
        main = shoot((0, 0, 0), (0, 1, 0), 0.8, 0.010, 0, 0.1)
        ends = [main]
        s = 1
        for i in range(7):
            p, d = at(main, 0.16 + 0.11 * i)
            ends.append(shoot(p, side(d, np.radians(rng.uniform(38, 62)), s, rng.normal(0, 0.5)), rng.uniform(0.26, 0.48), 0.006, 1, 0.1, 3))
            s = -s
        for q in ends:
            for j in range(52):
                p, d = at(q, 1 - 0.7 * rng.random() ** 1.3)
                put(p, _any_side(d, rng, np.radians(rng.uniform(16, 74))), 0.19 * rng.uniform(0.7, 1.2), 0.0072, rng.uniform(-3, 3))
    elif kind == 'magnolia':
        main = shoot((0, 0, 0), (0, 1, 0), 0.7, 0.012, 0, 0.08)
        ends = [(main[-1], main[-1] - main[-2])]
        s = 1
        for i in range(9):
            p, d = at(main, 0.05 + 0.1 * i)
            q = shoot(p, side(d, np.radians(rng.uniform(44, 66)), s, rng.normal(0, 0.5)), rng.uniform(0.2, 0.46), 0.007, 1, 0.08, 3)
            ends.append((q[-1], q[-1] - q[-2]))
            s = -s
        for p, d in ends:
            d = d / np.linalg.norm(d)
            for j in range(9):
                a = _any_side(d, rng, np.radians(rng.uniform(25, 95)))
                g = rng.uniform(0.7, 1.1)
                put(p - d * rng.uniform(0, 0.1), a, 0.215 * g, 0.092 * g, rng.uniform(-1.2, 1.2))
    elif kind == 'cedar':
        main = shoot((0, 0, 0), (0, 1, 0), 0.9, 0.008, 0, 0.07)
        s = 1
        for i in range(14):
            p, d = at(main, 0.05 + 0.92 * i / 14)
            q = shoot(p, side(d, np.radians(42), s, rng.normal(0, 0.35)), rng.uniform(0.24, 0.42) * (1.1 - 0.5 * i / 14), 0.004, 1, 0.1, 3)
            s = -s
            for j in range(9):
                p2, d2 = at(q, (j + 0.6) / 9.5)
                put(p2, side(d2, np.radians(34), 1 if j % 2 else -1, rng.normal(0, 0.3)), 0.12, 0.05, rng.uniform(-0.8, 0.8))
    else:
        raise ValueError(kind)
    return Spray(np.array(twig), np.array(leaf))


SPRAYS = ('oak', 'fine', 'broad', 'cypress', 'pine', 'magnolia', 'cedar')
TEMPLATES = 4


# ---------------------------------------------------------------------------------------------------------------
# Drawing with exact coverage: twigs far thinner than a pixel leave exactly the shade they should.


@njit(cache=True)
def draw_segments(T, W, seg, tone, res):
    """Darken the transmittance T by tapered lines (x0, y0, r0, x1, y1, r1, normal x, normal y) in pixels.
    W gathers what is needed for tone and normals, weighted by what each line adds."""
    h, w = T.shape
    for i in range(len(seg)):
        x0, y0, r0, x1, y1, r1 = seg[i, 0], seg[i, 1], seg[i, 2], seg[i, 3], seg[i, 4], seg[i, 5]
        dx, dy = x1 - x0, y1 - y0
        ln = (dx * dx + dy * dy) ** 0.5
        rm = max(r0, r1) + 1.0
        ax, bx = int(max(0, min(x0, x1) - rm)), int(min(w - 1, max(x0, x1) + rm + 1))
        ay, by = int(max(0, min(y0, y1) - rm)), int(min(h - 1, max(y0, y1) + rm + 1))
        if ln < 1e-6:
            continue
        ux, uy = dx / ln, dy / ln
        for y in range(ay, by + 1):
            for x in range(ax, bx + 1):
                px, py = x + 0.5 - x0, y + 0.5 - y0
                s = px * ux + py * uy
                cap = 0.3 * rm if rm > 2.5 and ln > 2.2 * rm else 0.0
                if s < -0.5 - cap or s > ln + 0.5 + cap:
                    continue
                t = min(max(s / ln, 0.0), 1.0)
                r = r0 + (r1 - r0) * t
                d = px * uy - py * ux
                c = min(d + 0.5, r) - max(d - 0.5, -r)
                if c <= 0:
                    continue
                if c > 1:
                    c = 1.0
                e = min(s + 0.5, ln + cap) - max(s - 0.5, -cap)
                c *= min(max(e, 0.0), 1.0)
                add = T[y, x] * c
                T[y, x] -= add
                k = 0.0 if r < 0.35 else max(-1.0, min(1.0, d / r))
                W[y, x, 0] += add * tone[i]
                W[y, x, 1] += add * (k * uy)
                W[y, x, 2] += add * (-k * ux)


def turn(az, el):
    """Rows: right, up, towards the viewer. A viewer at azimuth az (radians) and elevation el."""
    ca, sa, ce, se = np.cos(az), np.sin(az), np.cos(el), np.sin(el)
    to = np.array([sa * ce, se, ca * ce])
    right = np.array([ca, 0, -sa])
    up = np.cross(to, right)
    return np.stack([right, up, to])


def spray_frames(sp: np.ndarray, seed=1):
    """A full set of axes for each spray: along, across, out."""
    rng = np.random.default_rng(seed)
    d = sp[:, 3:6]
    v = rng.normal(size=d.shape)
    v[:, 1] *= 0.35
    v -= d * (v * d).sum(1, keepdims=True)
    v /= np.linalg.norm(v, axis=1, keepdims=True)
    return d, v, np.cross(v, d)


def twig_gauge(f: Form) -> float:
    """Small trees carry finer twigs than the templates, which are drawn for a big oak."""
    return min(1.0, 0.35 + 0.65 * f.size / 0.95)


def all_twigs(tree: Tree):
    """Every twig of the tree as (ax ay az ra bx by bz rb)."""
    out = []
    d, a, o = spray_frames(tree.spray)
    for k in range(TEMPLATES):
        t = spray(tree.form.spray, k).twig
        m = tree.spray[:, 7] == k
        if not m.any():
            continue
        p, s = tree.spray[m, 0:3], tree.spray[m, 6]
        for j0 in (0, 4):
            q = t[None, :, j0 : j0 + 3] * s[:, None, None]
            w = p[:, None] + q[..., 0:1] * a[m][:, None] + q[..., 1:2] * d[m][:, None] + q[..., 2:3] * o[m][:, None]
            out.append((k, j0, np.concatenate([w, np.broadcast_to(t[None, :, j0 + 3 : j0 + 4], w.shape[:2] + (1,)) * twig_gauge(tree.form)], -1).reshape(-1, 4)))
    A = np.vstack([x for _, j, x in out if j == 0])
    B = np.vstack([x for _, j, x in out if j == 4])
    return np.hstack([A, B])


def all_leaves(tree: Tree):
    out = []
    d, a, o = spray_frames(tree.spray)
    for k in range(TEMPLATES):
        t = spray(tree.form.spray, k).leaf
        m = tree.spray[:, 7] == k
        if not m.any():
            continue
        p, s = tree.spray[m, 0:3], tree.spray[m, 6]
        cols = []
        for c in range(3):
            q = t[None, :, 3 * c : 3 * c + 3] * s[:, None, None]
            w = q[..., 0:1] * a[m][:, None] + q[..., 1:2] * d[m][:, None] + q[..., 2:3] * o[m][:, None]
            cols.append((p[:, None] + w) if c == 0 else w)
        out.append(np.concatenate(cols, -1).reshape(-1, 9))
    return np.vstack(out)


def branches(tree: Tree):
    a = tree.node[tree.first]
    b = tree.node[tree.first + 1]
    return np.hstack([a, b])


def project(seg, M, centre, scale, size):
    a = (seg[:, 0:3] - centre) @ M.T
    b = (seg[:, 4:7] - centre) @ M.T
    k = 1 / scale
    return np.column_stack([a[:, 0] * k + size / 2, size / 2 - a[:, 1] * k, seg[:, 3] * k, b[:, 0] * k + size / 2, size / 2 - b[:, 1] * k, seg[:, 7] * k]), a[:, 2]


def bare_picture(tree: Tree, az, el, size, extent, centre, over=2):
    """Coverage, twig share and normals of the leafless tree, by box filter from `over` times the resolution."""
    s = size * over
    M = turn(az, el)
    T = np.ones((s, s), np.float32)
    W = np.zeros((s, s, 3), np.float32)
    wood, tw = branches(tree), all_twigs(tree)
    for seg, tone in ((wood, 0.0), (tw, 1.0)):
        p, z = project(seg, M, centre, extent / s, s)
        o = np.argsort(-z, kind='stable')
        w = np.clip(1 - (seg[:, 3] - 0.006) / 0.05, 0, 0.8) if tone == 0 else np.ones(len(seg))
        draw_segments(T, W, p[o].astype(np.float64), w[o].astype(np.float64), extent / s)
    box = lambda a: a.reshape(size, over, size, over, *a.shape[2:]).mean((1, 3))
    return 1 - box(T), box(W)


def sheet(path, names=None, size=640):
    from PIL import Image

    rows = []
    for f in FORMS:
        if names and f.name not in names:
            continue
        for seed in f.seeds:
            tree = grow(f, seed)
            ext = max(f.height * 1.06, 2.3 * f.radius)
            c = np.array([0, f.height * 0.5, 0])
            cells = []
            for az, el in ((0.3, 0.0), (1.9, 0.0), (0.3, 0.7)):
                cov, W = bare_picture(tree, az, el, size, ext, c)
                sky = np.array([0.62, 0.70, 0.80])
                col = np.array([0.16, 0.135, 0.12])
                im = sky * (1 - cov[..., None]) + col * cov[..., None]
                cells.append(im)
            rows.append(np.hstack(cells))
            t = tree
            print(f'{f.name:9s} seed {seed}: nodes {len(t.node)}, segments {len(t.first)}, sprays {len(t.spray)}, crown radius {np.quantile(np.hypot(t.spray[:,0], t.spray[:,2]), .98):.1f}, coverage {cov[size//4:size//2, size//3:2*size//3].mean():.2f}')
    im = np.vstack(rows)
    Image.fromarray((np.clip(im, 0, 1) ** (1 / 2.2) * 255).astype(np.uint8)).save(path)


if __name__ == '__main__':
    sheet(sys.argv[1], sys.argv[2:])
