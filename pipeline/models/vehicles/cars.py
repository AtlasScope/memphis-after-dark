"""Cars, vans and pickups of the 2010s and 2020s, of no maker in particular.

A body is one sheet wrapped around in plan (front, side, rear) between the sill and the shoulder line, a glasshouse on
top of it and flat caps for bonnet, roof and boot. Sizes are those of common American cars; shapes are our own.
Distances along the car (`D`) count from the front bumper.
"""
import numpy as np

from mesh_format import CARPAINT, GLASS, HEAD, LAMP, MATTE, METAL, PAINT, RUBBER, SIGN, TAIL, BRAKE, TURN_LEFT, TURN_RIGHT, WITH_LAMPS, MeshBuilder

from .skin import Skin, spline
from .wheels import well, wheel

BODY = dict(color=(255, 255, 255), mat=CARPAINT)
GLOSS = dict(color=(9, 9, 10), mat=PAINT)  # black trim
PLASTIC = dict(color=(34, 35, 36), mat=MATTE)
PANE = dict(color=(26, 29, 31), mat=GLASS)
SEAM = dict(color=(7, 7, 8), mat=MATTE)
CHROME = dict(color=(196, 198, 200), mat=METAL)

NEAR, MIDDLE, FAR = 0, 1, 2

# How finely the plan is sampled: share of the half width across front and rear
ACROSS = {NEAR: [0, 0.22, 0.42, 0.59, 0.73, 0.84, 0.915, 0.962, 0.988, 0.998, 1.0], MIDDLE: [0, 0.55, 0.86, 1.0], FAR: [0, 0.8, 1.0]}
ROWS = {NEAR: [0, 0.05, 0.22, 0.42, 0.56, 0.65, 0.76, 0.88, 0.95, 1.0], MIDDLE: [0, 0.45, 0.9, 1.0], FAR: [0, 0.75, 1.0]}


