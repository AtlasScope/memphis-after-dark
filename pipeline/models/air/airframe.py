"""Builds an aircraft from its sizes: body, wings with moving flaps, tail, engines, legs, doors, glass and livery.

Only the right half is modelled; the renderer mirrors it. What differs between the sides (letters, the cargo door) goes
into a second mesh. The origin is on the ground below the main wheels, the nose points to -Z.
"""
import numpy as np
import shapely

from mesh_format import GLASS, LAMP, METAL, PAINT, RUBBER

from . import parts as p
from . import words
from .forms import BODIES, PANES
from .parts import BARE, BRIGHT, CABIN, DOOR, HOLD, SKIN, WINGSKIN, WORD, Craft
from .skin import Sheet, Tube, Wing
from .specs import NOSES, Spec

WHITE, PURPLE = (243, 244, 246), (77, 20, 140)
WING_GREY = (168, 173, 178)
MILITARY = (118, 123, 126)
# Painted parts: the livery of each aircraft gives these their colour (src/world/air/liveries.ts).
BODY, REAR, BELLY, COWL, TIP = 1, 2, 3, 4, 5
LOD = {
    "fine": dict(around=24, nose=20, body=7, tail=13, chord=11, span=4, sides=28, wheels=True),
    "mid": dict(around=11, nose=8, body=2, tail=6, chord=5, span=2, sides=14, wheels=False),
    "far": dict(around=5, nose=4, body=2, tail=3, chord=3, span=2, sides=7, wheels=False),
}


def fuselage_rows(s: Spec):
    """Outline of the body from its nose shape, a straight middle and a tail that rises to its tip."""
    if s.outline:
        return s.outline
    w, h, c = s.body
    if s.nose in BODIES:
        return [(d, half, c + top, c + low, 2.0) for d, half, top, low in BODIES[s.nose]]
    start, end, ey, er = s.tail
    k = s.nose_long / 1.5
    rows = [(d * k, a * w, c + t * h, c + b * h, 2 + (s.square - 2) * min(1, d / 1.0)) for d, t, b, a in NOSES[s.nose]]
    if start - s.nose_long > 4:
        rows += [((s.nose_long + start) / 2, w / 2, c + h / 2, c - h / 2, s.square)]
    top, low = c + h / 2, c - h / 2
    for u in (0.0, 0.1, 0.2, 0.32, 0.45, 0.58, 0.7, 0.82, 0.92, 1.0):
        rise = (np.sqrt(u * u + 0.05) - np.sqrt(0.05)) / (np.sqrt(1.05) - np.sqrt(0.05))
        half = er + (w / 2 - er) * (1 - u**1.75)
        rows.append((start + (end - start) * u, half, top - (top - ey - er) * u**2.8, low + (ey - er - low) * rise, s.square + (2 - s.square) * u))
    return rows


def warped(stations, edge, at):
    """Rows of the grid pulled so that row `at` follows the colour edge; the others give way less the further off they are."""
    S = np.repeat(np.asarray(stations, float)[:, None], len(edge), 1)
    move = edge - S[at]
    reach = 2.0 * np.abs(move).max()
    return S + move * np.clip(1 - np.abs(S - S[at]) / reach, 0, 1)


