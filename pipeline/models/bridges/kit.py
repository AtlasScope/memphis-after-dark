"""Building blocks: bars of steel stored as instances, and solid parts (decks, piers, roofs) stored as one mesh a site.

A bar is a box between two points with a section across it. What a face looks like (lacing, rivets, perforations,
pickets) is a pattern the shader draws, so a laced strut of a hundred small bars is one record.
"""
import gzip
import json
import struct

import numpy as np
import shapely

UP = np.array([0.0, 1.0, 0.0])

# Shapes of a bar
BOX, OPEN, ROUND, IBEAM, BARS, SCREEN = range(6)
# Patterns on its faces
(PLAIN, RIVETED, LATTICE, ZIGZAG, OVALS, BATTENS, NONE, WEB, SLOT, PICKETS, MESH, TIES, GRATE, RIBS, LEDS, EDGES, DIAMONDS, BOLTED, POSTS, WELDED, BOLTS, GRATING, TIMBER, STRIPS, GROOVE) = range(25)
# Levels of detail: how far away a bar is still drawn (metres at detail 1, set in Bridges.ts)
MAIN, BRACE, MINOR, FINE, CLOSE, TINY = range(6)
# What the light shows reach: trusses of the M Bridge, the north truss of the Harahan, cross bracing of the M Bridge,
# the light strip of Big River Crossing, and the hangers of the M Bridge
DARK, ARCH, NORTH, INNER, STRIP, ROPE, FENCE = range(7)
# Channels of the city a part belongs to
NO_CHANNEL, ROAD_CHANNEL, RAIL_CHANNEL = range(3)
# Materials of solid parts
CONCRETE, STONE, ROAD, ASPHALT, PLATE, PLANKS, ROOF, PAINTED, JOINT, CANVAS, GLASS, BARRIER, GLOBE = range(13)

FT = 0.3048


def unit(v):
    v = np.asarray(v, float)
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)


def octa(n):
    """Unit vectors to two numbers in -1..1, y up."""
    n = unit(n)
    n = n / np.abs(n).sum(-1, keepdims=True)
    x, z = n[..., 0], n[..., 2]
    sx, sz = np.where(x >= 0, 1.0, -1.0), np.where(z >= 0, 1.0, -1.0)
    low = n[..., 1] < 0
    return np.stack([np.where(low, (1 - np.abs(z)) * sx, x), np.where(low, (1 - np.abs(x)) * sz, z)], -1)


class Paints:
    """Colours by name. The table goes into the file header; bars and solids refer to it by number."""

    def __init__(self):
        self.names, self.rows = [], []

    def add(self, name, rgb, rough=0.55, metal=0.0, rust=0.2, chalk=0.3, red=0.0):
        """red: how far rust has turned what faces the sky."""
        self.names.append(name)
        self.rows.append([*(round(c / 255, 4) for c in rgb), rough, metal, rust, chalk, red])

    def __getitem__(self, name):
        return self.names.index(name)


