"""Binary street tiles. The reader is src/workers/roads.decode.ts; change both together.

Little endian, gzip. Header: magic 'MRD2', five floats (east, north, height of the origin, metres
per step in plan, metres per step in height), number of columns; then per column its type and length;
then the data. Type 0 holds bytes, type 1 holds 16-bit numbers as zig-zag differences (modulo 65536)
with all low bytes before all high bytes, which gzip likes.
"""
import gzip
import struct

import numpy as np

from common import gz

COLUMNS = """
piece.n piece.surface piece.flags piece.r piece.g piece.b piece.lane0 piece.laneWidth piece.laneCount piece.lines piece.from piece.to
station.x station.y station.h station.left station.right station.dl station.dr
line.kind line.a line.m line.b
poly.rings poly.surface poly.r poly.g poly.b poly.angle poly.flags ring.n vertex.x vertex.y vertex.h
kerb.n kerb.flags kerb.x kerb.y kerb.h kerb.rise
apron.n apron.x apron.y apron.h apron.drop
mark.n mark.kind mark.width mark.param mark.x mark.y mark.h
pier.x pier.y pier.h pier.top pier.size pier.angle
track.n track.kind track.x track.y track.h track.tilt
pole.x pole.y pole.h pole.kind pole.angle pole.tall
piece.phase
""".split()
BYTES = {"piece.surface", "piece.flags", "piece.r", "piece.g", "piece.b", "piece.laneWidth", "piece.laneCount", "piece.lines", "station.dl", "station.dr", "line.kind",
         "poly.rings", "poly.surface", "poly.r", "poly.g", "poly.b", "poly.angle", "poly.flags", "kerb.flags", "kerb.rise", "apron.drop", "mark.kind", "mark.width", "mark.param", "pier.size", "pier.angle", "track.kind", "track.tilt", "pole.kind", "pole.angle", "pole.tall"}


class Tile:
    def __init__(self, bounds, step, step_h=0.01):
        e0, n0, e1, n1 = bounds
        self.step, self.step_h = step, step_h
        m = (65535 * step - (e1 - e0)) / 2
        assert m > 10, "tile too large for its step"
        self.e, self.n = e0 - m, n0 - m
        self.cols = {c: [] for c in COLUMNS}
        self.low = 1e9

    def add(self, **k):
        for a, v in k.items():
            self.cols[a.replace("_", ".", 1)].append(np.atleast_1d(np.asarray(v, np.float64)))

    def xy(self, prefix, p, h):
        """Positions go in as metres; they are quantised when the tile is written."""
        p, h = np.atleast_2d(p), np.atleast_1d(h)
        self.cols[prefix + ".x"].append((p[:, 0] - self.e) / self.step)
        self.cols[prefix + ".y"].append((p[:, 1] - self.n) / self.step)
        self.cols[prefix + ".h"].append(np.asarray(h, np.float64))
        self.low = min(self.low, float(np.min(h)))

    def empty(self):
        return not any(self.cols[c] for c in ("piece.n", "poly.rings", "mark.n", "track.n", "kerb.n"))

    def write(self):
        y0 = np.floor(self.low) - 1
        cols = []
        for c in COLUMNS:
            v = np.concatenate(self.cols[c]) if self.cols[c] else np.zeros(0)
            if c.endswith(".h") or c == "pier.top":
                v = (v - y0) / self.step_h
            cols.append(np.round(v).astype(np.int64))
        return encode((self.e, self.n, y0, self.step, self.step_h), cols)


def encode(head, cols):
    """A finished tile from its origin, its steps and whole numbers for every column."""
    types, data = [], []
    for c, v in zip(COLUMNS, cols):
        assert len(v) == 0 or (v.min() >= 0 and v.max() <= (255 if c in BYTES else 65535)), (c, v.min(), v.max())
        if c in BYTES:
            types.append(struct.pack("<II", 0, len(v)))
            data.append(v.astype(np.uint8).tobytes())
        else:
            d = np.diff(np.r_[0, v]) & 0xFFFF
            d = np.where(d > 32767, d - 65536, d)
            z = np.where(d >= 0, d * 2, -d * 2 - 1).astype(np.uint16)
            types.append(struct.pack("<II", 1, len(v)))
            data.append((z & 255).astype(np.uint8).tobytes() + (z >> 8).astype(np.uint8).tobytes())
    return gz(struct.pack("<4s5fI", b"MRD2", *head, len(COLUMNS)) + b"".join(types) + b"".join(data))


def decode(raw):
    """What `encode` was given."""
    b = gzip.decompress(raw)
    magic, *head, count = struct.unpack("<4s5fI", b[:28])
    assert magic == b"MRD2" and count == len(COLUMNS)
    at, cols = 28 + 8 * count, []
    for kind, m in struct.iter_unpack("<II", b[28:at]):
        v = np.frombuffer(b, np.uint8, m * (1 + kind), at).astype(np.int64)
        at += len(v)
        if kind:
            z = v[:m] | v[m:] << 8
            v = np.cumsum(np.where(z & 1, -(z + 1) // 2, z // 2)) & 0xFFFF
        cols.append(v)
    return tuple(head), cols


def thin(v, tol):
    """Indices kept by Douglas-Peucker over many quantities at once; v is (n, k), tol one tolerance per column.
    The first two columns are the place in metres: between two kept points everything changes evenly along the way."""
    n = len(v)
    if n < 3:
        return np.arange(n)
    w = v / tol
    s = np.r_[0, np.cumsum(np.maximum(np.hypot(*np.diff(v[:, :2], axis=0).T), 1e-9))]
    keep = np.zeros(n, bool)
    keep[[0, -1]] = True
    todo = [(0, n - 1)]
    while todo:
        a, b = todo.pop()
        if b - a < 2:
            continue
        t = ((s[a + 1:b] - s[a]) / (s[b] - s[a]))[:, None]
        d = np.abs(w[a + 1:b] - (w[a] * (1 - t) + w[b] * t)).max(1)
        k = int(d.argmax())
        if d[k] > 1:
            m = a + 1 + k
            keep[m] = True
            todo += [(a, m), (m, b)]
    return np.flatnonzero(keep)