class Car:
    """One body. See SPECS for what the numbers mean."""

    def __init__(self, name, lod, **s):
        self.b, self.lod, self.s = MeshBuilder(name), lod, s
        self.L, self.W, self.H = s["L"], s["W"], s["H"]
        self.z0 = -self.L / 2
        self.r = s["r"]
        self.axles = [self.z0 + s["front"], self.z0 + s["front"] + s["wb"]]
        self.nose, self.tail = spline(s["nose"]), spline(s["tail"])  # height -> how far the sheet stands back from the ends
        self.top_ = spline(s["top"])  # D -> height of the shoulder line
        self.side_ = spline(s.get("side", [(0.15, 0.930), (0.24, 0.962), (0.36, 0.984), (0.52, 1.0), (0.68, 0.996), (0.80, 0.988), (0.95, 0.985)]))
        self.nf, self.nr = s.get("nf", 3.0), s.get("nr", 4.0)
        self.sill = s.get("sill", 0.185)
        self.R = s.get("arch", self.r + 0.055)
        # Both ends have turned the corner before the wheel arches begin
        self.cf = s.get("cf", s["front"] - self.R - 0.012)
        self.cr = s.get("cr", self.L - s["front"] - s["wb"] - self.R - 0.012)
        self.skin = Skin(middle=self.inside)

    def inside(self, m):
        z = np.clip(m[..., 2], self.z0 + 1.0, -self.z0 - 1.0)
        return np.stack([np.zeros_like(z), np.full_like(z, 0.62 * min(self.H, 1.6)), z], -1)

    # The sheet around the car -----------------------------------------------------------------------------------
    def top(self, z):
        return self.top_(np.asarray(z) - self.z0)

    def low(self, z):
        """Lower edge: sill, bumpers and wheel arches."""
        y = np.full(np.shape(z), self.sill, float)
        d = np.asarray(z) - self.z0
        y = np.maximum(y, np.interp(d, [0, 0.35, 0.8, self.L - 0.8, self.L - 0.2, self.L], self.s.get("under", [0.21, 0.19, self.sill, self.sill, 0.27, 0.29])))
        for a in self.axles:
            q = self.R**2 - (np.asarray(z) - a) ** 2
            y = np.where(q > 0, np.maximum(y, self.r + np.sqrt(np.maximum(q, 0))), y)
        return y

    def half(self, z, y):
        """Half width of the sheet at a place on the side."""
        yt = self.top(z)
        w = self.W / 2 * self.side_(y * 0.98 / self.s.get("belt", 0.98))
        # In plan the sides run together a little towards both ends
        d = np.asarray(z) - self.z0
        w = w * (1 - self.s.get("taper", (0.045, 0.035))[0] * np.clip(1 - d / 1.7, 0, 1) ** 2 - self.s.get("taper", (0.045, 0.035))[1] * np.clip(1 - (self.L - d) / 1.7, 0, 1) ** 2)
        w = w - self.s.get("roll", 0.055) * np.clip(1 - (yt - y) / 0.11, 0, 1) ** 2
        for a in self.axles:  # flared wings
            w = w + self.s.get("flare", 0.014) * np.exp(-(((np.asarray(z) - a) / 0.42) ** 2)) * np.exp(-(((y - self.r * 2.05) / 0.24) ** 2))
        # The pressed line that catches the light along the doors
        y0 = self.s.get("line", 0.70) + 0.035 * (np.asarray(z) - self.z0 - self.L / 2) / self.L
        return w - 0.011 * np.exp(-(((y - y0 + 0.055) / 0.05) ** 2))

    def plan(self, kind, v, y):
        """Point of the sheet. kind F or R: v is the share of the half width; S: v is z."""
        y = np.asarray(y, float)
        if kind == "S":
            return np.stack([self.half(v, y), y, np.full(y.shape, float(v))], -1)
        front = kind == "F"
        n, c = (self.nf, self.cf) if front else (self.nr, self.cr)
        zs = self.z0 + c if front else -self.z0 - c
        ze = self.z0 + self.nose(y) if front else -self.z0 - self.tail(y)
        z = zs + (ze - zs) * (1 - v**n) ** (1 / n)
        # Broad at the corner, and the sheet keeps the width it has there
        return np.stack([v * self.half(z, y), y, z], -1)

    def edge(self, kind, v):
        """Height of the shoulder where a line of the plan meets it."""
        y = np.array(float(self.top(self.z0 + 0.1 if kind == "F" else -self.z0 - 0.1 if kind == "R" else v)))
        for _ in range(6):
            y = np.asarray(self.top(self.plan(kind, v, y)[..., 2]), float)
        return float(y)

    def stations(self):
        """Lines of the plan from the middle of the front to the middle of the rear."""
        a = ACROSS[self.lod]
        out = [("F", v) for v in a[:-1]]
        z0, z1 = self.z0 + self.cf, -self.z0 - self.cr
        zs = {round(z0, 4), round(z1, 4)}
        turn = {NEAR: np.linspace(0, np.pi, 11), MIDDLE: np.linspace(0, np.pi, 5), FAR: []}[self.lod]
        for c in self.axles:
            if c + self.R > z1 + 0.05:
                continue
            for t in turn:
                zs.add(round(c - self.R * 0.9995 * np.cos(t), 4))
            if len(turn):
                zs |= {round(c - self.R * 1.004, 4), round(c + self.R * 1.004, 4)}
        lo, hi = self.axles[0] + self.R, min(self.axles[1] - self.R, z1)
        zs |= {round(v, 4) for v in np.linspace(lo, hi, {NEAR: 6, MIDDLE: 2, FAR: 2}[self.lod])[1:-1]}
        zs = sorted(z for z in zs if z0 - 1e-6 <= z <= z1 + 1e-6)
        keep = [zs[0]]
        for z in zs[1:]:
            if z - keep[-1] > 0.012 or abs(z - z1) < 1e-6:
                keep.append(z)
        self.sides = keep
        return out + [("S", z) for z in keep] + [("R", v) for v in a[::-1][1:]]

    def shell(self):
        st = self.stations()
        rows = np.array(ROWS[self.lod])
        cols = []
        for kind, v in st:
            yt = self.edge(kind, v)
            z = float(self.plan(kind, v, yt)[2])
            yb = float(self.low(z if kind == "S" else (self.z0 + 0.02 if kind == "F" else -self.z0 - 0.02))) if kind == "S" else float(np.interp(v, [0, 1], [self.s.get("under", [0.21, 0, 0, 0, 0, 0.29])[0 if kind == "F" else 5], float(self.low(self.z0 + self.cf if kind == "F" else -self.z0 - self.cr))]))
            cols.append(self.plan(kind, v, yb + (yt - yb) * rows))
        P = np.stack(cols, 1)  # rows, stations, 3
        clad = self.s.get("clad")

        def look(i, j):
            if clad and i < clad[0] and self.lod < FAR:
                return PLASTIC
            return BODY

        self.skin.grid(P, cells=look, mirror=True)
        self.rim_ = P[-1]
        self.st = st
        return self

    def cap(self, first, last, crown, lines=None):
        """Bonnet or boot lid between two lines of the plan, arched across."""
        q = self.rim_[first:last]
        n = {NEAR: 7, MIDDLE: 3, FAR: 2}[self.lod]
        P = self.arched(q, crown(q[:, 2]), n, self.W / 2)
        if self.lod == NEAR and lines:
            d = P[..., 2] - self.z0
            for x0, x1, dy in lines:  # a pair of raised folds that run back and apart
                at = x0 + (x1 - x0) * np.clip(d / 1.2, 0, 1)
                P[..., 1] += dy * np.exp(-(((np.abs(P[..., 0]) - at) / 0.10) ** 2)) * np.clip(d / 0.3, 0, 1)
        self.skin.grid(P, **BODY)

    @staticmethod
    def arched(edge, rise, n, X, p=2.3):
        """Sheet between an edge and its mirror image, higher in the middle by `rise` where it is as wide as X."""
        u = np.linspace(-1, 1, n)
        rise = np.broadcast_to(np.asarray(rise, float), len(edge))
        return np.stack([np.stack([e[0] * u, e[1] + h * ((e[0] / X) ** p - (e[0] * np.abs(u) / X) ** p), np.full(n, e[2])], 1) for e, h in zip(edge, rise)])

    def bed(self, d0, d1, depth=0.52, wall=0.09, look=None):
        """The open box of a pickup between two distances from the front, with the rails around it."""
        look = look or BODY
        m = [i for i, (k, v) in enumerate(self.st) if self.rim_[i][2] - self.z0 > d0 - 1e-6 and k != "F"]
        outer = self.rim_[m]
        z0 = self.z0 + d0
        first = outer[0].copy()
        first[2] = z0
        outer = np.vstack([[first], outer])
        x = np.maximum(self.W / 2 - wall - 0.07, 0.1)
        z1 = self.z0 + d1
        inner = np.stack([np.minimum(outer[:, 0], x), outer[:, 1] + 0.004, np.minimum(outer[:, 2], z1)], 1)
        rail = PLASTIC if self.lod == NEAR else look
        self.skin.grid(np.stack([outer, inner]), mirror=True, **rail)
        y = float(self.top(z0)) - depth
        t = float(self.top(z0))
        liner = dict(color=(38, 39, 40), mat=MATTE, ao=0.6)
        self.b.flat([(-x, y, z0), (x, y, z0), (x, y, z1), (-x, y, z1)], [(3, 2, 1, 0)], **liner)
        self.b.flat([(x, y, z0), (x, y, z1), (x, t, z1), (x, t, z0)], [(3, 2, 1, 0)], **liner)
        self.b.flat([(-x, y, z0), (-x, y, z1), (-x, t, z1), (-x, t, z0)], [(0, 1, 2, 3)], **liner)
        self.b.flat([(-x, y, z0), (x, y, z0), (x, t, z0), (-x, t, z0)], [(0, 1, 2, 3)], **liner)
        self.b.flat([(-x, y, z1), (x, y, z1), (x, t, z1), (-x, t, z1)], [(3, 2, 1, 0)], **liner)
        if self.lod == NEAR:  # wheel boxes
            for m in (1, -1):
                self.b.box((m * (x - 0.10), y + 0.12, self.axles[1]), (0.20, 0.24, 0.9), color=(36, 37, 38), mat=MATTE, ao=0.6)
        return self

    # Glasshouse --------------------------------------------------------------------------------------------------
    def glasshouse(self):
        """Four walls of glass and pillars and the roof."""
        c = self.s["cabin"]
        lod = self.lod
        zb, zt = [self.z0 + v for v in c["base"]], [self.z0 + v for v in c["roof"]]  # middle front, side front, side rear, middle rear
        wb0, wb1 = c["wbase"]
        wt0, wt1 = c["wroof"]
        yr = self.H - c.get("lid", 0.075)
        bow = c.get("bow", 0.03)
        nw, nb = c.get("nf", 2.5), c.get("nr", 3.2)
        rake = spline(c.get("arc", [(0, -0.055), (0.35, 0.0), (0.7, -0.004), (1, -0.05)]))

        def base(kind, v):
            if kind == "S":
                z = zb[1] + (zb[2] - zb[1]) * v
                x = wb0 + (wb1 - wb0) * v
                return np.array([x, float(self.top(z)) - 0.004, z])
            if kind == "F":
                z = zb[1] - (zb[1] - zb[0]) * (1 - v**nw) ** (1 / nw)
                y = float(self.top(z)) + c.get("cowl", 0.02) * (1 - v**2) - 0.004
                return np.array([v * wb0, y, z])
            z = zb[2] + (zb[3] - zb[2]) * (1 - v**nb) ** (1 / nb)
            y = float(self.top(z)) + c.get("shelf", 0.02) * (1 - v**2) - 0.004
            return np.array([v * wb1, y, z])

        def crown(kind, v):
            f = v if kind == "S" else 0.0 if kind == "F" else 1.0
            if kind == "S":
                z, x = zt[1] + (zt[2] - zt[1]) * v, wt0 + (wt1 - wt0) * v
            elif kind == "F":
                z, x = zt[1] - (zt[1] - zt[0]) * (1 - v**nw) ** (1 / nw), v * wt0
            else:
                z, x = zt[2] + (zt[3] - zt[2]) * (1 - v**nb) ** (1 / nb), v * wt1
            g = np.clip((z - zt[0]) / (zt[3] - zt[0]), 0, 1)
            return np.array([x, yr + float(rake(g)), z])

        def wall(kind, v, u):
            p, q = base(kind, v), crown(kind, v)
            m = p + (q - p) * u
            out = {"S": np.array([1.0, 0, 0]), "F": np.array([0.55 * v, 0.35, -0.75]), "R": np.array([0.5 * v, 0.35, 0.75])}[kind]
            return m + out * bow * 4 * u * (1 - u) * (1 if kind == "S" else 0.9 * (1 - v**4) + 0.1)

        self.wall = wall
        e = 0.022  # black edge around every pane
        glass_top = c.get("glasstop", 0.93)
        u_near = [0, 0.03, 0.055, glass_top * 0.38, glass_top * 0.70, glass_top - 0.03, glass_top] + ([1.0] if glass_top > 0.8 else [(glass_top + 1) / 2, 1.0])
        us = {NEAR: u_near, MIDDLE: [0, 0.05, glass_top, 1.0], FAR: [0, 1.0] if glass_top > 0.8 else [0, glass_top, 1.0]}[lod]
        # Lines along the plan, with the pillars where the panes end
        wind = c.get("wind", 0.93)  # share of the half width where the windscreen ends
        back = c.get("back", 0.90)
        side = c["panes"]  # (from, to) along the side, 0 to 1
        length = zb[2] - zb[1]
        ef = e / max(length, 0.5)
        if lod == NEAR:
            F = [0, 0.3, 0.55, 0.76, wind - e, wind, 1.0]
            Rr = [1.0, back, back - e, 0.70, 0.4, 0]
        elif lod == MIDDLE:
            F, Rr = [0, 0.55, wind, 1.0], [1.0, back, 0.5, 0]
        else:
            F, Rr = [0, 1.0], [1.0, 0]
        S = {0.0, 1.0}
        for a, z in side:
            S |= {a, z}
            if lod == NEAR:
                S |= {a + ef, z - ef, (a + z) / 2}
        S = sorted(S)
        lines = [("F", v) for v in F] + [("S", v) for v in S] + [("R", v) for v in Rr]
        lines = [l for i, l in enumerate(lines) if i == 0 or not (l[0] == "S" and l[1] == 0.0) and not (l[0] == "R" and l[1] == 1.0)]
        # The corner lines F 1.0 and S 0.0 are the same place, and so are S 1.0 and R 1.0
        P = np.array([[wall(k, v, u) for k, v in lines] for u in us])
        backlight = c.get("backlight", True)
        blind = c.get("blind", ())  # panes along the side made of sheet metal

        def look(i, j):
            (k0, v0), (k1, v1) = lines[j], lines[j + 1]
            u0, u1 = us[i], us[i + 1]
            inside = u0 >= 0.029 and u1 <= glass_top + 1e-6 if lod < FAR else u0 < glass_top - 1e-6
            if lod == FAR and not inside:
                return BODY
            if lod == FAR and (k0 == "F" and k1 == "F" or k0 == "R" and k1 == "R" and backlight):
                return PANE
            if k0 == "F" and v1 <= wind + 1e-6 and (k1 == "F"):
                if not inside:
                    return GLOSS if u0 < 0.029 else BODY
                rim = lod == NEAR and (v1 > wind - 1e-6 or u0 < 0.05 or u1 > glass_top - 1e-6)
                return GLOSS if rim else PANE
            if k0 == "S" and k1 == "S":
                m = (v0 + v1) / 2
                for n, (a, z) in enumerate(side):
                    if a - 1e-6 < m < z + 1e-6:
                        if n in blind:
                            return BODY
                        if lod == FAR:
                            return PANE
                        if not inside:
                            return GLOSS if u0 < 0.029 else BODY
                        rim = lod == NEAR and (v0 < a + ef - 1e-6 or v1 > z - ef + 1e-6 or u0 < 0.05 or u1 > glass_top - 1e-6)
                        return GLOSS if rim else PANE
                for a, z in c.get("black", ()):  # pillars hidden behind black film
                    if a - 1e-6 < m < z + 1e-6 and (lod == FAR or inside):
                        return GLOSS
                return BODY
            if k0 == "R" and k1 == "R" and backlight and v0 <= back + 1e-6:
                if not inside:
                    return GLOSS if u0 < 0.029 else BODY
                rim = lod == NEAR and (v0 > back - 1e-6 or u0 < 0.05 or u1 > glass_top - 1e-6)
                return GLOSS if rim else PANE
            return BODY

        self.skin.grid(P, cells=look, mirror=True)
        # Edge of the roof, rolled inwards, and its sheet
        edge = P[-1]
        rings = [edge]
        mid = np.array([0, 0, (zt[0] + zt[3]) / 2])
        rolls = {NEAR: [(0.018, 0.022), (0.055, 0.040), (0.12, 0.052)], MIDDLE: [(0.06, 0.04)], FAR: []}[lod]
        for inward, up in rolls:
            q = edge.copy()
            q[:, 0] = np.maximum(q[:, 0] - inward * np.clip(q[:, 0] / 0.3, 0, 1), 0)
            q[:, 2] += np.sign(mid[2] - q[:, 2]) * np.minimum(inward * 1.5, np.abs(mid[2] - q[:, 2])) * np.clip(1.25 - q[:, 0] / max(edge[:, 0].max(), 0.1), 0, 1) ** 0.5
            q[:, 1] += up
            rings.append(q)
        if len(rings) > 1:
            self.skin.grid(np.stack(rings), mirror=True, **BODY)
        lid = c.get("lid", 0.075) - (rolls[-1][1] if rolls else 0)
        n = {NEAR: 7, MIDDLE: 3, FAR: 2}[lod]
        q = rings[-1]
        rise = lid * np.clip(4 * (q[:, 2] - zt[0]) * (zt[3] - q[:, 2]) / (zt[3] - zt[0]) ** 2, 0, 1) ** 0.5
        self.skin.grid(self.arched(q, rise, n, max(q[:, 0].max(), 0.1)), **(c.get("sheet") or BODY))
        # Ledge between the shoulder of the body and the foot of the glass, with its black seal
        m = [i for i, (k, v) in enumerate(self.st) if k == "S" and zb[1] - 0.25 < v < zb[2] + 0.25]
        if m:
            outer = self.rim_[m]
            z = np.clip((outer[:, 2] - zb[1]) / (zb[2] - zb[1]), 0, 1)
            inner = np.stack([wb0 + (wb1 - wb0) * z - 0.03, outer[:, 1] + 0.001, outer[:, 2]], 1)
            self.skin.grid(np.stack([outer, inner]), mirror=True, flip=None if lod < FAR else None, **(GLOSS if lod < FAR else BODY))
        self.cabin = dict(zb=zb, zt=zt, w=(wb0 + wt0) / 2, belt=float(self.top((zb[1] + zb[2]) / 2)), roof=self.H)
        return self

    # Things on the sheet -----------------------------------------------------------------------------------------
    def band(self, lines, lo, hi, rows=4, off=0.004, mirror=True, look=None, cells=None, looks=None):
        """A patch that follows the sheet. lines: (kind, value); lo, hi: heights along it."""
        n = len(lines)
        lo, hi = np.broadcast_to(np.asarray(lo, float), n), np.broadcast_to(np.asarray(hi, float), n)
        v = np.linspace(0, 1, rows)
        P = np.stack([self.plan(k, x, lo[i] + (hi[i] - lo[i]) * v) for i, (k, x) in enumerate(lines)], 1)
        du = np.gradient(P, axis=1)
        dv = np.gradient(P, axis=0)
        nn = np.cross(du, dv)
        nn /= np.maximum(np.linalg.norm(nn, axis=2, keepdims=True), 1e-9)
        out = P - self.inside(P)
        nn *= np.sign((nn * out).sum(2, keepdims=True))
        P = P + nn * off
        # Left and right lamps blink on their own
        if looks:
            self.skin.grid(P, **looks[0])
            self.skin.grid(P * np.array([-1, 1, 1]), **looks[1])
        else:
            self.skin.grid(P, cells=cells, mirror=mirror, **(look or {}))
        return P

    def across(self, a, b, n, kind="F"):
        return [(kind, v) for v in np.linspace(a, b, n)]

    def seam(self, points, width=0.006):
        """A gap between panels: dark line over points of the side, (z, y)."""
        p = np.array([self.plan("S", z, y) for z, y in points]) + np.array([0.0042, 0, 0])
        d = np.gradient(p, axis=0)
        d /= np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-9)
        s = np.cross(d, [1.0, 0, 0])
        s /= np.maximum(np.linalg.norm(s, axis=1, keepdims=True), 1e-9)
        self.skin.grid(np.stack([p - s * width / 2, p + s * width / 2]), mirror=True, soft=180, **SEAM)

    def blob(self, c, size, look, n=(7, 10), power=2.6, mirror=True, cut=None):
        """Rounded housing: a superellipsoid."""
        t = np.linspace(-np.pi / 2, np.pi / 2, n[0])
        f = np.linspace(0, 2 * np.pi, n[1] + 1)
        p = lambda v: np.sign(v) * np.abs(v) ** (2 / power)
        P = np.stack([np.outer(p(np.cos(t)), p(np.cos(f))) * size[0], np.repeat(p(np.sin(t))[:, None], len(f), 1) * size[1], np.outer(p(np.cos(t)), p(np.sin(f))) * size[2]], -1)
        if cut is not None:
            P[..., 2] = np.minimum(P[..., 2], cut)
        P = P + np.asarray(c, float)
        flip = None
        s = Skin(middle=lambda m: np.broadcast_to(np.asarray(c, float), m.shape))
        s.grid(P, mirror=mirror, flip=flip, **look)
        for T, k in zip(s.t, s.looks):
            self.skin.triangles(T, **k)

    def mirrors(self, at, size=(0.115, 0.075, 0.075), look=BODY):
        """Outside mirrors on short arms."""
        d, y, x = at
        z = self.z0 + d
        c = np.array([x, y, z])
        if self.lod == NEAR:
            self.blob(c, size, look, cut=size[2] * 0.72)
            g = np.array([[-0.8, -0.72], [0.8, -0.72], [0.8, 0.74], [-0.8, 0.74]]) * np.array(size[:2])
            q = np.stack([g[:, 0] + c[0], g[:, 1] + c[1], np.full(4, z + size[2] * 0.735)], 1)
            for m in (1, -1):
                v = q * np.array([m, 1, 1])
                self.b.flat(v, [(0, 1, 2, 3) if m > 0 else (3, 2, 1, 0)], color=(120, 126, 132), mat=GLASS)
            for m in (1, -1):
                self.b.beam((m * (x - size[0]), y - 0.045, z + 0.01), (m * (x - size[0] - 0.09), y - 0.06, z + 0.03), 0.05, 0.03, color=(16, 16, 17), mat=PAINT)
        elif self.lod == MIDDLE:
            for m in (1, -1):
                self.b.box((m * x, y, z), (size[0] * 1.8, size[1] * 1.7, size[2] * 1.4), **look)

    def floor(self):
        z0, z1 = self.z0 + 0.25, -self.z0 - 0.25
        y, w = self.sill + 0.02, self.W / 2 - 0.1
        self.b.flat([(-w, y, z0), (w, y, z0), (w, y, z1), (-w, y, z1)], [(0, 1, 2, 3)], color=(10, 10, 11), mat=MATTE, ao=0.3)

    def wheels(self, style="five", color=(176, 178, 180), width=0.225, rim=None):
        x = self.W / 2 - width / 2 - self.s.get("tuck", 0.030)
        for a, z in enumerate(self.axles):
            if z > -self.z0:
                continue
            for s in (0, 1):
                m = 1 if s else -1
                wheel(self.b, m * x, z, self.r, width, 1 + a * 2 + s, self.lod, style, rim, color)
                x0 = float(self.half(np.array(z), np.array(self.r + self.R))) - 0.012
                well(self.b, m * x0, m * (self.W / 2 - 0.42), z, self.r, self.R - 0.002, self.lod)

    def plate(self, y, d=None, wide=0.305):
        """Licence plate on the rear: Tennessee since 2022 is dark blue with white characters."""
        z = -self.z0 - float(self.tail(np.array(y))) + 0.012 if d is None else d
        h = wide / 2
        q = [(h, y - 0.076, z), (-h, y - 0.076, z), (-h, y + 0.076, z), (h, y + 0.076, z)]
        self.b.flat(q, [(3, 2, 1, 0)], color=(20, 34, 74), mat=PAINT, light=0.004, prog=TAIL)
        if self.lod == NEAR:
            for k in range(6):
                x = -0.105 + k * 0.042
                self.b.box((x, y - 0.006, z + 0.001), (0.022, 0.062, 0.002), color=(226, 228, 230), mat=PAINT, light=0.006, prog=TAIL)

    def finish(self):
        self.skin.write(self.b)
        return self.b