class Steel:
    def __init__(self, paints):
        self.paints = paints
        self.parts = []
        self.zones = []  # origin, direction along, direction across: how a stretch of bridge is cut into blocks

    def zone(self, origin, along, across, bridge, channel=NO_CHANNEL):
        """Bars added from now on belong to a new stretch with these axes, to a bridge and to a channel of the city."""
        self.zones.append([*(np.asarray(v, float) for v in (origin, along, across)), channel, bridge])

    def bars(self, p0, p1, normal, w, d, shape=BOX, pat=(PLAIN, PLAIN, PLAIN), period=0.6, paint="", cls=MAIN, group=DARK, under=False, show=None):
        """Many bars at once. `normal` spans the width w; the depth d lies across it. `show` gives u0, v0, u1, v1 in the
        light show. `under`: a closed deck lies on the bar, so nobody above it can see it."""
        p0, p1 = np.atleast_2d(np.asarray(p0, float)), np.atleast_2d(np.asarray(p1, float))
        n = len(p0)
        if n == 0:
            return
        full = lambda v, t=float: np.broadcast_to(np.asarray(v, t), n).copy()
        a = unit(p1 - p0)
        m = np.broadcast_to(np.asarray(normal, float), (n, 3)).copy()
        m -= a * np.sum(a * m, 1, keepdims=True)
        weak = np.linalg.norm(m, axis=1) < 0.05
        if weak.any():
            alt = np.where(np.abs(a[weak][:, 1:2]) > 0.9, [[1.0, 0, 0]], UP)
            m[weak] = alt - a[weak] * np.sum(a[weak] * alt, 1, keepdims=True)
        rec = {
            "p0": p0, "p1": p1, "n": unit(m), "w": full(w), "d": full(d),
            "shape": full(shape, int), "paint": full(self.paints[paint], int), "cls": full(cls, int), "group": full(group, int),
            "pat": np.broadcast_to(np.asarray(pat, int), (n, 3)).copy(), "period": full(period),
            "show": np.zeros((n, 4)) if show is None else np.broadcast_to(np.asarray(show, float), (n, 4)).copy(),
            "lamp": np.zeros((n, 2)), "zone": np.full(n, len(self.zones) - 1), "under": full(under, int),
        }
        self.parts.append(rec)

    def path(self, points, normal, w, d, **k):
        p = np.asarray(points, float)
        self.bars(p[:-1], p[1:], normal, w, d, **k)

    def merged(self):
        return {k: np.concatenate([p[k] for p in self.parts]) for k in self.parts[0]}


