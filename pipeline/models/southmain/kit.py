"""Parts of an old shopping street, on top of the elevations in core/kit.py: storefronts, parapets, hoods, signs, tanks.

As there, a Face is one side of a house: s metres from its left end, h metres up, `out` metres in front of the wall.
A front is built at two scales. What gives it its rhythm goes into the main mesh, what one only meets on the pavement
(sills, brackets, door handles, the teeth of a stone surround) into the fine one.
"""
import functools

import numpy as np
import shapely
import shapely.affinity

from core import kit as core
from core.kit import (  # noqa: F401
    BRICK, CHURCH, CIVIC, CLADDING, CONCRETE, CORRUGATED, DARK, FLATS, GLASS, HOTEL, HOUSE, LAMP, LATTICE, MATTE, METAL, OFFICE, PAINT, PARKING, PLANTING,
    SHOP, STONE, UP, WAREHOUSE, WITH_LAMPS, WITH_POWER, WOOD, Frame, MeshBuilder, Stamp, arch_shape, arches, blade, brick, ccw, cladding, column, concrete,
    cone, crest, decks, equipment, flag, flatten, gable, grow, hip, house, ladder, lantern, letters, lettering, lid, look_of, mast, matte, merlons, metal, ngon, offset,
    painted, paint, prism, quads, railing, roof, rosette, run, slopes, stairs, stone, sweep, tent, tone, turned, up, urn, walls, wood)
from mesh_format import ALWAYS, LIGHTBOX, MIRROR, ONE_ROOM, POOL, SCREEN, SHOW  # noqa: F401

box = shapely.box
poly = shapely.Polygon
BLACK, WHITE, IRON = paint(34, 35, 36), paint(214, 211, 203), paint(40, 42, 44)
RED, BROWN, BUFF, PALE = brick(134, 74, 58), brick(112, 72, 58), brick(182, 154, 116), stone(204, 197, 182)
NIGHT = (24, 27, 29)  # unlit shop glass
F32 = np.float32
WARM = 10  # program of walls and ceilings in the light of warm lamps, see `on` in solid.frag.glsl
# Kitchens, bars and halls that are still open when the shops beside them leave one lamp on: the ids of their plots.
LATE = frozenset("""orpheum amelia arcaderow m299 m303 m327 m345 m363 m396 m410 m495 m531 m314 m520 m522 m618 g78 g106 slider_inn vance115 wiseacre bbq
    guss vault m516 central_station arrive caption_hyatt hyatt_centric powerhouse_cinema old_dominick""".split())
# What one sees behind the panes; a store with goods in the window where nothing is said. "cafe": a bar with half curtains.
ROOM = (
    dict.fromkeys("m511 m515 m346 m414 m416".split(), "clothes")
    | dict.fromkeys("m327 m314 m522 m520 g78 vault".split(), "cafe")
    | dict.fromkeys("""amelia m299 m303 m345 m363 m385 m396 m410 m495 m505 m492 m531 g106 g124 slider_inn vance115 wiseacre bbq guss arcaderow
        caption_hyatt arrive old_dominick central_station""".split(), "bar")
    | dict.fromkeys("""orpheum halloran m263 m311 m322 m371 m372 m387 m390 m413 m421 m431 m498 m500 m506 m508 m516 m518 m530 m574 m580 h115 g153 ambassador
        hyatt_centric mobility_center chisca powerhouse_cinema candy_factory""".split(), "hall")
)
CROWDS = {"orpheum", "powerhouse_cinema", "halloran"}  # halls where people stand about before the show
SEEDS = (0.89, 0.07)  # of the hundred, the two that offer every kind of room towards nearly all sides
PAINTS = dict(bar=(0.22, 0.59, 0.38), hall=(0.80,))  # seeds that give a long room red, ochre, green or cream walls


def rect(u0, v0, u1, v1):
    return np.array([(u0, v0), (u1, v0), (u1, v1), (u0, v1)], float)


def near(x, step=1.6):
    """The next size in a row that grows by `step`."""
    return round(0.4 * step ** round(np.log(max(x, 0.2) / 0.4) / np.log(step)), 3)


def snap(c):
    """The next of a few frame colours: grey steps of 24, tints in steps of 12, so that a warm white stays one."""
    c = np.asarray(c, float)
    grey = float(c @ (0.3, 0.59, 0.11))
    return tuple(int(v) for v in np.clip(round(grey / 24) * 24 + np.round((c - grey) / 12) * 12, 0, 255))


def fract(x):
    return x - np.floor(x)


def hash32(x, y):
    """hash32 of mad_common.glsl in the same single precision: it tears apart what differs in the seventh digit."""
    x, y = np.asarray(x, F32), np.asarray(y, F32)
    a, b, c = fract(x * F32(0.1031)), fract(y * F32(0.1030)), fract(x * F32(0.0973))
    d = a * (b + F32(33.33)) + b * (a + F32(33.33)) + c * (c + F32(33.33))
    a, b, c = a + d, b + d, c + d
    return fract((a + b) * c), fract((a + c) * b), fract((b + c) * a)


def hash13(x, y, z):
    """hash13 of mad_common.glsl."""
    a, b, c = (fract(np.asarray(q, F32) * F32(0.1031)) for q in (x, y, z))
    d = a * (c + F32(31.32)) + b * (b + F32(31.32)) + c * (a + F32(31.32))
    return fract((a + d + (b + d)) * (c + d))


def mad(a, b, c, fused):
    """a * b + c as graphics cards do it: rounded once or twice."""
    a, b, c = np.asarray(a, F32), F32(b), np.asarray(c, F32)
    return np.asarray(a.astype(float) * float(b) + c, F32) if fused else a * b + c


@functools.lru_cache(None)
def steps(bay):
    """Numbers of cells a pattern may be moved by: whole steps of the 1/32 m in which a file stores its uv."""
    k = np.arange(1, max(2, int(1500 / bay)))
    off = np.abs(k * bay * 32 - np.round(k * bay * 32))
    good = k[off < 0.07]
    return good if len(good) > 12 else k[np.argsort(off)[:40]]


@functools.lru_cache(None)
def units(seed, nx, nz, room, hours, sign):
    """Numbers under which the renderer gives a shop the wanted room and hours: it draws both by chance from the number.

    A shop is one room behind two or three panes, see `glaze` in mad_facade.glsl and `litShare` in mad_occupancy.glsl. hours:
    "late" open into the night, "evening" until half past ten, "shut" one lamp left on at the back. sign: whether a small neon
    sign in it says that it is open.
    """
    u, good = np.arange(1, 240), True
    lo, hi = dict(bar=(0.14, 0.34), store=(0.34, 0.72), clothes=(0.72, 1.1), hall=(0.14, 1.1))[room]
    r0, r1 = dict(late=(0.0, 0.19) if room == "hall" else (0.30, 0.97), evening=(0.25, 0.62), shut=(0.80, 1.0))[hours]
    for fused in (False, True):
        shown = hash32(fract(mad(u, 0.377, seed, fused)) * F32(61.7), 3.0)[0]
        trade = hash32(mad(u, 7.7, 3.0, fused), mad(seed, 173.0, nx * 5 + nz * 11, fused))
        r = hash13(mad(u, 1.7, 0.5, fused), 9.0, F32(seed) * F32(311.0))
        good &= (lo + 0.012 < shown) & (shown < hi - 0.012) & (r0 < r) & (r < r1)
        good &= trade[1] > 0.46 if sign else trade[1] < 0.44
        good &= trade[0] > 0.46 if room == "hall" else trade[0] < 0.44 if hours != "late" else True
    return u[good].tolist()


