"""Curved skins: a grid of points with a flat chart, so that colours, doors and letters can be laid on it exactly."""
import mapbox_earcut as earcut
import numpy as np
import shapely
from scipy.interpolate import PchipInterpolator


class Sheet:
    """Points P[i, j] with normals N and flat chart coordinates C (metres). Rows run aft, columns run around.

    The outside is where rows x columns points: set `flip` where the grid is wound the other way.
    """

    def __init__(self, P, N, C, flip=False):
        self.P, self.N, self.C, self.flip = np.asarray(P, float), np.asarray(N, float), np.asarray(C, float), flip

    def mirrored(self):
        """The same skin on the other side of the aircraft, with a chart that reads from left to right there."""
        m = np.array([-1.0, 1, 1])
        return Sheet(self.P * m, self.N * m, self.C * np.array([-1.0, 1]), not self.flip)

    def emit(self, b, rows=None, skip=None, uv=None, **kw):
        """Adds the rows (first, last) of the grid. `skip(i, j)` leaves cells open. kw as in MeshBuilder.add."""
        i0, i1 = rows or (0, self.P.shape[0] - 1)
        P, N = self.P[i0: i1 + 1], self.N[i0: i1 + 1]
        ni, nj = P.shape[:2]
        a = (np.arange(ni - 1)[:, None] * nj + np.arange(nj - 1)).ravel()
        quad = np.stack([a, a + nj, a + nj + 1, a + 1], 1)
        if skip is not None:
            keep = np.array([not skip(i0 + k // nj, k % nj) for k in a])
            quad = quad[keep]
        if self.flip:
            quad = quad[:, ::-1]
        # Split every cell along its shorter diagonal, which follows a curved skin better.
        q = P.reshape(-1, 3)
        d0 = np.linalg.norm(q[quad[:, 0]] - q[quad[:, 2]], axis=1)
        d1 = np.linalg.norm(q[quad[:, 1]] - q[quad[:, 3]], axis=1)
        first = np.where((d0 <= d1)[:, None], quad[:, [0, 1, 2]], quad[:, [0, 1, 3]])
        second = np.where((d0 <= d1)[:, None], quad[:, [0, 2, 3]], quad[:, [1, 2, 3]])
        c = self.C[i0: i1 + 1] if uv is None else np.asarray(uv)[i0: i1 + 1]
        b.add(q, N.reshape(-1, 3), np.concatenate([first, second]), uv=c.reshape(-1, 2) - c.reshape(-1, 2).min(0) * (c.min() < 0), **kw)

    def lay(self, b, shape, lift=0.012, chart=None, **kw):
        """Lays a flat shape, given in chart coordinates, on the skin: cut along the grid so that it never sinks in.

        chart: function from chart coordinates to the uv the renderer gets.
        """
        if shape.is_empty:
            return
        shape = shapely.make_valid(shape)
        x0, y0, x1, y1 = shape.bounds
        C = self.C
        quads = np.stack([C[:-1, :-1], C[1:, :-1], C[1:, 1:], C[:-1, 1:]], 2)
        lo, hi = quads.min(2), quads.max(2)
        hit = np.argwhere((hi[..., 0] > x0) & (lo[..., 0] < x1) & (hi[..., 1] > y0) & (lo[..., 1] < y1))
        for i, j in hit:
            q, P = quads[i, j], np.stack([self.P[i, j], self.P[i + 1, j], self.P[i + 1, j + 1], self.P[i, j + 1]])
            # A twisted cell is two triangles in the mesh below: follow them, or the shape would sink in.
            if np.linalg.norm(P[0] + P[2] - P[1] - P[3]) / 4 > lift * 0.3:
                first = np.linalg.norm(P[0] - P[2]) <= np.linalg.norm(P[1] - P[3])
                cells = [(0, 1, 2), (0, 2, 3)] if first else [(0, 1, 3), (1, 2, 3)]
            else:
                cells = [(0, 1, 2, 3)]
            for corners in cells:
                k = list(corners)
                cell = shapely.Polygon(q[k])
                if cell.area < 1e-9 or not cell.is_valid:
                    continue
                piece = shapely.intersection(shape, cell)
                for g in getattr(piece, "geoms", [piece]):
                    if g.geom_type == "Polygon" and g.area > 1e-7:
                        self._piece(b, g, i, j, q, lift, chart, kw, k if len(k) == 3 else None)

    def _piece(self, b, g, i, j, quad, lift, chart, kw, corner=None):
        g = shapely.geometry.polygon.orient(g)
        rings = [np.asarray(r.coords)[:-1] for r in [g.exterior, *g.interiors]]
        flat = np.concatenate(rings)
        t = earcut.triangulate_float64(flat, np.cumsum([len(r) for r in rings]).astype(np.uint32)).reshape(-1, 3).astype(int)
        # Where in the cell: undo the bilinear map with a few Newton steps.
        A, B, D, E = quad[0], quad[1] - quad[0], quad[3] - quad[0], quad[0] - quad[1] + quad[2] - quad[3]
        u, v = np.full(len(flat), 0.5), np.full(len(flat), 0.5)
        for _ in range(6):
            r = A + B * u[:, None] + D * v[:, None] + E * (u * v)[:, None] - flat
            ju, jv = B + E * v[:, None], D + E * u[:, None]
            det = ju[:, 0] * jv[:, 1] - ju[:, 1] * jv[:, 0]
            det = np.where(np.abs(det) < 1e-12, 1e-12, det)
            u -= (r[:, 0] * jv[:, 1] - r[:, 1] * jv[:, 0]) / det
            v -= (ju[:, 0] * r[:, 1] - ju[:, 1] * r[:, 0]) / det
        w = np.stack([(1 - u) * (1 - v), u * (1 - v), u * v, (1 - u) * v], 1)
        if corner:
            q = quad[corner]
            w = np.zeros((len(flat), 4))
            w[:, corner[1:]] = np.linalg.solve(np.stack([q[1] - q[0], q[2] - q[0]], 1), (flat - q[0]).T).T
            w[:, corner[0]] = 1 - w.sum(1)
        P = np.stack([self.P[i, j], self.P[i + 1, j], self.P[i + 1, j + 1], self.P[i, j + 1]])
        N = np.stack([self.N[i, j], self.N[i + 1, j], self.N[i + 1, j + 1], self.N[i, j + 1]])
        p, n = w @ P, w @ N
        n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
        p = p + n * lift
        a, c = p[t[:, 1]] - p[t[:, 0]], p[t[:, 2]] - p[t[:, 0]]
        wrong = np.einsum("ij,ij->i", np.cross(a, c), n[t[:, 0]]) < 0
        t = np.where(wrong[:, None], t[:, ::-1], t)
        b.add(p, n, t, uv=chart(flat) if chart else flat - flat.min(0), **kw)


def normals(f, u, v, eu=1e-3, ev=1e-3):
    """Unit normals (d/du x d/dv) of a surface given as a function of two arrays."""
    du = f(u + eu, v) - f(u - eu, v)
    dv = f(u, v + ev) - f(u, v - ev)
    n = np.cross(du, dv)
    return n / np.maximum(np.linalg.norm(n, axis=-1, keepdims=True), 1e-12)


class Tube:
    """A fuselage: half width, top and bottom as smooth functions of the distance from the nose.

    rows: (distance, half width, top, bottom[, squareness]); squareness 2 is an ellipse, 4 almost a box.
    """

    def __init__(self, rows, gear):
        r = np.array([(*q, 2.0) if len(q) == 4 else q for q in rows], float)
        # The nose is round: smooth in the square root of the distance.
        self.warp = lambda s: np.sqrt(np.maximum(s, 0) + 1e-9)
        self.back = lambda q: q * q
        x = self.warp(r[:, 0])
        self.f = [PchipInterpolator(x, r[:, k], extrapolate=True) for k in (1, 2, 3, 4)]
        self.first, self.last, self.gear = r[0, 0], r[-1, 0], gear

    def size(self, s):
        x = self.warp(np.clip(s, self.first, self.last))
        return [f(x) for f in self.f]

    def at(self, s, phi):
        """Point on the right side; phi runs from the crown (0) to the keel (pi)."""
        s, phi = np.broadcast_arrays(np.asarray(s, float), np.asarray(phi, float))
        a, top, low, e = self.size(s)
        c, k = (top + low) / 2, np.cos(phi)
        h = np.where(k >= 0, top - c, c - low)
        x = a * np.sign(np.sin(phi)) * np.abs(np.sin(phi)) ** (2 / e)
        y = c + h * np.sign(k) * np.abs(k) ** (2 / e)
        return np.stack([x, y, s - self.gear], -1)

    def sheet(self, S, phi):
        """The right half between two angles. S: distances (rows, columns), so that a row may follow a colour edge."""
        S = np.asarray(S, float)
        if S.ndim == 1:
            S = np.repeat(S[:, None], len(phi), 1)
        F = np.broadcast_to(np.asarray(phi, float), S.shape)
        P = self.at(S, F)
        N = normals(self.at, S, F, 2e-3, 2e-3)
        # Height along the skin, measured from half way up, at the widest section.
        big = self.at(np.full(181, self.wide), np.linspace(0, np.pi, 181))
        arc = np.r_[0, np.cumsum(np.linalg.norm(np.diff(big, axis=0), axis=1))]
        v = np.interp(np.pi / 2, np.linspace(0, np.pi, 181), arc) - np.interp(F, np.linspace(0, np.pi, 181), arc)
        return Sheet(P, N, np.stack([-S, v], -1))

    @property
    def wide(self):
        s = np.linspace(self.first, self.last, 200)
        return float(s[int(np.argmax(self.size(s)[0]))])

    def height_to_angle(self, y, s=None):
        """Angle where the skin at `s` (the widest place if not given) is `y` metres high."""
        phi = np.linspace(0, np.pi, 721)
        p = self.at(np.full(721, self.wide if s is None else s), phi)[:, 1]
        return float(np.interp(-y, -p, phi))


def naca(x, t):
    """Half thickness of a classic wing section with a sharp trailing edge, for x in 0..1."""
    return 5 * t * (0.2969 * np.sqrt(x) - 0.126 * x - 0.3516 * x**2 + 0.2843 * x**3 - 0.1036 * x**4)


class Wing:
    """A lifting surface of straight panels. stations: (sideways, leading edge, trailing edge, height, thickness, twist).

    Distances along the body count from the nose. An upright surface swaps sideways and height with `fin`.
    """

    def __init__(self, stations, gear, camber=0.012, fin=False):
        rows = np.array([(*r, 0.0) if len(r) == 5 else r for r in stations], float)
        self.st, self.gear, self.camber, self.fin = rows, gear, camber, fin

    def at(self, eta, xi, upper=True):
        """eta: station number with fractions; xi: share of the chord."""
        eta, xi = np.broadcast_arrays(np.asarray(eta, float), np.asarray(xi, float))
        k = np.clip(np.floor(eta).astype(int), 0, len(self.st) - 2)
        f = (eta - k)[..., None]
        s = self.st[k] * (1 - f) + self.st[k + 1] * f
        side, le, te, up, t, twist = (s[..., i] for i in range(6))
        c = te - le
        x = np.clip(xi, 0, 1)
        half = naca(x, t) * c
        bow = self.camber * 4 * x * (1 - x) * (0.6 + 0.8 * x) * c
        y = up + bow + (half if upper else -half) - np.tan(twist) * (x - 0.25) * c
        z = le + x * c - self.gear
        if self.fin:
            return np.stack([half if upper else -half, side, z], -1)
        return np.stack([side, y, z], -1)

    def sheet(self, e0, e1, x0, x1, upper=True, rows=2, cols=8, round_nose=True):
        """Skin between two stations and two shares of the chord. Rows run along the span, columns along the chord."""
        return self.strip(e0, e1, lambda c: (x0, x1), upper, rows, cols, round_nose)

    def strip(self, e0, e1, reach, upper=True, rows=2, cols=8, round_nose=True, knee=None):
        """The same with shares of the chord that follow its length: reach(chord) gives where the skin begins and ends.

        rows: how many, or the station numbers themselves. knee: where the neighbour ends, so that both have the same
        points up to there and no crack opens between them.
        """
        eta = np.linspace(e0 + 1e-6, e1 - 1e-6, rows) if np.ndim(rows) == 0 else np.clip(np.asarray(rows, float), e0 + 1e-6, e1 - 1e-6)
        chord = np.interp(eta, np.arange(len(self.st)), self.st[:, 2] - self.st[:, 1])
        ends = np.array([reach(c) for c in chord], float)
        x0, x1 = ends[:, :1], ends[:, 1:]
        front = float(x0.max()) <= 0
        if front and round_nose:
            share = (1 - np.cos(np.linspace(0, np.pi / 2, cols))) ** 1.25
        else:
            share = np.linspace(0, 1, cols)
        f = lambda e, x: self.at(e, x, upper)
        X = x0 + ((x1 if knee is None else knee) - x0) * share[None]
        X = X if knee is None else np.hstack([X, x1])
        E = np.repeat(eta[:, None], X.shape[1], 1)
        P = f(E, X)
        eps = 1e-4
        de = f(np.minimum(E + eps, e1 - 1e-7), X) - f(np.maximum(E - eps, e0 + 1e-7), X)
        Xn = np.maximum(X, 2e-4)
        dx = f(E, np.minimum(Xn + eps, 1)) - f(E, np.maximum(Xn - eps, 1e-6))
        n = np.cross(de, dx)
        n /= np.maximum(np.linalg.norm(n, axis=-1, keepdims=True), 1e-12)
        out = np.array([1.0, 0, 0]) if self.fin else np.array([0, 1.0, 0])
        want = out if upper else -out
        turned = np.sum(n[:, -1] * want) < 0
        n = -n if turned else n
        if front:
            # The very front looks forward.
            n[:, 0] = np.array([0, 0, -1.0])
        C = np.stack([P[..., 1] if self.fin else P[..., 0], P[..., 2]], -1)
        return Sheet(P, n, C, flip=bool(turned))