class Solid:
    """Triangles with material, colour, and four texture numbers in metres."""

    def __init__(self, paints):
        self.paints = paints
        self.v, self.n, self.m, self.uv, self.i, self.size = [], [], [], [], [], []
        self.count = 0
        self.channel = NO_CHANNEL  # for everything added from now on
        self.show = 0  # 0 outside the light shows, else 1 + 254 x height between lower and top chord

    def raw(self, pos, nrm, uv, index, mat, paint, tint=0):
        pos = np.asarray(pos, float).reshape(-1, 3)
        k = len(pos)
        uv = np.asarray(uv, float).reshape(k, -1)
        if uv.shape[1] < 4:
            uv = np.hstack([uv, np.zeros((k, 4 - uv.shape[1]))])
        self.v.append(pos)
        self.n.append(unit(np.broadcast_to(np.asarray(nrm, float), (k, 3))))
        p = paint if isinstance(paint, int) else self.paints[paint]
        self.m.append(np.broadcast_to(np.array([mat | self.channel << 4, p, self.show]), (k, 3)))
        self.uv.append(uv)
        self.size.append(np.full(k, np.linalg.norm(np.ptp(pos, axis=0))))
        self.i.append(np.asarray(index, np.int64).reshape(-1) + self.count)
        self.count += k

    def grid(self, pos, uv, mat, paint, flip=False):
        """A patch of points (rows, columns, 3); normals from the patch itself."""
        pos = np.asarray(pos, float)
        r, c = pos.shape[:2]
        du = np.gradient(pos, axis=0) if r > 1 else np.zeros_like(pos)
        dv = np.gradient(pos, axis=1)
        nrm = np.cross(dv, du)
        k = np.arange(r * c).reshape(r, c)
        a, b, d, e = k[:-1, :-1], k[1:, :-1], k[:-1, 1:], k[1:, 1:]
        tri = np.stack([a, d, b, b, d, e], -1)
        if flip:
            nrm, tri = -nrm, tri[..., [0, 2, 1, 3, 5, 4]]
        self.raw(pos.reshape(-1, 3), nrm.reshape(-1, 3), np.asarray(uv, float).reshape(r * c, -1), tri, mat, paint)

    def quad(self, a, b, c, d, mat, paint, uv=None):
        """Corners counter-clockwise seen from outside."""
        p = np.array([a, b, c, d], float)
        n = np.cross(p[1] - p[0], p[3] - p[0])
        if uv is None:
            w, h = np.linalg.norm(p[1] - p[0]), np.linalg.norm(p[3] - p[0])
            uv = [[0, 0], [w, 0], [w, h], [0, h]]
        self.raw(p, n, uv, [0, 1, 2, 0, 2, 3], mat, paint)

    def box(self, center, x, y, z, mat, paint):
        """`center` of a box with half axes x, y, z (vectors, right handed)."""
        o, x, y, z = (np.asarray(v, float) for v in (center, x, y, z))
        for s, u, v in ((x, y, z), (y, z, x), (z, x, y)):
            self.quad(o + s - u - v, o + s + u - v, o + s + u + v, o + s - u + v, mat, paint)
            self.quad(o - s - v - u, o - s + v - u, o - s + v + u, o - s - v + u, mat, paint)

    def prism(self, ring0, ring1, mat, paint, top=True, bottom=False, smooth=None, u0=0.0, more=None, skip=()):
        """Joins two outlines (n, 3), listed counter-clockwise seen from above, lower one first. more: the third and
        fourth texture number of every point of the outline; skip: sides left open."""
        r0, r1 = np.asarray(ring0, float), np.asarray(ring1, float)
        n = len(r0)
        nxt = np.roll(np.arange(n), -1)
        s = np.r_[0, np.cumsum(np.linalg.norm(r0[nxt] - r0, axis=1))]
        e0, up = r0[nxt] - r0, r1 - r0
        fn = unit(np.cross(e0, (up + up[nxt]) / 2 + 1e-9 * UP))
        for i in range(n):
            if i in skip:
                continue
            j = nxt[i]
            a, b = fn[i], fn[i]
            if smooth is not None and smooth[i]:
                a = unit(fn[i] + fn[i - 1]) if smooth[i - 1] else fn[i]
                b = unit(fn[i] + fn[j]) if smooth[j] else fn[i]
            p = [r0[i], r0[j], r1[j], r1[i]]
            uv = [[u0 + s[i], r0[i][1]], [u0 + s[i + 1], r0[j][1]], [u0 + s[i + 1], r1[j][1]], [u0 + s[i], r1[i][1]]]
            if more is not None:
                uv = [[*x, *more[k]] for x, k in zip(uv, (i, j, j, i))]
            self.raw(p, [a, b, b, a], uv, [0, 1, 2, 0, 2, 3], mat, paint)
        fan = [[0, i, i + 1] for i in range(1, n - 1)]
        if top:
            self.raw(r1, UP, (r1 - r1.mean(0))[:, [0, 2]], fan, mat, paint)
        if bottom:
            self.raw(r0, -UP, (r0 - r0.mean(0))[:, [0, 2]], [f[::-1] for f in fan], mat, paint)

    def sweep(self, line, right, profile, mats, paint, uv_scale=1.0, caps=False, s=None, closed=False, flip=False, t_scale=1.0):
        """Carries a section along a line. profile: (points, 2) or (stations, points, 2) as right and up offsets,
        listed so that the outside is on the left when walking the profile seen from behind."""
        line, right = np.asarray(line, float), np.asarray(right, float)
        prof = np.asarray(profile, float)
        if prof.ndim == 2:
            prof = np.broadcast_to(prof, (len(line), *prof.shape))
        if closed:
            prof = np.concatenate([prof, prof[:, :1]], 1)
        pos = line[:, None] + right[:, None] * prof[..., :1] + UP * prof[..., 1:]
        if s is None:
            s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1))]
        if s[-1] - s[0] > 900:  # texture numbers stay below a thousand metres
            i = min(int(np.searchsorted(s, s[0] + 880)), len(s) - 2)
            q = prof[:, :-1] if closed else prof
            self.sweep(line[:i + 1], right[:i + 1], q[:i + 1], mats, paint, uv_scale, False, s[:i + 1] - s[0], closed, flip, t_scale)
            self.sweep(line[i:], right[i:], q[i:], mats, paint, uv_scale, False, s[i:] - s[i], closed, flip, t_scale)
            return
        t = np.concatenate([np.zeros((len(line), 1)), np.cumsum(np.linalg.norm(np.diff(prof, axis=1), axis=2), 1)], 1) * t_scale
        for k in range(prof.shape[1] - 1):
            m = mats[k] if isinstance(mats, (list, tuple)) else mats
            if m is None:
                continue
            p = paint[k] if isinstance(paint, (list, tuple)) else paint
            uv = np.stack([np.stack([s, t[:, k]], 1), np.stack([s, t[:, k + 1]], 1)], 1) * uv_scale
            self.grid(pos[:, k:k + 2], uv, m, p, flip)
        if caps:
            m = mats[0] if isinstance(mats, (list, tuple)) else mats
            p = paint[0] if isinstance(paint, (list, tuple)) else paint
            q = pos[:, :-1] if closed else pos
            for end, sign in ((0, 1), (-1, -1)):
                ring = q[end]
                nrm = unit(line[1] - line[0]) * -1 if end == 0 else unit(line[-1] - line[-2])
                fan = [[0, i, i + 1] for i in range(1, len(ring) - 1)]
                a = np.cross(ring[1] - ring[0], ring[2] - ring[0])
                if np.dot(a, nrm) < 0:
                    fan = [f[::-1] for f in fan]
                self.raw(ring, nrm, prof[end][:len(ring)], fan, m, p)

    def merged(self):
        lost = np.concatenate(self.v)[~np.isfinite(np.concatenate(self.n)).all(1)]
        assert not len(lost), f"{len(lost)} corners face nowhere, the first at {lost[0]}"
        pos, index = np.concatenate(self.v), np.concatenate(self.i)
        a, b, c = (pos[index.reshape(-1, 3)[:, i]] for i in range(3))
        flat = np.linalg.norm(np.cross(b - a, c - a), axis=1) < 2e-6  # a wedge that runs out to nothing
        return {
            "pos": pos, "nrm": np.concatenate(self.n), "mat": np.concatenate(self.m),
            "uv": np.concatenate(self.uv), "index": index.reshape(-1, 3)[~flat].ravel(), "size": np.concatenate(self.size),
        }