@functools.lru_cache(None)
def steady(bay, nx, nz, late):
    """Cells of a plain pane, a transom over a shop, that are lit while the shop is, and evenly."""
    k, good = np.arange(1, int(1500 / bay)), True
    for fused in (False, True):
        level = 0.35 + 1.15 * hash32(mad(k, 7.13, F32(0.37) * F32(91.7), fused), nx * 3 + nz * 7)[0] ** 2
        r = hash13(mad(k, 1.7, 0.5, fused), 0.5, F32(0.37) * F32(311.0))
        good &= (0.6 < level) & (level < 1.0) & ((r < 0.085) if late else (0.12 < r) & (r < 0.55))
    return k[good].tolist() or [1]


def facing(f):
    """The direction of a wall in town as whole numbers, the way the renderer mixes it into its chances: after a file has rounded it."""
    away = f.b.frame.u * f.o[0] + f.b.frame.v * f.o[1]
    x, z = np.round(np.array((away[0], -away[1])) / np.abs(away).sum() * 127) / 127
    y = 1 - abs(x) - abs(z)
    x, z = x + min(y, 0) * (1 if x >= 0 else -1), z + min(y, 0) * (1 if z >= 0 else -1)
    k = 4 / np.sqrt(x * x + y * y + z * z)
    return int(np.floor(x * k)), int(np.floor(z * k))


def cell(f, bay, spot):
    """Which cell of its pattern a window gets, so that no two in a wall share blinds and lamps."""
    k = steps(bay)
    p = f.plan(spot[0])
    return int(k[int((abs(p[0]) * 41.7 + abs(p[1]) * 73.3 + spot[1] * 17.9 + len(f.b.name) * 5.3) * 10) % len(k)])


