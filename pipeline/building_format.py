"""Writer for building tiles. The matching reader is src/workers/buildings.decode.ts."""
import struct

import numpy as np

from common import gz, tile_bounds, tile_size

Z_OFFSET, Z_SCALE = -40.0, 0.02
# Buildings may hang over the edge of their tile, so coordinates cover a wider square.
BLEED = {"near": 0.3, "far": 0.125}

HOUSE, MASONRY, FRAME, CURTAIN, RIBBON, SHED, GARAGE, BLANK, FLATS = range(9)
USE = dict(house=0, office=1, retail=2, warehouse=3, civic=4, hotel=5, hospital=6, church=7, flats=8, garage=9, school=10)
POLY_ROOF, POLY_PARAPET = 1, 2
GABLE, HIP, SHED_ROOF = 0, 1, 3


def zq(z):
    return int(np.clip(round((z - Z_OFFSET) / Z_SCALE), 0, 65535))


def _delta(a):
    a = np.asarray(a, np.int32)
    d = np.diff(a, prepend=0)
    d = ((d + 32768) & 0xFFFF) - 32768  # wrap, so every step fits in 16 bits
    u = ((d << 1) ^ (d >> 31)).astype(np.uint32) & 0xFFFF
    return (u & 255).astype(np.uint8).tobytes() + (u >> 8).astype(np.uint8).tobytes()


def _u16(a):
    a = np.asarray(a, np.uint16)
    return (a & 255).astype(np.uint8).tobytes() + (a >> 8).astype(np.uint8).tobytes()


def _u8(a):
    return np.asarray(a, np.uint8).tobytes()


def encode_tile(buildings, level, x, y, kind):
    """
    buildings: list of dicts, most prominent first:
      base, top              metres above gauge zero
      style, use, color (r,g,b 0..255 sRGB), trim (r,g,b), floor (m), bay (m), win (w, h shares 0..1), ground 0..2, flags
      polys: [dict(rings=[[(e, n), ...], ...], z0, z1, flags)]   outer ring counter-clockwise, holes clockwise
      cell                   in far tiles: which of the 4 x 4 near tiles inside owns the building, x | y << 2
      roofs: [dict(c=(e, n), hl, hw, angle (radians, direction of the ridge), eave, ridge, type, hip 0..1)]
    """
    s = tile_size(level)
    b = tile_bounds(level, x, y)
    m = BLEED[kind] * s
    e0, n0, unit = b[0] - m, b[1] - m, (s + 2 * m) / 65535

    def q(v, o):
        return int(np.clip(round((v - o) / unit), 0, 65535))

    pz0, pz1, pf, pr, rs, px, py, rf = [], [], [], [], [], [], [], []
    for d in buildings:
        for p in d["polys"]:
            pz0.append(zq(p["z0"]))
            pz1.append(zq(p["z1"]))
            pf.append(p["flags"])
            pr.append(len(p["rings"]))
            for ring in p["rings"]:
                rs.append(len(ring))
                for e, n in ring:
                    px.append(q(e, e0))
                    py.append(q(n, n0))
        for r in d["roofs"]:
            ang = r["angle"] % np.pi
            rf.append([q(r["c"][0], e0), q(r["c"][1], n0), round(r["hl"] / unit), round(r["hw"] / unit), round(ang / np.pi * 65535), zq(r["eave"]), zq(r["ridge"]), r["type"] | (int(np.clip(r.get("hip", 0), 0, 1) * 255) << 8)])
    n = len(buildings)
    col = np.array([d["color"] for d in buildings], np.uint8).reshape(-1)
    trim = np.array([d["trim"] for d in buildings], np.uint8).reshape(-1)
    dm = lambda v: int(np.clip(round(v * 10), 1, 255))
    out = [
        struct.pack("<IIIIII", 0x4244414D, n, len(pz0), len(rs), len(px), len(rf)),
        _u16([zq(d["base"]) for d in buildings]),
        _u16([zq(d["top"]) for d in buildings]),
        _u8([d["style"] for d in buildings]),
        _u8([d["use"] for d in buildings]),
        _u8(col),
        _u8(trim),
        _u8([dm(d["floor"]) for d in buildings]),
        _u8([dm(d["bay"]) for d in buildings]),
        _u8([int(np.clip(d["win"][0], 0, 1) * 255) for d in buildings]),
        _u8([int(np.clip(d["win"][1], 0, 1) * 255) for d in buildings]),
        _u8([d["ground"] for d in buildings]),
        _u8([d["flags"] for d in buildings]),
        _u8([len(d["polys"]) for d in buildings]),
        _u8([len(d["roofs"]) for d in buildings]),
        _u8([d.get("cell", 0) for d in buildings]),
        _u16(pz0),
        _u16(pz1),
        _u8(pf),
        _u8(pr),
        _u16(rs),
        _delta(px),
        _delta(py),
        _u16(np.array(rf, np.int64).reshape(-1) if rf else []),
    ]
    return gz(b"".join(out))