def lamp_light(points, lamps, decks, normal=None):
    """Illuminance in lux from lamps: x, y, z, candela and the height of the deck they stand on. Most are street lamps,
    which shine downwards; a sixth value marks a globe, which shines all round. What lies below the deck gets light only
    past the edges of the decks (a ground plan, east and north)."""
    p = np.asarray(points, float)
    e = np.zeros(len(p))
    for x, y, z, cd, floor, *globe in lamps:
        d = np.array([x, y, z]) - p
        r2 = np.sum(d * d, 1)
        near = r2 < 25 ** 2 if globe else (r2 < 75 ** 2) & (d[:, 1] > 0.3)
        if not near.any():
            continue
        r = np.sqrt(r2[near])
        c = d[near, 1] / r  # cosine from straight down
        beam = np.clip((c - 0.26) / 0.3, 0, 1) * (1 + 0.9 * (1 - c))  # full cut-off, throwing along the road
        lit = c if normal is None else np.clip(np.sum(d[near] / r[:, None] * normal[near], 1), 0, 1) * 0.75 + 0.18
        if globe:
            beam = np.ones(len(r))
            lit = beam * 0.8 if normal is None else np.clip(np.sum(d[near] / r[:, None] * normal[near], 1), 0, 1)
        q = p[near]
        low = np.nonzero(q[:, 1] < floor - 0.05)[0]
        if len(low):
            t = (y - floor) / (y - q[low, 1])
            beam[low[shapely.contains_xy(decks, x + (q[low, 0] - x) * t, -z - (q[low, 2] - z) * t)]] = 0
        e[near] += cd * beam * lit / np.maximum(r2[near], 4)
    return e


def lamp_code(e):
    return np.clip(np.sqrt(e / 60.0) * 255, 0, 255).round().astype(np.uint8)


STEP = 0.005  # metres per step of a bar's end points inside a block