class Airframe:
    def __init__(self, spec: Spec, lod: str):
        self.s, self.lod, self.q = spec, lod, LOD[lod]
        self.fine = lod == "fine"
        self.half = Craft(f"{spec.id}.{lod}")
        self.odd = Craft(f"{spec.id}.{lod}.odd")
        self.tube = Tube(fuselage_rows(spec), spec.gear)
        self.wing = Wing(spec.wing, spec.gear)
        fed, grey = spec.livery == "fedex", spec.livery == "grey"
        self.skin = MILITARY if grey else WHITE
        self.wing_color = MILITARY if grey else (WHITE if spec.id in ("at72", "c408", "c208", "c172", "pa28", "be58", "b350") else WING_GREY)
        self.tail_color, self.tail_mat = PURPLE if fed else MILITARY if grey else WHITE, SKIN
        self.cowl = MILITARY if grey else WHITE

    def build(self):
        self.body()
        self.wings()
        self.tail()
        for e in self.s.engines:
            self.engine(e)
        for e in self.s.props:
            self.prop(e)
        for x0, y0, d0, x1, y1, d1, deep in self.s.struts:
            # Lift struts are flat, like a small wing standing on end.
            self.half.beam((x0, y0, d0 - self.s.gear), (x1, y1, d1 - self.s.gear), deep * 0.3, deep, color=self.wing_color, mat=WINGSKIN)
        self.legs()
        if self.lod != "far":
            self.glass()
            self.letters()
        if self.fine:
            self.details()
        return [m for m in (self.half, self.odd) if m.count]

    # Body ----------------------------------------------------------------------
    def body(self):
        s, q, t = self.s, self.q, self.tube
        nose = s.nose_long * (np.linspace(0.004 ** 0.5, 1, q["nose"]) ** 2)
        start, end = s.tail[:2]
        if s.nose_long > start - 0.5:
            nose = nose[nose < start - 0.3]
        middle = np.linspace(max(nose[-1], s.nose_long * 0.999), start, q["body"] + 1)[1:]
        tail = start + (end - start) * (np.linspace(0, 1, q["tail"] + 1)[1:] ** 0.92)
        S = np.unique(np.round(np.r_[nose, middle, tail], 4))
        w, h, c = s.body
        phi = np.linspace(0, np.pi, q["around"] + 1)
        belt = None
        if s.windows and self.lod != "far":
            # The window belt is a row of its own, drawn by the renderer.
            up = s.windows[2]
            size = s.windows[3] if len(s.windows) > 3 else 1.0
            a = t.height_to_angle(c + up + 0.32 * size)
            z = t.height_to_angle(c + up - 0.32 * size)
            phi = np.unique(np.r_[phi[np.abs(phi - (a + z) / 2) > (z - a) / 2 + np.pi / q["around"] * 0.45], a, z])
            belt = int(np.argmin(np.abs(phi - a)))
        at = None
        if s.purple:
            crown, keel = s.purple
            edge = crown + (keel - crown) * (0.5 - 0.5 * np.cos(np.clip(phi / np.pi * 1.04, 0, 1) * np.pi)) ** 0.85
            at = int(np.argmin(np.abs(S - edge.mean())))
            # Enough rows for the edge to bend between.
            if self.lod != "far":
                S = np.unique(np.r_[S, np.linspace(keel - 2.5, crown + 2.0, 7 if self.fine else 4)])
                at = int(np.argmin(np.abs(S - edge.mean())))
            G = warped(S, edge, at)
        else:
            G = np.repeat(S[:, None], len(phi), 1)
        sheet = t.sheet(G, phi)
        self.sheet = sheet
        uv = np.stack([np.repeat(G[:, :1], len(phi), 1) * 0 + G, 40 + sheet.C[..., 1]], -1)
        skip = (lambda i, j: belt is not None and j == belt)
        last = len(S) - 1
        lower = self.skin
        if at is None:
            sheet.emit(self.half, uv=uv, skip=skip, color=lower, mat=SKIN, part=BODY)
        else:
            sheet.emit(self.half, rows=(0, at), uv=uv, skip=skip, color=self.skin, mat=SKIN, part=BODY)
            sheet.emit(self.half, rows=(at, last), uv=uv, skip=skip, color=PURPLE, mat=SKIN, part=REAR)
        if belt is not None:
            # In this strip v runs from 0 at the lower edge to 1 at the upper, u counts metres from the first window.
            from_s, to_s = s.windows[:2]
            size = s.windows[3] if len(s.windows) > 3 else 1.0
            strip = Sheet(sheet.P[:, belt: belt + 2], sheet.N[:, belt: belt + 2], sheet.C[:, belt: belt + 2], sheet.flip)
            inside = (S >= from_s) & (S <= to_s)
            chart = np.stack([G[:, belt: belt + 2], np.repeat(np.array([[40 + 0.64 * size, 40.0]]), len(S), 0)], -1)
            rows = np.nonzero(inside)[0]
            i0, i1 = rows[0], rows[-1]
            strip.emit(self.half, rows=(0, i0), uv=chart, color=self.skin, mat=SKIN, part=BODY)
            strip.emit(self.half, rows=(i0, i1), uv=chart, color=self.skin, mat=CABIN, light=0.02 * size, part=BODY)
            strip.emit(self.half, rows=(i1, last), uv=chart, color=self.skin, mat=SKIN, part=BODY)
        # Close the nose and the tail.
        tail = sheet.P[-1]
        mid = np.array([0, s.tail[2], end - s.gear])
        color = PURPLE if s.purple else self.skin
        n = np.tile([0, 0, 1.0], (len(tail) + 1, 1))
        self.half.add(np.r_[tail, [mid]], n, [(k, len(tail), k + 1) for k in range(len(tail) - 1)], color=(70, 70, 74) if s.engines and not s.props else color, mat=METAL)
        first = sheet.P[0]
        tip = np.array([0, (first[0, 1] + first[-1, 1]) / 2, -s.gear])
        self.half.add(np.r_[first, [tip]], np.r_[sheet.N[0], [[0, 0, -1.0]]], [(k, k + 1, len(first)) for k in range(len(first) - 1)], color=self.skin, mat=SKIN, part=BODY)
        if s.fairing and self.lod != "far":
            self.fairing(*s.fairing)

    def fairing(self, s0, s1, width=1.02):
        """The bulge that joins wing and body and houses the wheels. It grows out of the body and sinks back into it."""
        s = self.s
        w, h, c = s.body
        rows = []
        for u in np.linspace(0, 1, 11):
            f = np.clip(np.sin(np.pi * u), 0, 1) ** 0.5
            half, _, low, _ = self.tube.size(s0 + (s1 - s0) * u)
            rows.append((s0 + (s1 - s0) * u, half * (0.95 + (width - 0.95) * f), c + h / 2 * 0.95, low + 0.0225 * h - (0.035 * h + 0.2) * f, 2.0 + 0.95 * f))
        t = Tube(rows, s.gear)
        n = 15 if self.fine else 7
        S = s0 + (s1 - s0) * (0.5 - 0.5 * np.cos(np.linspace(0, np.pi, n)))
        phi = np.linspace(np.pi * (0.5 if not s.high_wing else 0.58), np.pi, 12 if self.fine else 6)
        sh = t.sheet(S, phi)
        sh.emit(self.half, color=self.skin if s.livery == "grey" else (222, 225, 228), mat=SKIN, part=BELLY, uv=np.stack([S[:, None] + 0 * phi, 40 + sh.C[..., 1]], -1))

    # Wings ---------------------------------------------------------------------
    def wings(self):
        s, q, w, b = self.s, self.q, self.wing, self.half
        cut = s.flap_from
        last = len(s.wing) - 1
        for k in range(last):
            tip = k == last - 1
            rows = 2 if tip or self.lod == "far" else q["span"]
            for up in (True, False):
                back = 1.0
                edges = [k, k + 1]
                flapped = [f for f in s.flaps if f[0] >= k - 0.01 and f[1] <= k + 1.01] if self.lod != "far" else []
                if flapped:
                    a, z = flapped[0]
                    edges = [k, a, z, k + 1]
                for e0, e1 in zip(edges[:-1], edges[1:]):
                    if e1 - e0 < 1e-3:
                        continue
                    here = bool(flapped) and e0 == flapped[0][0]
                    x1 = (0.80 if up else cut) if here else back
                    lead = s.slats and self.lod != "far" and k > 0 and s.livery != "grey"
                    if lead:
                        w.strip(e0, e1, lambda c: (0.0, (0.12 + 0.022 * c) / c), up, rows, max(3, q["chord"] // 2)).emit(b, color=BARE, mat=BRIGHT)
                    w.strip(e0, e1, lambda c: ((0.12 + 0.022 * c) / c if lead else 0.0, x1), up, rows, q["chord"], knee=None if here or not s.flaps or self.lod == "far" else 0.80 if up else cut).emit(b, color=self.wing_color, mat=WINGSKIN)
                    if here and up:
                        self.flap(e0, e1, cut, 0 if k == 1 else 1)
        self.tip_cap(w, last)
        if s.winglet and self.lod != "far":
            self.winglet()
        if self.fine and s.flaps and s.engines and not s.t_tail:
            self.tracks()

    def tip_cap(self, w, eta):
        x = 0.5 - 0.5 * np.cos(np.linspace(0, np.pi, 9 if self.fine else 5))
        up, low = w.at(np.full(len(x), eta - 1e-6), x, True), w.at(np.full(len(x), eta - 1e-6), x, False)
        n = len(x)
        out = [0, 1.0, 0] if w.fin else [1.0, 0, 0]
        tri = [t for i in range(n - 1) for t in ((i, i + 1, n + i + 1), (i, n + i + 1, n + i))]
        P = np.r_[up, low]
        e = np.cross(P[tri[4][1]] - P[tri[4][0]], P[tri[4][2]] - P[tri[4][0]])
        if e @ np.array(out) < 0:
            tri = [t[::-1] for t in tri]
        self.half.add(P, np.tile(out, (2 * n, 1)), tri, color=self.wing_color if not w.fin else self.tail_color, mat=WINGSKIN if not w.fin else self.tail_mat, part=REAR if w.fin else 0)

    def ribs(self, e0, e1, cut):
        """The ends of the fixed trailing edge beside a flap, seen when the flap is out."""
        x = np.array([cut, 0.80, 0.9, 1.0]) if self.fine else np.array([cut, 1.0])
        n = len(x)
        for eta, out in ((e0, 1.0), (e1, -1.0)):
            P = np.r_[self.wing.at(np.full(n, eta), x, True), self.wing.at(np.full(n, eta), x, False)]
            tri = [k for i in range(n - 1) for k in ((i, i + 1, n + i + 1), (i, n + i + 1, n + i))]
            e = np.cross(P[tri[0][1]] - P[tri[0][0]], P[tri[0][2]] - P[tri[0][0]])
            self.half.add(P, np.tile([out, 0, 0], (2 * n, 1)), [k[::-1] for k in tri] if e[0] * out < 0 else tri, color=self.wing_color, mat=WINGSKIN)

    def flap(self, e0, e1, cut, number):
        """A flap with its own nose, hidden in the wing until it slides out, and the plates above it that dump the lift."""
        w, b = self.wing, self.half
        side = np.array([st[0] for st in self.s.wing])
        gap = 0.03 / (np.interp(e1, np.arange(len(side)), side) - np.interp(e0, np.arange(len(side)), side)) * (e1 - e0)
        self.ribs(e0, e1, cut)
        eta = np.linspace(e0 + gap, e1 - gap, 2)[:, None]
        n = 8 if self.fine else 4
        x = cut + 0.015 + (1 - cut - 0.015) * (1 - np.cos(np.linspace(0, np.pi / 2, n))) ** 1.1
        up, low = w.at(eta, x[None], True), w.at(eta, x[None], False)
        # Round the front between the two skins.
        k = np.clip((x - x[0]) / (0.05), 0, 1) ** 0.5
        mid = (up + low) / 2
        up, low = mid + (up - mid) * k[None, :, None] * 0.97, mid + (low - mid) * k[None, :, None]
        b.piece = p.FLAP_IN + number
        for P, sign in ((up, 1), (low, -1)):
            de = P[-1] - P[0]
            dx = np.gradient(P, axis=1)
            nn = np.cross(np.broadcast_to(de, dx.shape), dx)
            nn /= np.maximum(np.linalg.norm(nn, axis=-1, keepdims=True), 1e-9)
            turned = np.mean(nn[..., 1]) * sign < 0
            nn = -nn if turned else nn
            nn[:, 0] = [0, 0, -1]
            Sheet(P, nn, np.stack([P[..., 0], P[..., 2]], -1), flip=bool(turned)).emit(b, color=self.wing_color, mat=WINGSKIN)
        for r in (0, 1):
            ring = np.r_[up[r], low[r][::-1]]
            m = len(ring)
            out = np.array([-1.0 if r == 0 else 1.0, 0, 0])
            tri = [(0, i, i + 1) for i in range(1, m - 1)]
            e = np.cross(ring[tri[2][1]] - ring[0], ring[tri[2][2]] - ring[0])
            tri = [t[::-1] for t in tri] if e @ out < 0 else tri
            b.add(ring, np.tile(out, (m, 1)), tri, color=self.wing_color, mat=WINGSKIN)
        b.piece = p.STILL
        # The dark step in the wing behind which the flap hides.
        a, c = w.at(eta[:, 0], np.full(2, cut), False), w.at(eta[:, 0], np.full(2, 0.80), True)
        b.add([a[0], a[1], c[1], c[0]], np.tile([0, -0.3, 0.95], (4, 1)), [(0, 1, 2), (0, 2, 3)] if np.cross(a[1] - a[0], c[1] - a[0])[2] > 0 else [(2, 1, 0), (3, 2, 0)], color=(58, 62, 58), mat=PAINT, ao=0.5)
        if not self.fine:
            return
        b.piece = p.SPOILER
        count = 3 if number else 2
        for i in range(count):
            f0, f1 = e0 + (e1 - e0) * (0.06 + 0.9 * i / count), e0 + (e1 - e0) * (0.06 + 0.9 * (i + 0.94) / count)
            q4 = w.at(np.array([f0, f1, f1, f0]), np.array([0.625, 0.625, 0.785, 0.785]), True) + np.array([0, 0.018, 0])
            nn = np.cross(q4[1] - q4[0], q4[2] - q4[0])
            nn /= np.linalg.norm(nn)
            flip = nn[1] < 0
            nn = -nn if flip else nn
            t = [(0, 1, 2), (0, 2, 3)]
            b.add(q4, np.tile(nn, (4, 1)), [k[::-1] for k in t] if flip else t, color=self.wing_color, mat=WINGSKIN)
            b.add(q4 - nn * 0.03, np.tile(-nn, (4, 1)), t if flip else [k[::-1] for k in t], color=(150, 60, 50), mat=PAINT)
        b.piece = p.STILL

    def tracks(self):
        """Fairings of the flap tracks, the canoes under every airliner's wing."""
        s, w, b = self.s, self.wing, self.half
        size = 1.0 if s.body[0] > 4.5 else 0.68
        for eta in ((1.55, 2.18, 2.42, 2.62) if s.id != "b77l" else (1.5, 2.15, 2.4, 2.65, 2.9)):
            low = w.at(eta, np.array([0.5, 0.62, 0.78, 1.0]), False)
            x, c = low[0][0], w.at(eta, 1.0)[2] - w.at(eta, 0.0)[2]
            z0, z1 = low[0][2], low[-1][2] + 0.16 * c
            r = 0.24 * size
            y = np.interp(np.linspace(z0, z1, 7), low[:, 2], low[:, 1])
            z = np.linspace(z0, z1, 7)
            rr = r * np.array([0.05, 0.62, 0.95, 1.0, 0.85, 0.5, 0.04])
            drop = np.array([0.0, 0.1, 0.17, 0.2, 0.16, 0.06, 0.0]) * size
            b.tube(np.stack([np.full(7, x), y - drop, z], 1), rr, sides=8, caps=False, color=self.wing_color, mat=WINGSKIN)

    def winglet(self):
        kind, size, *more = self.s.winglet
        s, b = self.s, self.half
        side, le, te, y = s.wing[-1][:4]
        c = te - le
        tint = PURPLE if s.livery == "fedex" else self.skin

        def blade(le0, te0, y0, le1, te1, y1, x0, x1):
            w = Wing([(y0, le0, te0, 0, 0.09, 0), (y1, le1, te1, 0, 0.08, 0)], s.gear, camber=0.0, fin=True)
            for up in (True, False):
                sh = w.sheet(0, 1, 0, 1, up, 2, 7 if self.fine else 4)
                lean = x0 + (x1 - x0) * (sh.P[..., 1] - y0) / (y1 - y0)
                sh.P[..., 0] += lean
                sh.emit(b, color=tint, mat=SKIN, part=TIP)

        def curved(turn, lean):
            """The end of the wing bends up in an arc and goes on as a blade."""
            arc = turn * lean
            long = arc + (size - turn * (1 - np.cos(lean))) / np.sin(lean)
            f = arc / long
            w = Wing([(0, le, te, 0, 0.09, 0), (arc, le + c * 1.32 * f**1.3, te + c * 0.84 * f**1.6, 0, 0.085, 0), (long, le + c * 1.32, te + c * 0.84, 0, 0.08, 0)], s.gear, camber=0.0, fin=True)
            for up in (True, False):
                sh = w.strip(0, 2, lambda _: (0.0, 1.0), up, np.r_[np.linspace(0, 1, 6 if self.fine else 3), 2], 7 if self.fine else 4)
                off, way = sh.P[..., 0].copy(), sh.P[..., 1].copy()
                a, rest = np.clip(way / turn, 0, lean), np.maximum(way - arc, 0)
                sn, cs = np.sin(a), np.cos(a)
                sh.P[..., 0] = side - 0.01 + turn * sn + rest * cs + off * sn
                sh.P[..., 1] = y + turn * (1 - cs) + rest * sn - off * cs
                nx, ny = sh.N[..., 0].copy(), sh.N[..., 1].copy()
                sh.N[..., 0], sh.N[..., 1] = nx * sn + ny * cs, ny * sn - nx * cs
                sh.emit(b, color=tint, mat=SKIN, part=TIP)

        if kind == "blended":
            curved(more[0] if more else 0.5, np.radians(77))
        elif kind == "up":
            blade(le + 0.05, te, y - 0.02, le + c * 0.75, te + c * 0.3, y + size, side - 0.02, side + (more[0] if more else 0.35))
        elif kind == "fence":
            blade(le + 0.1, te + 0.1, y - 0.05, le + 1.5, te + 0.5, y + 0.85, side - 0.05, side + 0.05)
            blade(te + 0.2, te + 0.75, y - 0.75, le + 0.1, te + 0.1, y - 0.02, side + 0.02, side - 0.05)
        else:
            blade(le + 0.25, te + 0.1, y - 0.05, le + 1.95, te + 1.15, y + 1.95, side - 0.05, side + 0.42)
            blade(le + 0.95, te + 0.15, y - 0.62, le + 0.35, te + 0.0, y, side + 0.22, side - 0.02)

    # Tail ----------------------------------------------------------------------
    def tail(self):
        s, q, b = self.s, self.q, self.half
        fed = s.livery == "fedex"
        st = Wing(s.stab, s.gear, camber=-0.004)
        color, mat = (WING_GREY if fed and not s.t_tail else PURPLE if fed else self.skin if s.livery != "grey" else MILITARY, WINGSKIN if fed and not s.t_tail else self.tail_mat if s.t_tail else WINGSKIN)
        big = s.nose in BODIES and self.lod != "far"
        for k in range(len(s.stab) - 1):
            for up in (True, False):
                if big:
                    st.strip(k, k + 1, lambda c: (0.0, 0.16 / c), up, 2, 3).emit(b, color=BARE, mat=BRIGHT)
                st.strip(k, k + 1, lambda c: (0.16 / c if big else 0.0, 1.0), up, 2, q["chord"]).emit(b, color=color, mat=mat, part=REAR if mat == SKIN else 0)
        self.tip_cap(st, len(s.stab) - 1)
        self.fin = Wing(s.fin, s.gear, camber=0.0, fin=True)
        # Only the right skin: the other one is its mirror image. Rows follow the stations, more on the long straight part.
        steps = np.diff([f[0] for f in s.fin])
        k, last = int(np.argmax(steps)), len(s.fin) - 1
        etas = np.r_[np.arange(0, k + 1), k + np.arange(1, 4) / 4, np.arange(k + 1, last + 1)] if self.fine else np.arange(last + 1) if self.lod == "mid" else np.array([0, k, k + 1, last])
        edge = 0.42 if fed and big else 0.0
        chart = lambda sh: np.stack([sh.P[..., 2] + s.gear, sh.P[..., 1]], -1)
        if edge:
            # The front of the purple fin and its long fillet stay white.
            sh = self.fin.strip(0, last, lambda c: (0.0, edge / c), True, etas, 4)
            sh.emit(b, color=self.skin, mat=SKIN, part=BODY, uv=chart(sh))
        sh = self.fin_sheet = self.fin.strip(0, last, lambda c: (edge / c, 1.0), True, etas, q["chord"])
        sh.emit(b, color=self.tail_color, mat=self.tail_mat, part=REAR, uv=chart(sh))
        self.tip_cap(self.fin, last)
        if s.dorsal and self.lod != "far":
            self.dorsal(*s.dorsal)

    def dorsal(self, long, high):
        """The low fin that runs forward from the foot of the big one."""
        s = self.s
        foot, _ = s.fin[0][1], 0
        n = 6
        f = np.linspace(0, 1, n)
        d = foot - long + long * 1.35 * f
        crown = self.tube.size(d)[1]
        y = crown + high * f**1.6 * 1.35
        half = 0.02 + 0.045 * s.body[1] * f
        P = np.r_[np.stack([np.zeros(n), y, d - s.gear], 1), np.stack([half, crown - 0.04, d - s.gear], 1)]
        nn = np.r_[np.tile([0.96, 0.25, -0.12], (n, 1)), np.tile([0.96, 0.25, -0.12], (n, 1))]
        tri = [t for i in range(n - 1) for t in ((i, n + i + 1, n + i), (i, i + 1, n + i + 1))]
        e = np.cross(P[tri[-1][1]] - P[tri[-1][0]], P[tri[-1][2]] - P[tri[-1][0]])
        self.half.add(P, nn, [t[::-1] for t in tri] if e[0] < 0 else tri, color=self.tail_color, mat=self.tail_mat, part=REAR)

    # Power ---------------------------------------------------------------------
    def engine(self, e):
        s, q, b = self.s, self.q, self.half
        tail = e.get("tail")
        arc = (0.0, np.pi) if tail else (0.0, 2 * np.pi)
        g = s.gear
        squash = None
        if e.get("squash"):
            k = e["squash"]
            squash = lambda a: np.where(np.cos(a) < 0, 1 - (1 - k) * np.abs(np.cos(a)) ** 1.5, 1.0)
        core = (e["core"][0] - g, e["core"][1]) if e["core"] else None
        plug = (e["plug"][0] - g, e["plug"][1]) if e["plug"] else None
        cowl = PURPLE if s.livery == "fedex" and tail else self.cowl
        first = len(b.p)
        p.nacelle(b, (e["x"], e["y"]), e["front"] - g, e["back"] - g, e["r"], fan_z=e["fan_z"], core=core if self.lod != "far" else None, plug=plug if self.lod != "far" else None,
                  sides=q["sides"] // (2 if tail else 1), arc=arc, sleeve=(e["sleeve"] - g) if self.fine else None, fine=self.fine, squash=squash, cowl=cowl, paint=REAR if tail else COWL, nozzle=e.get("nozzle", 0.80),
                  piece=p.SLEEVE_TAIL if tail else p.SLEEVE, lip=BARE)
        sink = e.get("sink", 0.0)
        for part in b.p[first:] if sink else ():
            # The tail engine of the MD-11 points a little downwards at its back.
            part[:, 1] -= sink * (part[:, 2] - (e["front"] - g))
        if tail:
            # The foot of the fin carries the engine and joins it to the body.
            n = 9 if self.lod != "far" else 4
            u = np.linspace(0, 1, n)
            d = e["front"] + 1.6 + (e["back"] - e["front"] - 2.1) * u
            w = 0.42 * np.sin(np.pi * np.clip(0.06 + 0.9 * u, 0, 1)) ** 0.6
            low, high = self.tube.size(d)[1] - 0.12, e["y"] - e["r"] * 0.8 - sink * (d - e["front"])
            P = np.r_[np.stack([w, low, d - g], 1), np.stack([w, high, d - g], 1)]
            t = np.gradient(w, d)
            N = np.stack([np.ones(n), np.zeros(n), -t], 1)
            N /= np.linalg.norm(N, axis=1, keepdims=True)
            b.add(P, np.r_[N, N], [k for i in range(n - 1) for k in ((i, n + i, n + 1 + i), (i, n + 1 + i, i + 1))], color=cowl, mat=SKIN, part=REAR)
        if tail or self.lod == "far":
            return
        x, y, r = e["x"], e["y"], e["r"]
        if e.get("side"):
            # A stub that carries the engine at the side of the tail.
            body = float(self.tube.size((e["front"] + e["back"]) / 2)[0])
            w = Wing([(body * 0.7, e["front"] + 0.9, e["back"] - 0.4, y - 0.02, 0.09, 0), (x - r * 0.9, e["front"] + 1.0, e["back"] - 0.5, y, 0.09, 0)], g, camber=0)
            for up in (True, False):
                w.sheet(0, 1, 0, 1, up, 2, 6).emit(b, color=self.skin, mat=SKIN, part=BODY)
            return
        # The pylon, from the cowl to the wing.
        if self.fine and s.livery == "fedex":
            self.cowl_mark(x, y, e["front"] - g, r)
        side = np.array([st[0] for st in s.wing])
        eta = float(np.interp(x, side, np.arange(len(side))))
        le, te = (float(np.interp(x, side, [st[i] for st in s.wing])) for i in (1, 2))
        under = lambda xi: float(self.wing.at(eta, xi, False)[1])
        spine = []
        hood = y + r * 0.96
        top0 = y + r + 0.05
        for z in np.linspace(e["front"] + r * 0.56, le + 0.62 * (te - le), 9):
            xi = (z - le) / (te - le)
            top = under(max(xi, 0.0)) + 0.12 if xi > 0.02 else top0 + (under(0.02) + 0.16 - top0) * (max(z - e["front"] - r * 0.55, 0) / max(le - e["front"] - r * 0.55, 0.1)) ** 1.1
            if z < e["back"] - 0.2:
                low = hood - 0.15
            else:
                f = min(1, (z - e["back"] + 0.2) / max(le + 0.62 * (te - le) - e["back"] + 0.2, 0.1))
                low = (y + r * 0.62) * (1 - f) + (under(max(xi, 0.0)) + 0.05) * f
            spine.append((z - g, min(low, top - 0.02), top))
        p.pylon(b, x, spine, width=0.36 * r / 1.4 + 0.06, color=self.cowl, part=COWL)

    def cowl_mark(self, x, y, front, r):
        """The wordmark on both sides of an engine, a little below its middle."""
        z = front + r * np.array([0.35, 0.6, 1.0, 1.5, 2.0])
        f = r * np.interp(z, front + r * np.array([0.18, 0.35, 0.6, 1.0, 1.5, 2.2]), [0.972, 0.995, 1.0, 0.985, 0.955, 0.93])
        a = np.linspace(np.radians(82), np.radians(120), 6)
        P = np.stack([x + f[:, None] * np.sin(a), y + f[:, None] * np.cos(a), np.repeat(z[:, None], 6, 1)], -1)
        N = np.stack([np.broadcast_to(np.sin(a), P.shape[:2]), np.broadcast_to(np.cos(a), P.shape[:2]), np.zeros(P.shape[:2])], -1)
        v = r * (np.pi / 2 - a)
        cap = 0.385 * r
        width = words.measure("fedex") * cap
        mid, low = front + r * 1.14, -0.42 * r
        outer = Sheet(P, N, np.stack([np.repeat(-z[:, None], 6, 1), np.broadcast_to(v, P.shape[:2])], -1))
        m = np.array([-1.0, 1, 1])
        inner = Sheet((P - [x, 0, 0]) * m + [x, 0, 0], N * m, np.stack([np.repeat(z[:, None], 6, 1), np.broadcast_to(v, P.shape[:2])], -1), True)
        for way in (1, -1):
            for sh, reads in ((outer, way), (inner, -way)):
                both = Sheet(sh.P * [way, 1, 1], sh.N * [way, 1, 1], sh.C * [way, 1], sh.flip != (way < 0))
                self.word(both, "fedex", (-mid if reads > 0 else mid) - width / 2, low, cap, COWL, 0.008)

    def prop(self, e):
        s, b, g = self.s, self.half, self.s.gear
        x, y, z = e["x"], e["y"], e["z"] - g
        fine = self.lod != "far"
        blades = e["blades"]
        if e["nacelle"]:
            a, c, r = e["nacelle"]
            sides = self.q["sides"]
            L = c - a
            prof = [(r * 0.42, a - g), (r * 0.66, a - g + 0.08), (r * 0.86, a - g + L * 0.12), (r, a - g + L * 0.3), (r * 0.98, a - g + L * 0.55), (r * 0.72, a - g + L * 0.8), (r * 0.12, c - g)]
            tall = (lambda k: 1 + 0.32 * np.abs(np.cos(k)) ** 1.4) if s.id == "at72" else (lambda k: 1 + 0.18 * np.abs(np.cos(k)) ** 1.4)
            p.spin(b, prof, (x, y, 0), sides, squash=tall, color=self.cowl, mat=SKIN, part=COWL)
            if self.fine:
                # Air intake under the spinner and the exhaust at the side.
                p.spin(b, [(r * 0.28, a - g - 0.02), (r * 0.33, a - g - 0.06), (r * 0.38, a - g + 0.12)], (x, y - r * 0.92, 0), 12, color=(60, 62, 66), mat=METAL)
                b.tube([(x + r * 0.7, y + 0.05, a - g + L * 0.42), (x + r * 1.12, y + 0.02, a - g + L * 0.5)], r * 0.2, sides=10, caps=True, color=(110, 104, 96), mat=p.BURNT)
        elif self.fine and s.id == "c208":
            b.tube([(0.5, y - 0.35, z + 0.75), (0.82, y - 0.42, z + 1.0)], 0.13, sides=10, caps=True, color=(110, 104, 96), mat=p.BURNT)
        if x < 1e-6:
            # A propeller in the middle is whole, so it belongs to the mesh that is not mirrored.
            if fine:
                p.propeller(self.odd, (0.0, y, z), e["r"], blades, chord=0.13 * e["r"] + 0.03, spinner=0.13 * e["r"] + 0.06)
        elif fine:
            p.propeller(b, (x, y, z), e["r"], blades, chord=0.13 * e["r"] + 0.03, spinner=0.13 * e["r"] + 0.05)

    # Legs ----------------------------------------------------------------------
    def legs(self):
        s, b = self.s, self.half
        fine = self.q["wheels"]
        if self.lod == "far":
            b.piece = p.MAIN_GEAR
            for x, r, w, axles, pair, step, top, z in s.legs:
                b.box((x, r, z), (max(2 * pair, 0.2) + w, 2 * r, max(axles - 1, 0) * step + 1.6 * r), color=(30, 30, 32), mat=RUBBER, skip=("+y",))
                b.box((x, (r + top) / 2, z), (0.22, top - r, 0.24), color=p.STRUT, mat=PAINT, skip=("+y", "-y"))
            b.piece = p.NOSE_GEAR
            r, w, pair, top = s.nose_wheel
            b.box((pair / 2, r, s.gear - s.base - s.gear), (pair + w, 2 * r, 1.6 * r), color=(30, 30, 32), mat=RUBBER, skip=("+y", "-x"))
            b.piece = p.STILL
            return
        for i, (x, r, w, axles, pair, step, top, z) in enumerate(s.legs):
            b.piece = p.CENTRE_GEAR if x < 1.0 else p.MAIN_GEAR
            leg = Craft("leg")
            door = (1.7 * r / 0.58, (top - r) * 0.62, (225, 228, 231) if s.livery != "grey" else MILITARY) if fine and top > 1.6 and x > 1.0 else None
            if pair == 0:
                p.wheel(leg, x, r, 0, r, w, 18 if fine else 9)
                p.pipe(leg, (x - 0.16, r, 0), (x - 0.16 if s.high_wing else x - 0.1, r + 0.25, 0), 0.05)
                p.pipe(leg, (x - 0.12, r + 0.1, 0), ((s.body[0] / 2 - 0.05) if s.high_wing or s.id in ("be58",) else x - 0.05, top, -0.05), 0.06 if fine else 0.07)
            elif x < 1e-6:
                p.wheel(leg, pair, r, 0, r, w, 18 if fine else 9)
                p.pipe(leg, (0, r, 0), (0, top, 0.1), 0.17)
                p.pipe(leg, (0, r, 0), (pair, r, 0), 0.08)
            else:
                p.main_gear(leg, x, top, r, w, axles, pair, step or 1, fine, door=door, lean=-0.3 if s.t_tail and s.high_wing else 0.0)
            for pp, nn, cc, gg, uv, ii in zip(leg.p, leg.n, leg.c, leg.g, leg.uv, leg.i):
                b.p.append(pp + np.array([0, 0, z, 0]))
                b.n.append(nn)
                b.c.append(cc)
                gg = gg.copy()
                gg[:, 3] = b.piece
                b.g.append(gg)
                b.uv.append(uv)
                b.i.append(ii + b.count)
            b.count += leg.count
        b.piece = p.NOSE_GEAR
        r, w, pair, top = s.nose_wheel
        p.nose_gear(b, -s.base, top, r, w, pair, fine, doors=(1.05 * r / 0.47, 0.62 * r / 0.47, self.skin) if fine and top > 1.4 else None, lamps=r > 0.25)
        b.piece = p.STILL

    # Glass and letters -----------------------------------------------------------
    def pane(self, d, up):
        """A corner of a cockpit pane by its distance from the nose and its height above the axis; no height: on the crown."""
        half, top, low, _ = self.tube.size(d)
        y = top if up is None else self.s.body[2] + up
        phi = np.arccos(np.clip((y - (top + low) / 2) / (top - (top + low) / 2), -1, 1)) if up is not None else 0.045 / max(half, 0.3)
        big = self.tube.at(np.full(181, self.tube.wide), np.linspace(0, np.pi, 181))
        arc = np.r_[0, np.cumsum(np.linalg.norm(np.diff(big, axis=0), axis=1))]
        f = lambda a: np.interp(a, np.linspace(0, np.pi, 181), arc)
        return (-d, f(np.pi / 2) - f(phi))

    def chart(self, share, deg):
        """A point given as share of the nose length and degrees from the crown, on the chart of the right side.

        Bodies with an outline of their own give the distance from the nose and the height above the ground instead.
        """
        phi = np.radians(deg)
        if self.s.outline:
            phi, share = self.tube.height_to_angle(deg, share) if deg else 0.0, share / self.s.nose_long
        big = self.tube.at(np.full(181, self.tube.wide), np.linspace(0, np.pi, 181))
        arc = np.r_[0, np.cumsum(np.linalg.norm(np.diff(big, axis=0), axis=1))]
        f = lambda a: np.interp(a, np.linspace(0, np.pi, 181), arc)
        return (-share * self.s.nose_long, f(np.pi / 2) - f(phi))

    def glass(self):
        measured = PANES.get(self.s.nose)
        for pane in measured or self.s.screen:
            g = shapely.Polygon([(self.pane if measured else self.chart)(a, d) for a, d in pane])
            r = 0.06 if self.fine else 0
            shape = g.buffer(-r).buffer(r, quad_segs=2) if r else g
            if self.fine:
                self.sheet.lay(self.half, g.buffer(0.045, join_style="mitre"), lift=0.006, color=(150, 153, 158), mat=METAL)
            self.sheet.lay(self.half, shape, lift=0.012 if self.fine else 0.025, color=(26, 30, 34), mat=GLASS, light=0.0015)

    def word(self, sheet, name, x, y, cap, base, lift, cut=None):
        """Writes on a skin; (x, y) is the left end of the baseline on its chart, reading from left to right.

        The letters come from the shared field: this lays a patch of skin on which the renderer draws them.
        """
        per = words.TEXTS[name][3] / cap
        width = words.measure(name) * cap
        m = 0.12 * cap
        patch = shapely.box(x - m, y - (0.32 if name == "express" else 0.10) * cap, x + width + m, y + cap * 1.13)
        chart = lambda c: (c - [x, y]) * per + 256
        kw = dict(color=self.skin, mat=WORD, prog=words.ORDER.index(name), part=base, chart=chart)
        if cut is not None:
            self.odd.piece = p.CARGO_DOOR
            sheet.lay(self.odd, patch.intersection(cut), lift=lift + 0.009, **kw)
            self.odd.piece = p.STILL
            patch = patch.difference(cut)
        sheet.lay(self.odd, patch, lift=lift, **kw)
        return width

    def letters(self):
        s = self.s
        left = self.sheet.mirrored()
        cut = self.cargo_door(left) if s.cargo else None
        lift = 0.012 if self.fine else 0.03
        if s.title:
            # Where the word begins behind the nose: on the left side, and its end on the right side.
            at, cap, low, small, right = s.title
            width = words.measure("fedex") * cap
            for sheet, x in ((left, at), (self.sheet, -right - width)):
                mine = cut if sheet is left else None
                self.word(sheet, "fedex", x, low, cap, BODY, lift, mine)
                if small and self.fine:
                    c = small * cap
                    self.word(sheet, "express", x + width * 1.02 - words.measure("express") * c, low - 0.14 * cap - c, c, BODY, lift + 0.002, mine)
        elif s.livery in ("airline", "cargo", "grey") and self.fine and s.windows or s.id in ("b744", "c17"):
            # Room for the name of the airline above the windows; the livery says which.
            at, low, cap = s.name_at or (s.windows[0] + 1.2, s.windows[2] + 0.62, 0.17 * s.body[1])
            long = 7.6 * cap
            for sheet, x in ((left, at), (self.sheet, -at - long)):
                per = 44 / cap
                patch = shapely.box(x - 0.1, low - 0.36 * cap, x + long, low + 1.15 * cap)
                sheet.lay(self.odd, patch, lift=lift, color=self.skin, mat=WORD, prog=255, part=BODY, chart=lambda c, x=x: (c - [x, low]) * per + 256)
        if s.fin_title:
            y, cap = s.fin_title
            width = words.measure("fedex") * cap
            # The chart of the fin is (height, distance): turn it so that letters stand upright.
            P, N = self.fin_sheet.P, self.fin_sheet.N
            row = np.interp(y + cap / 2, P[:, 0, 1], np.arange(len(P)))
            i = int(row)
            le = P[i, 0, 2] + (P[min(i + 1, len(P) - 1), 0, 2] - P[i, 0, 2]) * (row - i)
            te = P[i, -1, 2] + (P[min(i + 1, len(P) - 1), -1, 2] - P[i, -1, 2]) * (row - i)
            mid = le + (te - le) * 0.5
            right = Sheet(P, N, np.stack([-P[..., 2], P[..., 1]], -1), self.fin_sheet.flip)
            for sheet, x in ((right, -mid - width / 2), (right.mirrored(), mid - width / 2)):
                self.word(sheet, "fedex", x, y, cap, REAR, lift)

    def cargo_door(self, left):
        """The main deck door on the left side: a lit hold behind it and a panel that swings up about its upper edge."""
        a, c, low, high = self.s.cargo
        rect = shapely.box(a, low, c, high).buffer(-0.18).buffer(0.18, quad_segs=3)
        left.lay(self.odd, rect.buffer(-0.02), lift=0.008 if self.fine else 0.018, color=(215, 214, 205), mat=HOLD, chart=lambda c: c - [a, low])
        self.odd.piece = p.CARGO_DOOR
        panel = rect.buffer(-0.02)
        left.lay(self.odd, panel, lift=0.016 if self.fine else 0.03, color=(round((c - a) * 20), round((high - low) * 20), 18), mat=DOOR, part=BODY, chart=lambda q: q - [a - 1, low - 1])
        # Its inner side, seen when it is open.
        inner = Sheet(left.P + left.N * (0.011 if self.fine else 0.024), -left.N, left.C, not left.flip)
        inner.lay(self.odd, panel, lift=0.0, color=(196, 200, 188), mat=PAINT)
        self.odd.piece = p.STILL
        return panel

    # Details ---------------------------------------------------------------------
    def details(self):
        s, b, t = self.s, self.half, self.tube
        g = s.gear
        # Doors on both sides (0), right only (1), left only (2): a patch on which the renderer draws the gap.
        left = self.sheet.mirrored()
        for a, c, low, high, where in s.doors:
            m = 0.05
            size = (round((c - a) * 20), round((high - low) * 20), 16 if where != 1 else 12)
            for sheet, x, there in ((self.sheet, -c, where in (0, 1)), (left, a, where in (0, 2))):
                if there:
                    sheet.lay(self.odd, shapely.box(x - m, low - m, x + c - a + m, high + m), lift=0.006, color=size, mat=DOOR, part=BODY, chart=lambda q, x=x: q - [x - 1, low - 1])
        top = lambda d: float(t.size(d)[1])
        low = lambda d: float(t.size(d)[2])
        size = min(1.0, s.body[0] / 4)
        k = 0.35 + 0.65 * size
        # Beacons on the crown and under the belly, blade aerials.
        for d, y, sign in ((g * 0.92, top(g * 0.92), 1), (g * 0.86, (low(g * 0.86) if not s.fairing else low(g * 0.86) - 0.16), -1)):
            p.spin(b, [(0.0, -0.13 * k), (0.09 * k, -0.1 * k), (0.12 * k, 0.0), (0.09 * k, 0.1 * k), (0.0, 0.13 * k)], (0, y + sign * 0.03, d - g), 6, arc=(0, np.pi), color=(190, 30, 24), mat=GLASS)
        for d, sign in ((s.nose_long * 1.5, 1), (g * 1.12, 1), (s.nose_long * 1.35, -1), (g * 0.62, -1)):
            y = top(d) if sign > 0 else low(d)
            h = 0.42 * size
            b.add([(0.02, y - sign * 0.03, d - g - 0.2 * size), (0.02, y - sign * 0.03, d - g + 0.2 * size), (0.012, y + sign * h, d - g + 0.24 * size), (0.012, y + sign * h, d - g + 0.08 * size)],
                  np.tile([1.0, 0, 0], (4, 1)), [(0, 3, 2), (0, 2, 1)] if sign > 0 else [(0, 1, 2), (0, 2, 3)], color=(232, 233, 235), mat=PAINT)
        # Lamps: position lights in the wing tips, landing lamps in the wing root.
        side, le, te, y = s.wing[-1][:4]
        p.lens(b, (side - 0.06, y + 0.02, le + (te - le) * 0.16 - g), 0.07 * size + 0.03, (30, 170, 90))
        if s.engines and not s.high_wing:
            x, le1, _, y1 = s.wing[1][:4]
            p.spin(b, [(0.0, -0.05), (0.13, -0.04), (0.14, 0.02)], (x + 0.55, y1 + 0.07, le1 + 0.42 - g), 10, color=(240, 242, 244), mat=LAMP)


def build(spec, lod):
    return Airframe(spec, lod).build()
