"""Traffic signals, stop signs and street names: where their posts stand and what hangs on them.

No survey lists the posts. They are put where American practice puts them (MUTCD, part 4): an arm beyond the junction on
the right with a light over every lane and never fewer than two, lights for walkers at both ends of a crosswalk, a stop
sign to the right of the stop bar. Every post stands behind the kerb that the app draws and clear of walls. Downtown they
are dark green, as in photographs of Beale Street at Second and at B.B. King; elsewhere galvanised.

Which light burns when is worked out in the browser from the phases that come with the file, so that lamps and traffic
always agree.
"""
import functools
import pickle

import numpy as np
import shapely
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import distance_transform_edt

from common import GAUGE_ZERO, OUT, RAW

from . import earthworks, graph, source
from .control import rank
from .planar import CBD

MAST, ARM, PEDESTAL, HEAD, PERSON, STOP, NAME, ONEWAY = range(8)  # a stop sign comes with its post and up to two names
ARROW, ALL, PALE = 1, 2, 4  # flags: a green arrow to the left, all directions stop, galvanised instead of green
ARM_UP, HEAD_UP = 5.95, 5.35  # metres above the walk: the arm, and the middle of a light that hangs from it
LONGEST = 15.0
SHORT = {"Street": "St", "Avenue": "Ave", "Boulevard": "Blvd", "Road": "Rd", "Drive": "Dr", "Parkway": "Pkwy", "Place": "Pl", "Court": "Ct", "Lane": "Ln", "Highway": "Hwy", "Circle": "Cir",
         "Extended": "Ext", "Junior": "Jr", "Doctor": "Dr", "North": "N", "South": "S", "East": "E", "West": "W", "2nd": "Second", "3rd": "Third", "4th": "Fourth"}


def spoken(name):
    """A street name as it stands on a sign."""
    w = [SHORT.get(x, x) for x in name.replace("’", "'").split()]
    if len(w) > 2 and w[0] in "NSEW" and w[1] != "Pkwy":
        w = w[1:]  # North and South Parkway are streets of their own, North and South Main are not
    return " ".join(w)