BLOCK = 110.0  # metres of bridge drawn or skipped together


def pack_steel(rec, zones):
    """Sorts bars into blocks for culling, inside a block by level of detail and then across the bridge."""
    mid = (rec["p0"] + rec["p1"]) / 2
    o, along, across = (np.array([z[i] for z in zones])[rec["zone"]] for i in range(3))
    cell = lambda axis, size, base: np.floor(np.sum((mid - o) * axis, 1) / size + base).astype(int)
    block = rec["zone"] * 100000 + cell(along, BLOCK, 50) * 100 + cell(across, 2 * BLOCK, 5.5)
    ix = np.lexsort((np.sum((mid - o) * across, 1), rec["cls"], block))
    r = {k: v[ix] for k, v in rec.items()}
    block = block[ix]
    ids, start = np.unique(block, return_index=True)
    ends = np.r_[start[1:], len(block)]
    n = len(block)
    a, b = np.zeros((n, 3), np.uint16), np.zeros((n, 3), np.int16)
    table = []
    for i, j in zip(start, ends):
        lo = np.minimum(r["p0"][i:j], r["p1"][i:j]).min(0)
        hi = np.maximum(r["p0"][i:j], r["p1"][i:j]).max(0)
        base = np.floor(lo * 4) / 4
        if (hi - base).max() > 65535 * STEP or np.abs(r["p1"][i:j] - r["p0"][i:j]).max() > 32767 * STEP:
            raise ValueError("a block of steel is too large for its number format")
        a[i:j] = np.round((r["p0"][i:j] - base) / STEP)
        b[i:j] = np.round((r["p1"][i:j] - r["p0"][i:j]) / STEP)
        rad = np.linalg.norm(hi - lo) / 2 + 1.5
        side = zones[r["zone"][i]][2]
        table.append([*base.tolist(), *np.round((lo + hi) / 2, 2).tolist(), round(float(rad), 2), *np.round(side[[0, 2]], 4).tolist(), *np.bincount(r["cls"][i:j], minlength=6).tolist(), int(r["zone"][i])])
    oc = np.round(octa(r["n"]) * 32767).astype(np.int16)
    show = np.clip(r["show"], 0, 1)
    seed = (np.arange(n) * 97 + 13) % 251
    cols = [
        a[:, 0], a[:, 1], a[:, 2], b[:, 0], b[:, 1], b[:, 2], oc[:, 0], oc[:, 1],
        np.round(r["w"] * 1000).astype(np.uint16), np.round(r["d"] * 1000).astype(np.uint16),
        np.round(show[:, 0] * 65535).astype(np.uint16), np.round(show[:, 2] * 65535).astype(np.uint16),
        (r["shape"] | r["under"] << 3 | r["group"] << 4).astype(np.uint8), r["paint"].astype(np.uint8), (r["cls"] | np.clip(np.round(r["open"] * 31), 1, 31).astype(int) << 3).astype(np.uint8), seed.astype(np.uint8),
        (r["pat"][:, 0] | r["layer"] << 5).astype(np.uint8), r["pat"][:, 1].astype(np.uint8), r["pat"][:, 2].astype(np.uint8), np.clip(np.round(r["period"] / 0.02), 1, 255).astype(np.uint8),
        np.round(show[:, 1] * 255).astype(np.uint8), np.round(show[:, 3] * 255).astype(np.uint8), lamp_code(r["lamp"][:, 0]), lamp_code(r["lamp"][:, 1]),
    ]
    return table, b"".join(c.astype(c.dtype.newbyteorder("<")).tobytes() for c in cols), n


UV_STEP = 1 / 32


HIGH = 0.25  # metres per step of the height above ground


SMALL = 2.6  # metres across: parts that are under a pixel where the far set begins


