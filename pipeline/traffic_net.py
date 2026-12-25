"""Reads the published street network the way src/city/network.ts does, for everything that is counted or routed on it."""
import functools
import gzip
import hashlib
import json
import struct

import numpy as np

from common import OUT

CLASSES = "motorway motorway_link trunk trunk_link primary primary_link secondary secondary_link tertiary tertiary_link unclassified residential living_street service alley driveway parking_aisle busway pedestrian".split()
CODE = {name: k for k, name in enumerate(CLASSES)}
THROUGH, LEFT, RIGHT, BACK, ON = range(5)
FREE, SIGNAL, STOP, YIELD = range(4)
MPH = 0.44704


def columns(path):
    """Directory and columns of a file of numbers ('MNT1'), see src/city/network.ts."""
    data = gzip.decompress(path.read_bytes())
    assert data[:4] == b"MNT1", path
    size = struct.unpack_from("<I", data, 4)[0]
    info = json.loads(data[8 : 8 + size])
    at, cols = 8 + size, {}
    for name, wide, count, scale in info.pop("columns"):
        raw = np.frombuffer(data, np.uint8, count * (wide or 1), at)
        at += len(raw)
        if wide:
            z = sum(raw[k * count : (k + 1) * count].astype(np.int64) << (8 * k) for k in range(wide))
            cols[name] = np.cumsum(np.where(z & 1, -(z >> 1) - 1, z >> 1)) * scale
        else:
            cols[name] = raw.astype(np.int64) * scale
    return info, cols


def whole(v):
    return np.round(v).astype(np.int64)


def starts(count):
    return np.r_[0, np.cumsum(whole(count))]


class Net:
    """Streets, lanes and links with their geometry. Numbers are those of the browser."""

    def __init__(self, path=OUT / "roads" / "network.bin"):
        self.info, c = columns(path)
        self.c = c
        self.names = self.info["names"]
        self.point = starts(c["street.points"])
        self.xyz = np.c_[c["point.x"], c["point.y"], c["point.h"]]
        self.cls = whole(c["street.class"])
        self.mph = c["street.mph"]
        self.flags = whole(c["street.flags"])
        self.name = whole(c["street.name"])
        self.street = whole(c["lane.street"])
        self.back = whole(c["lane.back"]) == 1
        self.kind = whole(c["lane.kind"])
        self.control = whole(c["lane.control"])
        self.signal = whole(c["lane.signal"]) - 1
        self.axis = whole(c["lane.axis"])
        self.first = starts(c["lane.links"])
        self.frm = np.repeat(np.arange(len(self.street)), whole(c["lane.links"]))
        self.to = whole(c["link.to"])
        self.turn = whole(c["link.turn"])
        self.streets, self.lanes, self.links = len(self.cls), len(self.street), len(self.to)
        step = np.r_[0, np.hypot(*np.diff(self.xyz[:, :2], axis=0).T)]
        step[self.point[:-1]] = 0
        self.along = np.cumsum(step)
        self.length = self.along[self.point[1:] - 1] - self.along[self.point[:-1]]
        self.lane_length = np.maximum(self.length[self.street] - whole(c["lane.first"] * 100) / 100 - whole(c["lane.last"] * 100) / 100, 0.5)

    def fingerprint(self):
        """Changes whenever lanes or links are numbered anew, so that the browser notices when a table belongs to another network."""
        h = hashlib.sha256()
        for v in (self.street, self.first, self.to):
            h.update(v.astype("<i4").tobytes())
        return h.hexdigest()[:12]

    def line(self, street):
        return self.xyz[self.point[street] : self.point[street + 1]]

    def at(self, street, share):
        """Point and direction at a share of the length of streets (arrays)."""
        street = np.asarray(street)
        s = self.along[self.point[street]] + share * self.length[street]
        k = np.clip(np.searchsorted(self.along, s, "right") - 1, self.point[street], self.point[street + 1] - 2)
        a, b = self.xyz[k], self.xyz[k + 1]
        d = np.hypot(*(b - a)[:, :2].T)
        f = np.clip((s - self.along[k]) / np.maximum(d, 1e-6), 0, 1)[:, None]
        return a + (b - a) * f, (b - a)[:, :2] / np.maximum(d, 1e-6)[:, None]

    def is_class(self, *names):
        return np.isin(self.cls, [CODE[n] for n in names])


@functools.lru_cache(1)
def net():
    return Net()


def write_columns(path, info, cols):
    """Writes numbers so that src/city/network.ts `readColumns` can read them. cols: (name, values, scale)."""
    from common import gz

    head, body = [], []
    for name, values, scale in cols:
        v = np.round(np.asarray(values, np.float64) / scale).astype(np.int64)
        if len(v) == 0 or (v.min() >= 0 and v.max() < 256):
            head.append([name, 0, len(v), scale])
            body.append(v.astype(np.uint8).tobytes())
            continue
        d = np.diff(np.r_[0, v])
        z = np.where(d >= 0, d * 2, -d * 2 - 1).astype(np.uint32)
        n = 1 if z.max() < 256 else 2 if z.max() < 65536 else 3 if z.max() < 1 << 24 else 4
        head.append([name, n, len(v), scale])
        body += [((z >> (8 * k)) & 255).astype(np.uint8).tobytes() for k in range(n)]
    text = json.dumps(dict(info, columns=head), separators=(",", ":"), ensure_ascii=False).encode()
    data = gz(struct.pack("<4sI", b"MNT1", len(text)) + text + b"".join(body))
    path.parent.mkdir(parents=True, exist_ok=True)
    path.with_suffix(".part").write_bytes(data)
    path.with_suffix(".part").replace(path)
    print(f"{path.name}: {len(data) / 1e3:.0f} kB", flush=True)