def gather(E, control, L, lamps, group, people, pose):
    """What the network knows of every approach that is held back, and of the crosswalks with a light. Kept for `build`."""
    lanes, nodes, rows = {}, {}, []
    for l in L:
        if l["kind"] == 0:
            lanes.setdefault((l["edge"], l["end"]), []).append(l)
    for n, g in control.group.items():
        nodes.setdefault(g, []).append(n)
    pocket = {(k, p[0] // 2) for k, s in enumerate(lamps) for p in s["phases"] if p[0] % 2}
    held = {}
    for (i, end), k in control.ends.items():
        if k in ("signal", "stop") and (i, end) in lanes:
            held.setdefault(control.group[control.junction(i, end)], []).append((i, end, k))
    for g, arms in held.items():
        around = [(j, m) for n in nodes[g] for j, m in control.nodes.get(n, ()) if j in E]
        open_ = [1 for j, m in around if rank(E[j]) >= 2 and (j, m) in lanes and not control.ends.get((j, m))]
        for i, end, k in arms:
            e = E[i]
            own = e["tags"].get("name") or ""
            lamp, axis = group.get((i, end), (-1, 0))
            at = []
            for l in lanes[(i, end)]:
                p, u = pose(E, l, True)
                left = bool(l["links"]) and all(t == 1 for _, t in l["links"]) and (lamp, axis) in pocket
                at.append((*p, *u, l["width"], left))
            at = np.array(at, float)
            u = at[:, 2:4].mean(0)
            u /= np.hypot(*u)
            cross = {}
            for j, m in around:
                n = E[j]["tags"].get("name") or ""
                away = graph.leaving(E[j], m, 25.0)
                if n and n != own and abs(away @ u) < 0.8:
                    cross.setdefault(n, []).append((rank(E[j]), away if m == 0 else -away, bool(E[j]["oneway"])))
            name = max(cross, key=lambda n: max(r for r, *_ in cross[n]), default="")
            side = 0
            if name and all(o for *_, o in cross[name]):
                v = np.mean([v for _, v, _ in cross[name]], 0) @ np.array([u[1], -u[0]])
                side = 1 if v > 0.5 else -1 if v < -0.5 else 0
            rows.append(dict(node=g, kind=k, lamp=lamp, axis=axis, u=u, lanes=at, own=own, cross=name, side=side, rank=rank(e), every=not open_ and len(arms) > 2))
    walks = [(l["p"][0], l["p"][-1], l["signal"] - 1, l["axis"]) for l in people or () if l.get("signal")]
    (source.WORK / "signs.pkl").write_bytes(pickle.dumps(dict(rows=rows, walks=walks, lamps=lamps), protocol=4))


class Ground:
    """Finds places where a post can stand."""

    def __init__(self):
        from lamp_places import Kerbs

        self.kerbs = Kerbs()
        house = [shapely.make_valid(x[3]) for x in source.buildings(source.CORE) if x[1] != "gone"]
        self.walls = shapely.STRtree(np.array(house, dtype=object))
        fix = functools.partial(earthworks.renew, zero=GAUGE_ZERO)
        self.fine, self.coarse = (source.Raster(f"ground/{f}.tif", keep=40, fix=fix) for f in ("r0_1m", "r1_4m"))
        self.posts = np.zeros((0, 2))

    def height(self, q):
        z = self.fine(q[:, 0], q[:, 1])
        return np.where(np.isfinite(z), z, self.coarse(q[:, 0], q[:, 1])) - GAUGE_ZERO

    def driven(self, q):
        return self.kerbs.distance(np.atleast_2d(q), 6.0)[0]

    def fits(self, q, kerb=0.55, wall=0.35, post=1.2):
        """Which of these places are free."""
        q = np.atleast_2d(q)
        ok = self.driven(q) >= kerb
        if len(self.posts):
            ok &= np.hypot(*(q[:, None] - self.posts[None]).transpose(2, 0, 1)).min(1) > post
        if ok.any():
            hit = self.walls.query(shapely.points(q), predicate="dwithin", distance=wall)[0]
            ok[hit] = False
        return ok

    def stand(self, q):
        self.posts = np.vstack([self.posts, q])
        return q

    def beyond(self, b, u, x):
        """The corner on the right beyond the crossing street, seen from the point b of the stop bar; x metres to the right of it the lanes end."""
        r = np.array([u[1], -u[0]])
        t = np.arange(0.0, 62.0, 0.5)
        for side in (1.1, 2.0, 3.2, 4.6, 6.2, 8.0):
            q = b + r * (x + side) + u * t[:, None]
            on = self.driven(q) < 0.05
            run = np.flatnonzero(on)
            run = run[t[run] < 40]
            if len(run) < 8:
                continue
            free = np.flatnonzero(self.fits(q) & (np.arange(len(t)) > run[0] + 7))
            if len(free):
                return q[free[0]]
        q = b + r * (x + np.array([1.0, 1.5, 2.2, 3.0, 4.0, 5.0]))[:, None] + u * 5.0  # a crosswalk in the middle of a block
        ok = np.flatnonzero(self.fits(q))
        return q[ok[0]] if len(ok) else None


def build():
    known = pickle.loads((source.WORK / "signs.pkl").read_bytes())
    G = Ground()
    names, things = {"": 0}, []
    turn = lambda v: float(np.arctan2(v[1], v[0]) % (2 * np.pi))

    def put(kind, q, up, face, a=0, b=0, c=0):
        things.append((kind, q[0], q[1], up, turn(face), a, b, c))

    say = lambda s: names.setdefault(spoken(s), len(names))
    corners, lost = {}, 0
    rows = sorted(known["rows"], key=lambda d: (-d["rank"], d["node"]))
    for d in rows:
        u, at = d["u"], d["lanes"]
        r = np.array([u[1], -u[0]])
        b = at[:, :2].mean(0)
        o = (at[:, :2] - b) @ r
        x = float((o + at[:, 4] / 2).max())
        down = bool(shapely.contains_xy(CBD, *b))
        pale = 0 if down else PALE
        if d["kind"] == "stop":
            s = np.array([0.9, 1.3, 1.8, 2.4, 3.2, 4.2])
            q = np.vstack([b + r * (x + s)[:, None] - u * back for back in (0.0, 1.0, 2.5)])
            ok = np.flatnonzero(G.fits(q, 0.4, 0.3))
            if not len(ok):
                lost += 1
                continue
            q = G.stand(q[ok[0]])
            z = float(G.height(q[None])[0])
            named = d["cross"] and d["own"] and d["node"] not in corners  # one post at every junction carries the names
            if named:
                corners[d["node"]] = [q]
            put(STOP, q, z, -u, say(d["cross"]) if named else 0, pale | (ALL if d["every"] else 0), say(d["own"]) if named else 0)
            continue
        q = G.beyond(b, u, x)
        if q is None:
            lost += 1
            continue
        G.stand(q)
        corners.setdefault(("signal", d["lamp"]), []).append(q)
        z = float(G.height(q[None])[0])
        X = float((q - b) @ r)
        order = np.argsort(-o)  # from the right
        spots = [(float(o[k]), bool(at[k, 5])) for k in order]
        if len(spots) == 1:  # never a single light
            spots = [(min(spots[0][0] + 2.5, X - 0.9), False), spots[0]]
        spots = [(max(s, X - LONGEST + 0.4 + 0.9 * k), a) for k, (s, a) in enumerate(reversed(spots[-5:]))]
        far = min(s for s, _ in spots)
        long = max(X - far + 0.35, 2.0)
        put(MAST, q, z, -r, 0, pale)
        put(ARM, q, z + ARM_UP, -r, round(long * 10), pale)
        foot = q - r * X  # the arm above the middle of the lanes
        for s, a in spots:
            put(HEAD, foot + r * s, z + HEAD_UP, -u, d["lamp"] + 1, d["axis"] | (ARROW if a else 0) << 4)
        if d["cross"] and X - max(s for s, _ in spots) > 1.9 or d["cross"] and long > 5:
            put(NAME, q - r * 1.35, z + ARM_UP - 0.42, -u, say(d["cross"]))
        if d["side"] and len(spots) > 1 and abs(spots[0][0] - spots[1][0]) > 2.0:
            put(ONEWAY, foot + r * (spots[0][0] + spots[1][0]) / 2, z + ARM_UP - 0.02, -u, 0, 1 if d["side"] > 0 else 0)
    # lights for walkers: on the masts where one is near, else on low posts at the corners
    for p, q, lamp, axis in known["walks"]:
        for a, b in ((p, q), (q, p)):
            v = (a - b) / max(np.hypot(*(a - b)), 1e-6)
            w = np.array([v[1], -v[0]])
            here = corners.setdefault(("signal", lamp), [])
            spot = min(here, key=lambda c: np.hypot(*(c - a)), default=None)
            if spot is None or np.hypot(*(spot - a)) > 4.6:
                c = np.vstack([a + v * f + w * g for f in (0.9, 1.6, 0.3, 2.4) for g in (1.9, -1.9, 2.8, -2.8, 0.9, -0.9)])
                ok = np.flatnonzero(G.fits(c, 0.45, 0.3, 1.0))
                if not len(ok):
                    lost += 1
                    continue
                spot = G.stand(c[ok[0]])
                here.append(spot)
                put(PEDESTAL, spot, float(G.height(spot[None])[0]), v, 0, 0 if shapely.contains_xy(CBD, *spot) else PALE)
            put(PERSON, spot - v * 0.27, float(G.height(spot[None])[0]) + 2.62, -v, lamp + 1, axis)
    # a second light at eye level on the far left corner, where a post stands there already
    for d in rows:
        if d["kind"] != "signal" or d["rank"] < 4 or not shapely.contains_xy(CBD, *d["lanes"][0, :2]):
            continue
        u = d["u"]
        r = np.array([u[1], -u[0]])
        b = d["lanes"][:, :2].mean(0)
        x = float((((d["lanes"][:, :2] - b) @ r) - d["lanes"][:, 4] / 2).min())
        for c in corners.get(("signal", d["lamp"]), []):
            s, t = float((c - b) @ r), float((c - b) @ u)
            if x - 9 < s < x and 7 < t < 45:
                put(HEAD, c - u * 0.3, float(G.height(c[None])[0]) + 3.72, -u, d["lamp"] + 1, d["axis"])
                break
    from .network import Table, timing

    A = np.array(things)
    cell = np.floor(A[:, 1:3] / 160.0)
    A = A[np.lexsort((A[:, 0], cell[:, 0], cell[:, 1]))]
    T = Table(b"MNT1", note="Signals, stop signs and street names. Written by pipeline/roads/signs.py, read by src/world/roads/Signs.ts.", names=list(names), letters=GLYPHS, advance=widths())
    T.add("thing.kind", A[:, 0])
    T.add("thing.x", A[:, 1], 0.02, True)
    T.add("thing.y", A[:, 2], 0.02, True)
    T.add("thing.h", A[:, 3], 0.02, True)
    T.add("thing.turn", A[:, 4], 0.001, True)
    T.add("thing.a", A[:, 5], 1.0, True)
    T.add("thing.b", A[:, 6])
    T.add("thing.c", A[:, 7], 1.0, True)
    timing(T, known["lamps"])
    T.write(OUT / "roads" / "signs.bin")
    sheet(OUT / "roads" / "letters.png")
    words = ("masts", "arms", "pedestals", "lights", "lights for walkers", "stop signs", "names over the street", "one way signs")
    print(", ".join(f"{int((A[:, 0] == k).sum())} {w}" for k, w in enumerate(words)), "with", len(names) - 1, "street names,", lost, "without a place", flush=True)
    return A, names


# The sheet of letters and symbols -------------------------------------------------------------------------------------

GLYPHS = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789.&'-/"
CELL, ACROSS, DOWN, BIG = 32, 16, 8, 4  # pixels of a cell, cells across and down, times that it is drawn larger first
SPREAD = 4.0  # pixels between the middle and the end of the grey scale


def face(size):
    """Overpass, an OFL typeface drawn after the alphabet of American highway signs."""
    return ImageFont.truetype(str(RAW / "fonts/overpass/Overpass-Bold.ttf"), int(size))


def widths():
    """Advance of every letter as a share of its cell."""
    f = face(CELL * BIG * 0.92)
    return [round(f.getlength(c) / (CELL * BIG), 3) for c in GLYPHS]


def sheet(path):
    """Distance fields: a cell for every letter, and in the two rows at the bottom symbols of two by two cells: the ring and
    the word of a stop sign, ONE WAY to the right and to the left, a raised hand, a walker, an arrow to the left, ALL WAY."""
    n = CELL * BIG
    img = Image.new("L", (ACROSS * n, DOWN * n), 0)
    draw = ImageDraw.Draw(img)
    for k, c in enumerate(GLYPHS):
        draw.text(((k % ACROSS) * n + n / 2, (k // ACROSS) * n + n * 0.78), c, fill=255, font=face(n * 0.92), anchor="ms")

    def words(text, x, y, wide, high, ink):
        """Text squeezed into a box around a point; signs wider than high stretch it back."""
        t = Image.new("L", (12 * n, 3 * n), 0)
        ImageDraw.Draw(t).text((6 * n, 1.5 * n), text, fill=255, font=face(high / 0.7), anchor="mm")
        t = t.crop(t.getbbox()).resize((int(wide), int(high)), Image.LANCZOS)
        img.paste(ink, (int(x - wide / 2), int(y - high / 2)), t)

    at = lambda k: lambda px, py: (((2 * k) + 2 * px) * n, (6 + 2 * py) * n)  # shares of the k-th symbol
    f = at(0)
    ring = lambda q: [f(0.5 + q / 2 / np.cos(np.pi / 8) * np.cos((k + 0.5) * np.pi / 4), 0.5 + q / 2 / np.cos(np.pi / 8) * np.sin((k + 0.5) * np.pi / 4)) for k in range(8)]
    draw.polygon(ring(0.97), fill=255)
    draw.polygon(ring(0.915), fill=0)
    words("STOP", *f(0.5, 0.5), 1.50 * n, 0.66 * n, 255)
    for k, way in ((1, 1), (2, -1)):
        f = at(k)
        g = lambda px, py: f(0.5 + way * (px - 0.5), py)
        draw.polygon([g(0.03, 0.29), g(0.73, 0.29), g(0.73, 0.10), g(0.97, 0.5), g(0.73, 0.90), g(0.73, 0.71), g(0.03, 0.71)], fill=255)
        words("ONE WAY", *g(0.42, 0.5), 1.34 * n, 0.56 * n, 0)
    f = at(3)
    draw.rounded_rectangle([*f(0.30, 0.46), *f(0.72, 0.86)], n * 0.18, fill=255)
    for px, top in ((0.300, 0.22), (0.412, 0.13), (0.524, 0.13), (0.636, 0.20)):
        draw.rounded_rectangle([*f(px, top), *f(px + 0.086, 0.62)], n * 0.08, fill=255)
    draw.line([f(0.20, 0.50), f(0.36, 0.72)], fill=255, width=int(n * 0.19))
    draw.ellipse([*f(0.155, 0.455), *f(0.245, 0.545)], fill=255)
    f = at(4)
    draw.ellipse([*f(0.46, 0.08), *f(0.60, 0.22)], fill=255)
    for line, w in (([(0.50, 0.27), (0.46, 0.55)], 0.30), ([(0.46, 0.55), (0.58, 0.72), (0.60, 0.92)], 0.17), ([(0.45, 0.55), (0.40, 0.74), (0.27, 0.91)], 0.17), ([(0.50, 0.29), (0.62, 0.44), (0.73, 0.48)], 0.12), ([(0.48, 0.29), (0.34, 0.38), (0.30, 0.53)], 0.12)):
        pts = [f(*q) for q in line]
        draw.line(pts, fill=255, width=int(n * w), joint="curve")
        for q in pts:
            e = n * w / 2
            draw.ellipse([q[0] - e, q[1] - e, q[0] + e, q[1] + e], fill=255)
    f = at(5)
    draw.polygon([f(0.10, 0.5), f(0.46, 0.16), f(0.58, 0.28), f(0.44, 0.42), f(0.90, 0.42), f(0.90, 0.58), f(0.44, 0.58), f(0.58, 0.72), f(0.46, 0.84)], fill=255)
    words("ALL WAY", *at(6)(0.5, 0.5), 1.70 * n, 1.24 * n, 255)
    m = np.asarray(img) > 127
    d = (distance_transform_edt(m) - distance_transform_edt(~m)) / BIG
    d = d.reshape(DOWN * CELL, BIG, ACROSS * CELL, BIG).mean((1, 3))
    v = np.clip(np.round(127.5 + d / SPREAD * 127.5), 0, 255).astype(np.uint8)
    Image.fromarray(v).save(path, optimize=True)
    print(f"{path.name}: {path.stat().st_size} bytes", flush=True)