def interior(f, bay, room, hours, n):
    """Use, seed and cell numbers of the next n panes of a shop, so that the renderer shows the wanted room behind them.

    Bars, halls and lobbies that are open are one long room each. All other shops are drawn by lot: panes from left to right
    look into one room, after every second or third begins another.
    """
    nx, nz = facing(f)
    name, own = f.b.name, sum(map(ord, f.b.name))
    seen = f.b.__dict__.setdefault("panes", {})
    k = seen.get((nx, nz), 0) + np.arange(n)
    seen[nx, nz] = int(k[-1]) + 1
    late, look = hours == "late", "bar" if room == "cafe" else room
    if room in PAINTS and hours != "shut":
        use = SHOP if room == "bar" else CIVIC if name in CROWDS else OFFICE
        return use + ONE_ROOM, PAINTS[room][own % len(PAINTS[room])], own % 40 + k
    together, sign = 2 if bay > 3.4 else 3, look != "hall" and own % 4 == 0
    for want in ((hours, sign), (hours, False), (hours, look != "hall"), ("evening", False)):
        for seed in SEEDS:
            found = np.array([u for u in units(seed, nx, nz, look, *want) if u * together * bay < 1900])  # a file has room for 2048 m
            if len(found):
                return SHOP if late and look != "hall" else OFFICE, seed, found[(k // together + own) % len(found)] * together + k % together
    raise ValueError(f"{name}: no {room} to be seen from {nx}, {nz}")


def eased(win):
    """Shop windows as they look beside neon signs: strong values keep their order without burning out."""
    if win.get("use") == SHOP and win.get("level", 0) > 0.004:
        return win | {"level": round(0.003 + 0.25 * win["level"], 4)}
    return win


class Face(core.Face):
    """A side of a house whose windows do not all begin with the same one."""

    def win(self, s0, s1, h0, h1, rows, cols, win, out=0.0, fine=False, **kw):
        win = eased(win)
        if win.get("shop"):
            win = win | {"use": win.get("use", OFFICE) + ONE_ROOM, "seed": PAINTS["hall"][0]}
        super().win(s0, s1, h0, h1, rows, cols, win, out=out, fine=fine, **kw)
        m = self.d if fine else self.b
        part = int(m.p[-1][0, 3])
        if part:
            bay = m.presets[part - 1][0]
            m.uv[-1] = m.uv[-1] + (cell(self, round(bay, 4), (s0, h0)) * bay, 0)
        return self

    def sub(self, s0, s1, out=0.0):
        return Face(self.b, self.d, self.plan(s0, out), self.plan(s1, out), self._low)


# Openings ------------------------------------------------------------------------------------------------------------
def luma(color):
    """Luminance of a colour, 0 to 1."""
    c = np.asarray(color, float) / 255
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4) @ (0.2126, 0.7152, 0.0722)


def lit(look, e, prog=WARM):
    """A surface under lamps. e: what a white wall would show there, kcd/m2, a number or a function of the points.

    `light` alone is what a surface sends out whatever its colour, so a brick wall would shine like a white one.
    """
    r = float(luma(look["color"]))
    return {**look, "light": (lambda x: e(x) * r) if callable(e) else e * r, "prog": prog}


def underside(b, ring, y, source, e=0.0011, reach=2.0, steps=(0.0, 0.8, 2.0, 4.0, 30.0), **look):
    """Ceiling over a pavement. source: plan of what lights it, a glass front or a row of lamps; from there the light fades within `reach` metres."""
    source, whole = source if hasattr(source, "geom_type") else poly(ccw(source)), poly(ccw(ring)).buffer(0)
    glow = lambda x: e * float(luma(look["color"])) * (0.12 + 0.88 * np.exp(-shapely.distance(shapely.points(x[:, 0], -x[:, 2]), source) / reach))
    for a, c in zip(steps, steps[1:]):
        band = whole.intersection(source.buffer(c, 4)).difference(source.buffer(a, 4) if a else source)
        for g in shapely.get_parts(band):
            if g.geom_type == "Polygon" and g.area > 1e-3:
                flatten(b, g, lambda q: np.stack([q[:, 0], np.full(len(q), y), -q[:, 1]], 1), -UP, True, light=glow, prog=WARM, **look)


def opened(f, holes, h0, h1, depth=0.2, out=0.0, s0=0.0, s1=None, reveal=None, sides="lrtb", fine=False, behind=None, **look):
    """Wall with square openings [(s0, s1, h0, h1)...] as few plain faces, and the inner sides of the openings.

    The faces meet at points where only one of them has a corner, which may leave a pixel open between them. A dark sheet
    `behind` the glass (metres behind the wall, 0 none) keeps the sky out of such cracks.
    """
    s1 = f.L if s1 is None else s1
    holes = [(max(a, s0), min(b, s1), max(c, h0), min(d, h1)) for a, b, c, d in holes]
    holes = [q for q in holes if q[1] - q[0] > 1e-3 and q[3] - q[2] > 1e-3]
    ys = sorted({h0, h1, *[q[2] for q in holes], *[q[3] for q in holes]})
    open_, rects = {}, []
    for y0, y1 in zip(ys, ys[1:]):
        cuts = sorted((a, b) for a, b, c, d in holes if c < (y0 + y1) / 2 < d)
        s, runs = s0, []
        for a, b in cuts:
            if a > s + 1e-3:
                runs.append((round(s, 4), round(a, 4)))
            s = max(s, b)
        if s < s1 - 1e-3:
            runs.append((round(s, 4), round(s1, 4)))
        for r in [r for r in open_ if r not in runs]:
            rects.append((*r, open_.pop(r), y0))
        for r in runs:
            open_.setdefault(r, y0)
    rects += [(*r, y, h1) for r, y in open_.items()]
    f.blocks(rects, out, faces="f", fine=fine, **look)
    behind = depth + 0.14 if behind is None and depth > 0 else behind
    if behind and holes and s1 - s0 > 0.4:
        f.wall(s0 + 0.02, s1 - 0.02, h0, h1, out - behind, fine=fine, color=(30, 28, 27), mat=MATTE, ao=0.3)
    if depth > 0:
        g = f if not out else f.sub(0, f.L, out)
        for a, b, c, d in holes:
            g.hollow(a, b, c, d, depth, sides if c > h0 + 1e-3 else sides.replace("b", ""), fine=fine, **(look | (reveal or {})))
    return f


def glass(f, s0, s1, h0, h1, out=0.0, cols=1, rows=1, frame=(46, 47, 48), tint=NIGHT, bar=0.06, fine=False, ao=1.0, plain=False, door=False, drop=0.0, **win):
    """Framed glass of cols x rows lights in front of one room. plain: a transom, with a plain room behind it. door: nothing on show in it.
    drop: how far the floor of a shop lies below the lower edge of its panes.

    A mesh holds only 255 window patterns, so sizes and frame colours snap to a few of them and the pattern is stretched to
    fit, which moves the width of a bar by a quarter at most. The renderer counts upright bars from the middle, so an odd
    number of lights is part of a pattern with one more, and long bands repeat one of four.
    """
    m = f.d if fine else f.b
    wide = cols if cols == 1 else 4 if cols > 8 else cols + cols % 2
    # A file stores uv in steps of 1/32 m: a bay of whole steps keeps every copy of a pattern in place.
    bay, h = round(near((s1 - s0) / cols) * wide * 32) / 32, near((h1 - h0) / rows)
    w = bay / wide
    look = eased(dict(use=SHOP, blinds=0.1) | win)
    name, n = f.b.name, np.arange(0, cols, wide)
    if look.get("shop"):
        room = ROOM.get(name, "store")
        if room == "clothes" and h * rows < 1.9:  # a figure needs its head
            room = "store"
        hours = "late" if name in LATE else ("evening", "shut", "evening", "shut", "evening")[sum(map(ord, name)) % 5]
        look |= dict(level=0.0055 if hours == "late" else 0.0045, cool=0.0 if room in ("bar", "cafe") else 1.0, blinds=0.0)
        if plain:
            look |= dict(shop=False, seed=0.37, use=SHOP, level=0.0 if hours == "shut" else round(look["level"] * 0.7, 4))
            few = steady(bay, *facing(f), hours == "late")
            at = few[int(abs(np.dot(f.plan(s0), (41.7, 73.3)))) % len(few)]
        else:
            use, seed, at = interior(f, bay, room, hours, len(n))
            look |= dict(use=use, seed=seed)
    else:
        at = cell(f, bay, (s0, h0))
    drop = drop if look.get("shop") else 0.0
    look = dict(bay=bay, storey=round(h * rows + 2 * drop, 3), w=bay, h=round(h * rows, 3), mull=(w if wide > 1 else 0, h if rows > 1 else 0), recess=0.0, bar=bar, frame=snap(frame), glass=tint) | look
    part = m.glazing(**look)
    at = np.full(len(n), at) * bay
    a, k = s0 + (s1 - s0) * n / cols, np.minimum(wide, cols - n)
    b = a + (s1 - s0) * k / cols
    q = np.stack([f.at(a, h0, out), f.at(b, h0, out), f.at(b, h1, out), f.at(a, h1, out)], 1)
    u, low, v = at + k * w, np.full(len(n), drop), np.full(len(n), look["storey"] - drop)
    # The renderer sets out goods behind panes near the pavement only. Five metres more under a door keep them out of it.
    level = m.ground
    if door and level is not None:
        m.ground = level - 5.0
    quads(m, q, np.stack([np.stack([at, low], -1), np.stack([u, low], -1), np.stack([u, v], -1), np.stack([at, v], -1)], 1), part=part, color=snap(frame), mat=PAINT, ao=ao)
    m.ground = level
    return f


def hung(f, holes, out=-0.16, frame=(206, 204, 196), cols=1, rows=2, use=FLATS, blinds=0.45, **win):
    """Sash windows in the given openings: `cols` sashes side by side, each of `rows` panes."""
    for a, b, c, d in holes:
        glass(f, a, b, c, d, out, cols, rows, frame, use=use, blinds=blinds, **({"bar": 0.055} | win))
    return f


def spots(n, w, s0, s1, h0, h1, ends=None):
    """n openings of width w, spread evenly from s0 to s1; ends: metres between the outer ones and the ends."""
    gap = (s1 - s0 - n * w) / (n + 1) if ends is None else 0
    first = s0 + (gap if ends is None else ends) + w / 2
    last = s1 - (gap if ends is None else ends) - w / 2
    c = np.linspace(first, last, n) if n > 1 else [(s0 + s1) / 2]
    return [(float(x - w / 2), float(x + w / 2), h0, h1) for x in c]


# Stone and brick round windows -----------------------------------------------------------------------------------------
def sills(f, holes, look=PALE, over=0.12, t=0.14, out=0.09, at=0.0, fine=True):
    """Stone sills; with at=0 they lie on the wall line."""
    f.blocks([(a - over, b + over, c - t, c) for a, b, c, d in holes], at + out, at, faces="flrtb", fine=fine, **look)
    return f


def lintels(f, holes, look=PALE, over=0.18, t=0.26, out=0.05, at=0.0, key=0.0, fine=False):
    """Flat stones over windows; key: width of a raised keystone."""
    f.blocks([(a - over, b + over, d, d + t) for a, b, c, d in holes], at + out, at, faces="flrtb", fine=fine, **look)
    if key:
        f.blocks([((a + b - key) / 2, (a + b + key) / 2, d - 0.06, d + t + 0.1) for a, b, c, d in holes], at + out + 0.05, at, faces="flrtb", fine=True, **look)
    return f


def surrounds(f, holes, look=PALE, wide=0.2, out=0.06, teeth=0.0, key=0.26, sill=True, head=0.3, course=0.3):
    """Stone frames in the manner of Gibbs: jambs with every other block longer, a flat arch and a keystone."""
    for a, b, c, d in holes:
        f.blocks([(a - wide, a, c, d), (b, b + wide, c, d)], out, faces="flr", **look)
        f.blocks([(a - wide - teeth * 0.6, b + wide + teeth * 0.6, d, d + head)], out + 0.01, faces="flrtb", **look)
        if teeth:
            k = np.arange(int((d - c) / course / 2 + 0.6)) * 2
            f.blocks([(x, y, c + q * course, min(c + (q + 1) * course, d)) for q in k for x, y in ((a - wide - teeth, a - wide), (b + wide, b + wide + teeth))], out, faces="flrtb", fine=True, **look)
        if key:
            m = (a + b) / 2
            f.blocks([(m - key / 2, m + key / 2, d - 0.05, d + head + 0.14)], out + 0.07, faces="flrtb", **look)
    if sill:
        sills(f, holes, look, over=wide + teeth + 0.04, t=0.16, out=out + 0.06, fine=False)
    return f


def rounds(f, centers, w, spring, h0, h1, foot, depth, wall, glazing, ring=0.24, out=0.06, look=PALE, key=0.0, s0=0.0, s1=None, imposts=True, rise=None, at=0.0):
    """Wall with round-headed windows under raised arches. glazing: keywords of glass() for the panes behind."""
    holes = [arch_shape(c, w, foot, spring + (rise or w / 2), rise or w / 2, 8) for c in centers]
    f.cut(holes, h0, h1, depth, s0, s1, at, **wall)
    for c, g in zip(centers, holes):
        glass(f, c - w / 2, c + w / 2, foot, spring + (rise or w / 2), at - depth, **glazing)
        if ring:
            f.hood(g, ring, at + out, above=spring, back=at, **look)
        if key:
            y = spring + (rise or w / 2)
            f.blocks([(c - key / 2, c + key / 2, y - 0.08, y + ring + 0.12)], at + out + 0.06, at, faces="flrtb", **look)
        if imposts:
            f.blocks([(c - w / 2 - ring - 0.04, c - w / 2, spring - 0.12, spring), (c + w / 2, c + w / 2 + ring + 0.04, spring - 0.12, spring)], at + out + 0.03, at, faces="flrtb", fine=True, **look)
    return holes


def diamonds(f, S, h, r, out, look, fine=True):
    """Square tiles set on their points."""
    f.sheet(shapely.MultiPolygon([poly([(s - r, h), (s, h - r), (s + r, h), (s, h + r)]) for s in S]), out, fine=fine, **look)
    return f


def frame_of_brick(f, s0, s1, h0, h1, wide=0.12, out=0.03, fine=True, **look):
    """A raised border round a panel."""
    f.blocks([(s0, s1, h1 - wide, h1), (s0, s1, h0, h0 + wide), (s0, s0 + wide, h0 + wide, h1 - wide), (s1 - wide, s1, h0 + wide, h1 - wide)], out, faces="flrtb", fine=fine, **look)
    return f


# Tops of walls ---------------------------------------------------------------------------------------------------------
def parapet(f, pts, h0, look, thick=0.3, cap=None, back=None, t=0.1, lip=0.05, out=0.0):
    """Top of a wall with any outline: pts [(s, h)...] from left to right. cap: look of its coping stones."""
    q = [(float(s), float(h)) for s, h in pts]
    f.sheet(poly([(q[0][0], h0), (q[-1][0], h0), *q[::-1]]).buffer(0), out, **look)
    r = Face(f.b, f.d, f.plan(f.L, out - thick), f.plan(0, out - thick))
    r.sheet(poly([(f.L - q[-1][0], h0), (f.L - q[0][0], h0), *[(f.L - s, h) for s, h in q]]).buffer(0), 0.0, **(back or tone(look, 0.9)))
    cap = cap or look
    rows = []
    for (a, y0), (b, y1) in zip(q, q[1:]):
        o, i = out + lip, out - thick - lip
        rows += [[f.at(a, y0 + t, o), f.at(b, y1 + t, o), f.at(b, y1 + t, i), f.at(a, y0 + t, i)], [f.at(a, y0, o), f.at(b, y1, o), f.at(b, y1 + t, o), f.at(a, y0 + t, o)], [f.at(b, y1, i), f.at(a, y0, i), f.at(a, y0 + t, i), f.at(b, y1 + t, i)]]
    (a, y0), (b, y1) = q[0], q[-1]
    rows += [[f.at(a, h0, out - thick), f.at(a, h0, out), f.at(a, y0 + t, out), f.at(a, y0 + t, out - thick)], [f.at(b, h0, out), f.at(b, h0, out - thick), f.at(b, y1 + t, out - thick), f.at(b, y1 + t, out)]]
    quads(f.b, rows, **cap)
    return f


def level(L, h):
    return [(0.0, h), (L, h)]


def storey(f, h0, h1, holes, wall, frame=(206, 204, 196), cols=1, rows=2, depth=0.2, sill=PALE, head=None, key=0.0, s0=0.0, s1=None, out=0.0, use=FLATS, **win):
    """One storey of a front: wall, openings with their inner sides, sashes, sills and flat stones over them."""
    opened(f, holes, h0, h1, depth, out, s0, s1, **wall)
    hung(f, holes, out - depth, frame, cols, rows, use=use, **win)
    if sill:
        sills(f, holes, sill, at=out)
    if head:
        lintels(f, holes, head, key=key, at=out)
    return f


def washed(f, holes, h0, h1, light, depth=0.2, s0=0.0, s1=None, out=0.0, nodes=(), prog=WARM, **look):
    """Wall with square openings, cut finely enough to carry pools of light. light(s, h): kcd/m2; nodes: heights where it bends."""
    s1 = f.L if s1 is None else s1
    X = sorted({round(x, 3) for x in (s0, s1, *[a for q in holes for a in q[:2]])})
    X = sorted({*X, *[round((a + c) / 2, 3) for a, c in zip(X, X[1:]) if c - a > 1.1 and not any(q[0] < (a + c) / 2 < q[1] for q in holes)]})
    Y = sorted({round(y, 3) for y in (h0, h1, *nodes, *[a for q in holes for a in q[2:]]) if h0 - 1e-6 <= y <= h1 + 1e-6})
    cells = [(a, b, c, d) for a, b in zip(X, X[1:]) for c, d in zip(Y, Y[1:]) if not any(q[0] < (a + b) / 2 < q[1] and q[2] < (c + d) / 2 < q[3] for q in holes)]
    a, b, c, d = np.array(cells).T
    S, H = np.stack([a, b, b, a], 1), np.stack([c, c, d, d], 1)
    quads(f.b, f.at(S, H, out), np.stack([S, H + 24.0], -1), light=light(S, H).ravel(), prog=prog, **look)
    g = f.sub(0, f.L, out) if out else f
    for q in holes:
        if depth:
            g.hollow(*q, depth, **look)
    return f


def pilasters(f, S, w, h0, h1, out, look, back=0.0, light=None, nodes=(0.0, 0.22, 0.55, 1.0), flutes=7, foot=0.55, cap=0.5):
    """Flat fluted pilasters with plinth and capital. light(h): how a lamp at their foot leaves them, kcd/m2."""
    y0, y1 = h0 + foot, h1 - cap
    H = [y0 + (y1 - y0) * n for n in nodes]
    glow = lambda q: {} if light is None else dict(light=lambda x: light(x[:, 1]), prog=WARM)
    for a, c in zip(H, H[1:]):
        f.blocks([(s - w / 2, s + w / 2, a, c) for s in S], out, back, faces="flr", **look, **glow(0))
    f.blocks([(s - w / 2 - 0.07, s + w / 2 + 0.07, h0 - 1.6, y0) for s in S], out + 0.07, back, faces="flrt", **look, **glow(0))
    f.blocks([(s - w / 2 - d, s + w / 2 + d, y1 + cap * a, y1 + cap * c) for s in S for d, a, c in ((0.03, 0.0, 0.25), (0.0, 0.25, 0.6), (0.09, 0.6, 1.0))], out + 0.07, back, faces="flrb", **look, **glow(0))
    if flutes:
        n = flutes + 1
        edge, step = w * 0.07, w * 0.86 / flutes
        X = [-w / 2 + edge * 0.5 + k * step + (w * 0.07) * 0.5 for k in range(n)]
        for a, c in zip(H, H[1:]):
            f.blocks([(s + x - step * 0.2, s + x + step * 0.2, a + (0.1 if a == H[0] else 0), c - (0.1 if c == H[-1] else 0)) for s in S for x in X], out + 0.035, out, faces="flr", fine=True, **look, **glow(0))
    return f


def lattice(b, c, r0, r1, y0, y1, look, rings=5):
    """Square steel mast that tapers from r0 to r1 (half widths)."""
    q = lambda r: [(c[0] + i * r, c[1] + j * r) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    lo, hi = q(r0), q(r1)
    for a, e in zip(range(4), (1, 2, 3, 0)):
        quads(b, [[up(lo[a], y0), up(lo[e], y0), up(hi[e], y1), up(hi[a], y1)]], [[(0, 0), (2 * r0, 0), (2 * r0, y1 - y0), (0, y1 - y0)]], **(look | {"mat": LATTICE}))
        b.beam(up(lo[a], y0), up(hi[a], y1), 0.09, 0.09, **look)
    for k in range(1, rings):
        t = k / rings
        w = q(r0 + (r1 - r0) * t)
        for a, e in zip(range(4), (1, 2, 3, 0)):
            b.beam(up(w[a], y0 + (y1 - y0) * t), up(w[e], y0 + (y1 - y0) * t), 0.05, 0.05, **look)
    return b


def dish(b, c, y, r, heading, look, tilt=0.15):
    """Microwave dish on a mast."""
    d = np.array([np.cos(heading), tilt, -np.sin(heading)])
    d /= np.linalg.norm(d)
    x = np.array([np.sin(heading), 0.0, np.cos(heading)])
    z = np.cross(d, x)
    m = np.array(up(c, y))
    t = np.linspace(0, 2 * np.pi, 13)[:-1]
    rim = [m + d * 0.32 * r + r * (np.cos(a) * x + np.sin(a) * z) for a in t]
    b.flat([m, *rim], [(0, 1 + k, 1 + (k + 1) % 12) for k in range(12)], **look)
    b.flat([m - d * 0.05, *rim], [(0, 1 + (k + 1) % 12, 1 + k) for k in range(12)], **look)
    return b


def bow(L, h, rise, n=10, s0=0.0, s1=None):
    """A gently arched outline over the middle of a front, level at both ends."""
    s1 = L if s1 is None else s1
    x = np.linspace(-1, 1, n + 1)
    c = [((s0 + s1) / 2 + k * (s1 - s0) / 2, h + rise * (1 - k * k)) for k in x]
    return ([(0.0, h)] if s0 > 0.05 else []) + c + ([(L, h)] if s1 < L - 0.05 else [])


def peak(L, h, rise, s0, s1, shoulder=0.0):
    """A low pediment between s0 and s1; shoulder: height of the step it stands on."""
    return [(0.0, h), (s0, h), (s0, h + shoulder), ((s0 + s1) / 2, h + shoulder + rise), (s1, h + shoulder), (s1, h), (L, h)]


def stepped(L, h, parts):
    """Outline that steps up and down: parts [(s, height above h)...], each valid from s to the next."""
    pts = [(0.0, h + (parts[0][1] if parts and parts[0][0] <= 0 else 0.0))]
    now = pts[0][1] - h
    for s, k in parts:
        if s <= 0:
            continue
        pts += [(s, h + now), (s, h + k)]
        now = k
    return [*pts, (L, h + now)]


MOULD = [(0, 0), (0.1, 0.0), (0.1, 0.14), (0.2, 0.2), (0.2, 0.36), (0.5, 0.5), (0.84, 0.54), (0.84, 0.74), (1.0, 0.86), (1.0, 1.0), (0, 1.0)]
CROWN = [(0, 0), (0.25, 0), (0.25, 0.3), (0.7, 0.45), (0.7, 0.7), (1.0, 0.85), (1.0, 1.0), (0, 1.0)]


def cornice(f, h, tall, out, look, s0=0.0, s1=None, brackets=0.0, dentils=0.0, profile=MOULD, caps=True, size=0.16, at=0.0):
    """Pressed metal or stone cornice; brackets and dentils: their spacing in metres."""
    s1 = f.L if s1 is None else s1
    f.run([(x * out, y * tall) for x, y in profile], h, s0, s1, out=at, caps=caps, **look)
    if brackets:
        S = f.row(brackets, s0, s1, size, ends=True)
        f.studs(S, size, h + tall * 0.1, h + tall * 0.54, at + out * 0.78, at, faces="flrb", **tone(look, 0.94))
    if dentils:
        S = f.row(dentils, s0, s1, dentils * 0.5)
        f.studs(S, dentils * 0.5, h + tall * 0.24, h + tall * 0.42, at + out * 0.42, at + out * 0.1, faces="flrb", **look)
    return f


def belt(f, h, t, out, look, s0=0.0, s1=None, fine=False):
    """Plain projecting course."""
    f.blocks([(s0, f.L if s1 is None else s1, h, h + t)], out, faces="flrtb", fine=fine, **look)
    return f


def pent(f, h, rise, out, look, s0=0.0, s1=None, eave=0.16, soffit=(96, 84, 70), ridge=True):
    """Short tiled roof in front of a parapet: rolls of pan tiles every 28 cm."""
    s1 = f.L if s1 is None else s1
    n = max(1, int(round((s1 - s0) / 0.28))) * 0.28
    slope = float(np.hypot(rise, out))
    quads(f.b, [[f.at(s0, h, out), f.at(s1, h, out), f.at(s1, h + rise, 0), f.at(s0, h + rise, 0)]], [[(0, 0), (n, 0), (n, slope), (0, slope)]], **(look | {"mat": CORRUGATED}))
    quads(f.b, [[f.at(s0, h - eave, 0), f.at(s1, h - eave, 0), f.at(s1, h - eave, out), f.at(s0, h - eave, out)]], color=soffit, mat=MATTE, ao=0.5)
    quads(f.b, [[f.at(s0, h - eave, out), f.at(s1, h - eave, out), f.at(s1, h, out), f.at(s0, h, out)]], **tone(look, 0.7))
    for a, turn in ((s0, 0), (s1, 1)):
        q = [f.at(a, h - eave, 0), f.at(a, h - eave, out), f.at(a, h, out), f.at(a, h + rise, 0)]
        f.b.flat(q[::-1] if turn else q, [(0, 1, 2, 3)], **look)
    if ridge:
        f.blocks([(s0, s1, h + rise - 0.06, h + rise + 0.12)], 0.1, -0.12, faces="flrtb", **tone(look, 0.9))
    f.studs(f.row(0.6, s0, s1, 0.1, ends=True), 0.1, h - eave - 0.14, h - eave, out * 0.9, faces="flrb", color=soffit, mat=WOOD)
    return f


def finials(f, S, h, tall, look, out=-0.15):
    """Urns or balls standing on a parapet."""
    f_urn = Stamp(lambda b: urn(b, tall, **look))
    f_urn.press(f.b, f, S, h, out)
    return f


# Shops -----------------------------------------------------------------------------------------------------------------
def post(f, s, w, h0, h1, out=0.1, look=IRON, back=-0.35, foot=0.35, cap=0.25, fine=True):
    """Cast iron pilaster of a shopfront: shaft, tall base and a moulded head."""
    f.blocks([(s - w / 2, s + w / 2, h0, h1)], out, back, faces="flr", **look)
    f.blocks([(s - w / 2 - 0.03, s + w / 2 + 0.03, h0, h0 + foot), (s - w / 2 - 0.04, s + w / 2 + 0.04, h1 - cap, h1 - cap * 0.4)], out + 0.03, out, faces="flrtb", fine=fine, **look)
    return f


def door(f, s0, s1, h0, h1, out, frame=(46, 47, 48), tint=NIGHT, leaves=1, solid=None, sign=None, **win):
    """Door with a kick plate, a glass panel and a pull. solid: look of a door without glass."""
    if solid:
        f.wall(s0, s1, h0, h1, out, **solid)
        w = (s1 - s0) / leaves
        for k in range(leaves):
            a = s0 + k * w
            for y0, y1 in ((0.12, 0.42), (0.5, 0.94)):
                frame_of_brick(f, a + 0.12, a + w - 0.12, h0 + (h1 - h0) * y0, h0 + (h1 - h0) * y1, 0.05, out + 0.03, **tone(solid, 0.85))
    else:
        f.wall(s0, s1, h0, h0 + 0.28, out, color=frame, mat=PAINT)
        glass(f, s0, s1, h0 + 0.28, h1, out, leaves, 1, frame, tint, bar=0.12, door=True, drop=0.25, **win)
    m = (s0 + s1) / 2
    pulls = [m - 0.1, m + 0.06] if leaves == 2 else [s1 - 0.17]
    f.blocks([(x, x + 0.04, h0 + 0.9, h0 + 1.3) for x in pulls], out + 0.07, out + 0.02, faces="flrtb", fine=True, color=(186, 178, 156), mat=METAL)
    return f


def shopfront(f, s0, s1, h1, bays, depth=0.3, transom=0.8, lights=0, riser=0.5, frame=(46, 47, 48), stall=None, tint=NIGHT, reveal=None, sill=None, blind=None, top=None, h0=None, out=0.0, **win):
    """Glass front of a shop between s0 and s1 up to h1.

    bays: [(kind, width)...] from left to right, widths in any unit: g glass over a stall riser, G glass to the floor,
    e recessed entry with slanting sides, d door, D double door, w solid panel (blind), r rolling shutter, | iron column.
    transom: height of the band of small lights above, `lights` of them, or a solid band with the look `top`.
    """
    g = (f.lowest(s0, s1), f.highest(s0, s1)) if h0 is None else (h0, h0)
    stall, blind = stall or paint(*frame), blind or paint(*frame)
    f = f if not out else f.sub(0, f.L, out)
    f.hollow(s0, s1, g[0] - 0.4, h1, depth, sides="lrt", **(reveal or paint(*frame)))
    win = dict(shop=True) | win
    t = h1 - transom
    unit = (s1 - s0) / sum(w for _, w in bays)
    s = s0
    # The floor of the recess carries the pavement on up to the glass.
    paving = dict(color=(122, 117, 108), mat=STONE)
    step = lambda x: (f.low(x) if h0 is None else h0) + 0.04
    ends = s0 + unit * np.concatenate([[0], np.cumsum([w for _, w in bays])])
    for a, b in zip(ends, ends[1:]):
        quads(f.b, [[f.at(a, step(a), 0), f.at(b, step(b), 0), f.at(b, step(b), -depth), f.at(a, step(a), -depth)]], ao=0.8, **paving)
        quads(f.b, [[f.at(a, g[0] - 0.6, 0), f.at(b, g[0] - 0.6, 0), f.at(b, step(b), 0), f.at(a, step(a), 0)]], **paving)
    for kind, w in bays:
        a, b = s, s + w * unit
        s = b
        y = f.highest(a, b) if h0 is None else h0
        if kind in "gG":
            low = y + (riser if kind == "g" else 0.12)
            f.blocks([(a, b, g[0] - 0.6, low)], -depth + 0.05, -depth, faces="ft", **(stall if kind == "g" else paint(*frame)))
            if sill and kind == "g":
                f.blocks([(a, b, low, low + 0.06)], -depth + 0.12, -depth, faces="ftb", fine=True, **sill)
            n = max(1, int(round((b - a) / 1.7)))
            glass(f, a, b, low, t, -depth, n, 1, frame, tint, drop=near(low - y), **win)
        elif kind == "e":
            deep, half = 1.35, min(0.52, (b - a) / 2 - 0.15)
            m = (a + b) / 2
            y = f.low(m) + 0.02 if h0 is None else h0  # doors stand on the pavement; only the glass beside them keeps clear of its highest point
            for p, q, r, o in ((a, m - half, -depth, -depth - deep), (m + half, b, -depth - deep, -depth)):
                e = Face(f.b, f.d, f.plan(p, r), f.plan(q, o), f._low)
                e.wall(0, e.L, g[0] - 0.6, y + riser, **stall)
                glass(e, 0, e.L, y + riser, t, 0.0, 1, 1, frame, tint, drop=near(riser), **win)
            back = f.sub(0, f.L, -depth - deep)
            door(back, m - half, m + half, y + 0.03, min(y + 2.3, t - 0.1), 0.0, frame, tint, **win)
            if t - y > 2.45:
                glass(back, m - half, m + half, y + 2.3, t, 0.0, 1, 1, frame, tint, plain=True, **win)
            quads(f.b, [[f.at(a, step(a), -depth), f.at(b, step(b), -depth), f.at(m + half, y + 0.03, -depth - deep), f.at(m - half, y + 0.03, -depth - deep)]], ao=0.7, **paving)
            quads(f.b, [[f.at(m - half, t, -depth - deep), f.at(m + half, t, -depth - deep), f.at(b, t, -depth), f.at(a, t, -depth)]], color=(150, 146, 138), ao=0.45)
        elif kind in "dD":
            y = f.low((a + b) / 2) + 0.02 if h0 is None else h0
            tall = min(y + 2.35, t)
            f.wall(a, b, y - 0.2, y + 0.03, -depth, color=frame, mat=PAINT)
            door(f, a, b, y + 0.03, tall, -depth, frame, tint, 2 if kind == "D" else 1, **win)
            if t - tall > 0.12:
                glass(f, a, b, tall, t, -depth, 1, 1, frame, tint, plain=True, **win)
        elif kind == "w":
            f.wall(a, b, g[0] - 0.6, t, -depth, **blind)
        elif kind == "r":
            f.wall(a, b, g[0] - 0.6, t, -depth, **(blind | {"mat": CORRUGATED}))
        elif kind == "|":
            f.blocks([(a, b, g[0] - 0.6, h1)], 0.02, -depth, faces="flr", **IRON)
            f.blocks([(a - 0.03, b + 0.03, g[0] - 0.6, y + 0.3), (a - 0.03, b + 0.03, h1 - 0.2, h1 - 0.05)], 0.05, 0.0, faces="flrtb", fine=True, **IRON)
    if transom > 0.06:
        if top:
            f.wall(s0, s1, t, h1, -depth, **top)
        else:
            glass(f, s0, s1, t, h1, -depth, lights or max(1, int(round((s1 - s0) / 0.85))), 1, frame, tint, plain=True, **win)
        f.blocks([(s0, s1, t - 0.05, t + 0.05)], -depth + 0.07, -depth, faces="ftb", color=frame, mat=PAINT)
    return f


def ground(f, shops, h, wall, foot=-2.0, s0=0.0, s1=None):
    """Ground floor of a house: its wall round the shopfronts [(s0, s1, head, bays, keywords of shopfront)...]."""
    opened(f, [(a, b, foot - 1, y) for a, b, y, *_ in shops], foot, h, 0.0, s0=s0, s1=s1, behind=2.4, **wall)
    for a, b, y, bays, *kw in shops:
        shopfront(f, a, b, y, bays, **(kw[0] if kw else {}))
    return f


def fascia(f, s0, s1, h0, h1, look, words=None, letter=None, cap=0.36, font="archivo-black", out=0.09, glow=0.0, rim=None, prog=WITH_LAMPS, fine=True, x=None, **kw):
    """Sign board along a front with its words."""
    f.blocks([(s0, s1, h0, h1)], out, faces="flrtb", **look)
    if rim:
        frame_of_brick(f, s0, s1, h0, h1, 0.07, out + 0.03, **rim)
    if words:
        f.text(words, (s0 + s1) / 2 if x is None else x, (h0 + h1) / 2 - cap * 0.5, cap, out + 0.01, font, fine=fine, wide=(s1 - s0) * 0.9, light=glow, prog=prog, **({"curve": 3, "depth": 0.035} | (letter or paint(226, 222, 210)) | kw))
    return f


def hanging(f, s, h0, h1, wide, look, words, letter, out=0.35, thick=0.12, cap=0.3, font="archivo-black", glow=0.0, fine=True, rim=None, prog=WITH_LAMPS):
    """Small sign on a bracket, read along the pavement from both sides. words: one line or several."""
    lines = [words] if isinstance(words, str) else words
    b = f.d if fine else f.b
    a, c, t = np.array(f.plan(s, out)), np.array(f.plan(s, out + wide)), f.t * thick / 2
    for sign, (q, r) in ((-1, (a, c)), (1, (c, a))):
        g = Face(b, b, q + t * sign, r + t * sign)
        g.wall(0, wide, h0, h1, **look)
        if rim:
            frame_of_brick(g, 0, wide, h0, h1, 0.05, 0.015, **rim)
        step = (h1 - h0) / len(lines)
        for k, w in enumerate(lines):
            g.text(w, wide / 2, h1 - step * (k + 0.5) - min(cap, step * 0.7) * 0.5, min(cap, step * 0.7), 0.012, font, wide=wide * 0.86, light=glow, prog=prog, depth=0.012, curve=3, **letter)
    e = Face(b, b, a - t, c - t)
    e.blocks([(0, wide, h0, h1)], 0.0, -thick, faces="tb", **look)
    Face(b, b, c - t, c + t).wall(0, thick, h0, h1, **look)
    f.d.beam(f.at(s, h1 + 0.08, 0), f.at(s, h1 + 0.08, out + wide), 0.05, 0.05, **IRON)
    return f


def neon(f, words, x, h, cap, color, kcd=3.0, font="yellowtail", out=0.12, tube=0.028, fine=True, wide=None, align="center", prog=WITH_POWER, spacing=0.0, curve=4):
    """Words in glowing tube."""
    return f.text(words, x, h, cap, out, font, fine=fine, wide=wide, align=align, line=tube, color=color, mat=LAMP, light=kcd, prog=prog, depth=0.02, spacing=spacing, curve=curve)


def tubes(f, pts, color, kcd=3.0, r=0.022, out=0.1, fine=True, prog=WITH_POWER, sides=5):
    """One line of glowing tube through [(s, h)...]."""
    (f.d if fine else f.b).tube([f.at(s, h, out) for s, h in pts], r, sides=sides, caps=False, color=color, mat=LAMP, light=kcd, prog=prog)
    return f


def bulbs(f, pts, r=0.045, color=(255, 214, 140), kcd=3.0, out=0.06, fine=True, prog=WITH_POWER):
    """Sign bulbs at [(s, h)...], drawn as small pyramids: round enough at their size."""
    b = f.d if fine else f.b
    p = np.asarray(pts, float).reshape(-1, 2)
    m, n = f.at(p[:, 0], p[:, 1], out + r), len(p)
    c = [f.at(p[:, 0] + x, p[:, 1] + y, out) for x, y in ((-r, -r), (r, -r), (r, r), (-r, r))]
    v = np.stack([m, *c], 1).reshape(-1, 3)
    k = np.arange(n)[:, None] * 5
    b.add(v, np.tile(f.away, (len(v), 1)), np.concatenate([k + [0, 1, 2], k + [0, 2, 3], k + [0, 3, 4], k + [0, 4, 1]]), color=color, mat=LAMP, light=kcd, prog=prog)
    return f


def pips(b, pts, r=0.06, color=(255, 214, 140), kcd=3.0, prog=WITH_POWER, drop=0.07):
    """Bulbs under a ceiling at scene points (n, 3), as small pyramids with the tip down."""
    m = np.asarray(pts, float).reshape(-1, 3)
    n = len(m)
    c = [m + (x * r, 0.0, z * r) for x, z in ((1, 1), (1, -1), (-1, -1), (-1, 1))]
    v = np.stack([m - (0, drop, 0), *c], 1).reshape(-1, 3)
    k = np.arange(n)[:, None] * 5
    b.add(v, np.tile((0.0, -1.0, 0.0), (len(v), 1)), np.concatenate([k + [0, 2, 1], k + [0, 3, 2], k + [0, 4, 3], k + [0, 1, 4]]), color=color, mat=LAMP, light=kcd, prog=prog)


def along(a, c, step):
    """Points every `step` metres on the line from a to c."""
    a, c = np.asarray(a, float), np.asarray(c, float)
    n = max(1, int(round(np.hypot(*(c - a)) / step)))
    return a + (c - a) * ((np.arange(n) + 0.5) / n)[:, None]


def gooseneck(f, S, h, look=IRON, kcd=0.0):
    """Barn lamps on bent arms above a sign, with the light they throw left to the lamps' own glow."""
    for s in S:
        f.d.tube([f.at(s, h, 0), f.at(s, h + 0.25, 0.18), f.at(s, h + 0.22, 0.5), f.at(s, h + 0.05, 0.62)], 0.018, sides=5, caps=False, **look)
        f.d.lathe([(0.17, 0.0), (0.13, 0.08), (0.05, 0.16), (0.03, 0.2)], center=f.at(s, h - 0.12, 0.62), sides=8, **look)
        f.d.lathe([(0.0, -0.02), (0.1, 0.02)], center=f.at(s, h - 0.12, 0.62), sides=6, color=(255, 214, 150), mat=LAMP, light=3.0, prog=WITH_LAMPS)
    return f


def sconce(f, S, h, look=IRON, kcd=2.0, tall=0.4):
    """Small wall lamps beside doors."""
    for s in S:
        f.blocks([(s - 0.07, s + 0.07, h, h + tall)], 0.16, 0.02, faces="flr", fine=True, color=(255, 220, 160), mat=LAMP, light=kcd, prog=WITH_LAMPS)
        f.blocks([(s - 0.09, s + 0.09, h + tall, h + tall + 0.06), (s - 0.09, s + 0.09, h - 0.06, h)], 0.19, 0.0, faces="flrtb", fine=True, **look)
    return f


def canopy(f, s0, s1, h, out, t=0.22, look=IRON, under=(150, 146, 138), rods=0, lamps=0, kcd=2.5):
    """Flat canopy over a pavement; rods: number of tie rods up to the wall; lamps: downlights in its underside."""
    f.blocks([(s0, s1, h, h + t)], out, faces="flrt", **look)
    quads(f.b, [[f.at(s0, h, 0), f.at(s1, h, 0), f.at(s1, h, out), f.at(s0, h, out)]], color=under, ao=0.5)
    for s in np.linspace(s0 + 0.3, s1 - 0.3, rods) if rods else ():
        f.d.beam(f.at(s, h + t, out - 0.2), f.at(s, h + t + out * 0.75, 0.0), 0.035, 0.035, **look)
    for s in f.row((s1 - s0) / lamps, s0, s1) if lamps else ():
        f.blocks([(s - 0.09, s + 0.09, h - 0.012, h - 0.012)], out * 0.55 + 0.09, out * 0.55 - 0.09, faces="b", fine=True, color=(255, 220, 165), mat=LAMP, light=kcd, prog=WITH_LAMPS)
    return f


# On roofs --------------------------------------------------------------------------------------------------------------
def tank(p, u, v, foot, top, d, look, legs=0.42, bands=5, pipe=True, pitch=0.42, walk=0.0):
    """Water tank on a steel frame: `foot` is the roof it stands on, `top` the tip of its conical lid, `walk` the width of a gangway round its foot."""
    H, r = top - foot, d / 2
    y0, y1 = foot + H * legs, top - r * pitch
    cone(p.b, (u, v), [(r, y0), (r, y1)], 24, **look)
    cone(p.b, (u, v), [(r * 1.05, y1), (0.12, top - 0.1 * min(1.0, pitch / 0.42)), (0.0, top)], 24, **tone(look, 0.8))
    if walk:
        R = r + walk
        cone(p.b, (u, v), [(r, y0 - 0.12), (R, y0 - 0.12), (R, y0), (r, y0)], 24, color=(84, 78, 72), mat=PAINT)
        for h in (0.55, 1.05):
            cone(p.d, (u, v), [(R - 0.02, y0 + h), (R + 0.02, y0 + h), (R + 0.02, y0 + h + 0.04), (R - 0.02, y0 + h + 0.04), (R - 0.02, y0 + h)], 24, color=(84, 78, 72), mat=PAINT)
        for t in np.arange(16) * np.pi / 8:
            p.d.beam(up((u + R * np.cos(t), v + R * np.sin(t)), y0), up((u + R * np.cos(t), v + R * np.sin(t)), y0 + 1.08), 0.05, 0.05, color=(84, 78, 72), mat=PAINT)
    cone(p.b, (u, v), [(0.0, y0), (r, y0)], 24, **(tone(look, 0.5) | {"ao": 0.4}))
    for k in range(bands):
        y = y0 + (y1 - y0) * (k + 0.4) / bands
        cone(p.d, (u, v), [(r, y), (r + 0.05, y + 0.02), (r + 0.05, y + 0.1), (r, y + 0.12)], 24, **tone(look, 0.75))
    feet = [np.array([u + r * 0.72 * i, v + r * 0.72 * j]) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    steel = paint(92, 84, 76)
    for a, c in zip(feet, feet[1:] + feet[:1]):
        p.b.beam(up(a, foot - 0.3), up(a, y0), 0.24, 0.24, up=(1, 0, 0), **steel)
        p.b.beam(up(a, y0 - 0.15), up(c, y0 - 0.15), 0.2, 0.3, **steel)
        for h0, h1 in ((foot + 0.3, y0 - 0.4), (y0 - 0.4, foot + 0.3)):
            p.d.beam(up(a, h0), up(c, h1), 0.05, 0.05, **steel)
    if pipe:
        p.b.tube([up((u, v), foot), up((u, v), y0)], 0.18, sides=6, caps=False, **steel)
    p.d.beam(up((u + r + 0.12, v), y0 - 0.5), up((u + r + 0.12, v), y1), 0.35, 0.04, up=(1, 0, 0), **steel)
    return p


def unit(p, u, v, w, d, y, top, look=None):
    """Air handler on a roof."""
    look = look or paint(164, 164, 160)
    b = p.b
    b.box(up((u, v), (y + 0.25 + top) / 2), (w, top - y - 0.25, d), skip=("-y",), **look)
    b.box(up((u, v), y + 0.12), (w * 0.86, 0.26, d * 0.86), skip=("-y", "+y"), color=(70, 70, 70), ao=0.5)
    if w > 1.5 and d > 1.2:
        n = 2 if w > 3 else 1
        for k in range(n):
            cone(p.d, (u + w * ((k + 0.5) / n - 0.5) * 0.8, v), [(0.45, top), (0.45, top + 0.16), (0.36, top + 0.16), (0.0, top + 0.1)], 10, color=(58, 60, 62), mat=PAINT)
    return p


def coolers(p, u0, v0, u1, v1, y, top, cols, rows, look=None):
    """A field of dry coolers on a steel frame, one fan to a cell."""
    look = look or paint(168, 170, 168)
    p.b.box(up(((u0 + u1) / 2, (v0 + v1) / 2), (y + 0.7 + top) / 2), (u1 - u0, top - y - 0.7, v1 - v0), skip=("-y",), **look)
    for u in np.linspace(u0 + 0.2, u1 - 0.2, max(2, cols // 2 + 1)):
        for v in (v0 + 0.2, v1 - 0.2):
            p.b.beam(up((u, v), y), up((u, v), y + 0.75), 0.12, 0.12, up=(1, 0, 0), color=(92, 92, 90), mat=PAINT)
    for i in range(cols):
        for j in range(rows):
            at = (u0 + (i + 0.5) * (u1 - u0) / cols, v0 + (j + 0.5) * (v1 - v0) / rows)
            r = 0.42 * min((u1 - u0) / cols, (v1 - v0) / rows)
            cone(p.d, at, [(r, top), (r, top + 0.18), (r * 0.9, top + 0.18), (r * 0.9, top + 0.05), (0.0, top + 0.05)], 10, color=(52, 54, 56), mat=PAINT)


def block(p, ring, top, wall, floors=(), win=None, bay=3.4, base=None, short=1.8, foot=-1.5, lip=0.4, cover=(150, 152, 152), coping=None, skip=(), corner=0.0, ledge=None):
    """A larger building over any plan with a flat roof behind a low parapet.

    floors: heights of the floor lines above the ground floor, the last one is where the windows end; win: glazing keywords,
    or a function (number of the side, face) that gives them or None; base: function (face, height) that draws the ground
    floor of a side; corner: plain wall at both ends of a side; ledge: look of a thin course at every floor line.
    """
    q = ccw(ring)
    for i, f in enumerate(p.faces(q)):
        if i in skip:
            continue
        g = win(i, f) if callable(win) else win
        y0, y1 = (floors[0], floors[-1]) if len(floors) > 1 else (top, top)
        if base and f.L > short:
            base(f, y0)
        else:
            f.wall(0, f.L, foot, y0, 0.0, **wall)
        if len(floors) > 1:
            if g and f.L > short + 2 * corner:
                n = max(1, int(round((f.L - 2 * corner) / bay)))
                f.win(corner, f.L - corner, y0, y1, len(floors) - 1, n, g, **wall)
                if corner:
                    f.wall(0, corner, y0, y1, **wall)
                    f.wall(f.L - corner, f.L, y0, y1, **wall)
            else:
                f.wall(0, f.L, y0, y1, **wall)
            if ledge:
                f.blocks([(0, f.L, y - 0.06, y + 0.06) for y in floors[:-1]], 0.05, faces="ftb", fine=True, **ledge)
        if top > y1 + 0.01:
            f.wall(0, f.L, y1, top, **wall)
    roof(p.b, q, top - lip, top, 0.28, cover, wall, coping)
    return q


def balcony(f, s0, s1, y, deep=1.5, slab=None, rail=IRON, kind="bars", posts=None, t=0.2, back=0.0):
    """Slab with a railing on three sides in front of a wall. posts: look of two columns that reach the slab above."""
    slab = slab or paint(150, 150, 146)
    f.blocks([(s0, s1, y - t, y)], back + deep, back, faces="flrtb", **slab)
    pts = [f.plan(s, o) for s, o in ((s0 + 0.05, back), (s0 + 0.05, back + deep - 0.06), (s1 - 0.05, back + deep - 0.06), (s1 - 0.05, back))]
    railing(f.d, [(*q, y) for q in pts], 1.05, 1.9, kind, rail["color"], rail["mat"], step=0.24)
    if posts:
        for s in (s0 + 0.12, s1 - 0.12):
            f.b.box(up(f.plan(s, back + deep - 0.12), y + 1.45), (0.14, 2.9, 0.14), skip=("-y", "+y"), **posts)
    return f