def pack_solid(m, lamp, high, open_, cell=260.0):
    """high: metres above ground; open_: how much of the sky reaches a corner. Quantises per cell of ground plan so that positions keep 4 mm steps. Gusset plates and parts smaller than about
    two and a half metres come last in every cell: from afar they are left out."""
    pos, idx = m["pos"], m["index"].reshape(-1, 3)
    key = np.floor(pos[idx].mean(1)[:, [0, 2]] / cell).astype(int)
    code = (key[:, 0] + 512) * 1024 + key[:, 1] + 512
    out, table = [], []
    full = np.hstack([m["pos"], octa(m["nrm"]), m["mat"][:, :2], m["uv"], lamp[:, None].astype(float), np.clip(np.round(high / HIGH), 0, 255)[:, None], m["mat"][:, 2:], np.round(open_ * 15)[:, None] * 17])
    small = ((m["mat"][idx[:, 0], 0] & 15) == PLATE) | (m["size"][idx[:, 0]] < SMALL)
    for c in np.unique(code):
        here = code == c
        t = np.concatenate([idx[here & ~small], idx[here & small]]).reshape(-1)
        big = np.arange(len(t) // 3) < np.sum(here & ~small)
        used, inv = np.unique(t, return_inverse=True)
        q = full[used]
        lo = np.floor(q[:, :3].min(0) - 0.01)
        span = q[:, :3].max(0) - lo
        step = max(1 / 256, float(span.max()) / 65000)
        rows = np.hstack([np.round((q[:, :3] - lo) / step), np.round(q[:, 3:5] * 127), q[:, 5:7], np.round(q[:, 7:11] / UV_STEP), q[:, 11:]])
        rows[:, 7:11] = np.clip(rows[:, 7:11], -32767, 32767)
        uq, back = np.unique(rows, axis=0, return_inverse=True)
        tri = back[inv].reshape(-1, 3)
        flat = (tri[:, 0] == tri[:, 1]) | (tri[:, 1] == tri[:, 2]) | (tri[:, 0] == tri[:, 2])
        tri, coarse = tri[~flat], int(np.sum(big & ~flat)) * 3
        # order of first use keeps the index stream small
        first = np.full(len(uq), -1)
        flat = tri.reshape(-1)
        _, at = np.unique(flat, return_index=True)
        seq = flat[np.sort(at)]
        first[seq] = np.arange(len(seq))
        uq = uq[seq]
        ind = first[flat]
        c0, rad = (q[:, :3].max(0) + q[:, :3].min(0)) / 2, np.linalg.norm(span) / 2
        table.append([*lo.tolist(), step, len(uq), len(ind), *np.round(c0, 1).tolist(), round(float(rad), 1), coarse])
        d = np.diff(np.r_[0, ind])
        out.append((uq, d))
    cols = []
    allv = np.concatenate([u for u, _ in out])
    for k in range(3):
        cols.append(allv[:, k].astype("<u2").tobytes())
    for k in (3, 4):
        cols.append(allv[:, k].astype("i1").tobytes())
    for k in (5, 6):
        cols.append(allv[:, k].astype("u1").tobytes())
    for k in (7, 8, 9, 10):
        cols.append(allv[:, k].astype("<i2").tobytes())
    for k in (11, 12, 13, 14):
        cols.append(allv[:, k].astype("u1").tobytes())
    ind = np.concatenate([d for _, d in out]).astype("<i4")
    return table, b"".join(cols), ind.tobytes(), len(allv), len(ind)


def write_file(path, header, blobs):
    """gzip of: u32 length of the JSON header, the header, then the blobs, each starting on a multiple of four bytes."""
    off = 0
    body = []
    for name, b in blobs.items():
        pad = (-len(b)) % 4
        header.setdefault("at", {})[name] = [off, len(b)]
        body.append(b + b"\0" * pad)
        off += len(b) + pad
    h = json.dumps(header, separators=(",", ":")).encode()
    h += b" " * ((-len(h)) % 4)
    raw = struct.pack("<I", len(h)) + h + b"".join(body)
    data = gzip.compress(raw, 9, mtime=0)
    tmp = path.with_suffix(".tmp")
    tmp.write_bytes(data)
    tmp.replace(path)
    return len(raw), len(data)
