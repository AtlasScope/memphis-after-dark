"""Writer for building tiles. The matching reader is src/workers/buildings.decode.ts.

A tile is a set of columns, each kind of number on its own, so that gzip finds the repetition. Every building has a
frame of its own (origin, direction u) in which walls run along the axes, which keeps the numbers small:

  header   u32 magic, then the counts: buildings, blocks, parts, rings, corners, units, extras, colours
  colours  r, g, b of every wall, trim and accent colour used in the tile
  building origin, base height, entrance height, direction, shape, looks (see COLUMNS in encode_tile)
  block    a rectangle with a roof, for houses:   du, dv, hu, hv, kind | hips << 3 | role << 5, eave, slope
  part     a polygon with a level or tilted roof: rings, height at its first corner, slope along u and v, parapet
  corner   u, v, role of the wall that starts here, ground height there
  unit     a box, drum, chimney, spire or dome on a roof
  extra    windows and colours of single buildings studied from photographs
"""
import struct

import numpy as np

from common import gz, tile_bounds, tile_size

MAGIC = 0x32444C42  # "BLD2"
# Buildings may hang over the edge of their tile, so coordinates cover a wider square.
BLEED = {"near": 0.3, "far": 0.125}
STEP = 0.05  # metres per unit inside a building
Z_OFFSET = -40.0
FIRST_YEAR = 1800

BLOCKS, PARTS, TANK = 0, 1, 2
MEASURED, EXACT_YEAR, NAMED, GENERATOR, OLD_TOWN, FINE = 4, 8, 16, 32, 64, 128
# What a wall looks at. Hidden walls are not drawn; a party wall shows above its neighbour's roof.
INNER, FRONT, STREET, YARD, ALLEY, PARTY, HIDDEN = range(7)
# Roles of the blocks of a house.
BODY, PORCH, DORMER, CARPORT = range(4)
BOX, DRUM, CHIMNEY, SPIRE, DOME, PENTHOUSE, MAST = range(7)


def _planes(a):
    a = np.asarray(a, np.int64).astype(np.uint32) & 0xFFFF
    return (a & 255).astype(np.uint8).tobytes() + (a >> 8).astype(np.uint8).tobytes()


def _delta(a):
    """Steps from one value to the next, zig-zag coded so that small steps either way are small numbers."""
    a = np.asarray(a, np.int64)
    d = np.diff(a, prepend=0)
    d = ((d + 32768) & 0xFFFF) - 32768
    return _planes((d << 1) ^ (d >> 63))


def _zig(a):
    a = np.asarray(a, np.int64)
    return _planes((a << 1) ^ (a >> 63))


def _u8(a):
    return np.clip(np.asarray(a, np.int64), 0, 255).astype(np.uint8).tobytes()


def _i8(a):
    return (np.clip(np.asarray(a, np.int64), -127, 127) & 255).astype(np.uint8).tobytes()


def _q(v, step=STEP):
    return np.round(np.asarray(v, float) / step).astype(np.int64)


class Palette:
    """Up to 256 colours; later ones fall back to the nearest already there."""

    def __init__(self):
        self.at, self.list = {}, []

    def __call__(self, c):
        c = tuple(int(np.clip(v, 0, 255)) for v in c)
        i = self.at.get(c)
        if i is None:
            if len(self.list) < 256:
                i = len(self.list)
                self.list.append(c)
            else:
                i = int(np.argmin(((np.array(self.list) - c) ** 2).sum(1)))
            self.at[c] = i
        return i


def encode_tile(buildings, level, x, y, set_name):
    """
    buildings: list of dicts with
      c (east, north), ang (radians, 0 to pi / 2), base, floor0 (entrance above base), form, flags, tilt (du, dv)
      kind, use, wall, trim, accent, roof (r, g, b), wallmat, roofmat, year, floor, ground, front (bits), cell
      blocks: rows (u0, v0, u1, v1, kind, hips, eave above base, slope, role)
      parts:  dicts (rings [[(u, v, role, ground above base)]], z above base at the first corner, b, c, lip)
      units:  dicts (u, v, z above base, hu, hv, h, kind)
      extra:  None or a dict of overrides
    """
    s = tile_size(level)
    b0 = tile_bounds(level, x, y)
    m = BLEED[set_name] * s
    unit = (s + 2 * m) / 65535
    B = buildings
    pal = Palette()
    ox = np.clip(np.round((np.array([b["c"][0] for b in B]) - (b0[0] - m)) / unit), 0, 65535)
    oy = np.clip(np.round((np.array([b["c"][1] for b in B]) - (b0[1] - m)) / unit), 0, 65535)
    blocks = np.array([r for b in B for r in b["blocks"]], float).reshape(-1, 9)
    parts = [p for b in B for p in b["parts"]]
    rings = [r for p in parts for r in p["rings"]]
    corners = np.array([q for r in rings for q in r], float).reshape(-1, 4)
    units = [q for b in B for q in b["units"]]
    extras = [(i, b["extra"]) for i, b in enumerate(B) if b.get("extra")]
    wall, trim, accent = [[pal(b[k]) for b in B] for k in ("wall", "trim", "accent")]
    roof = np.array([b["roof"] for b in B], np.int64).reshape(-1, 3)
    for _, e in extras:
        e["_frame"], e["_glass"] = pal(e.get("frame", (110, 108, 102))), pal(e.get("glass", (40, 46, 50)))
    out = [struct.pack("<9I", MAGIC, len(B), len(blocks), len(parts), len(rings), len(corners), len(units), len(extras), len(pal.list)), np.array(pal.list, np.uint8).tobytes()]
    ang = np.array([b["ang"] for b in B])
    out += [
        _delta(ox),
        _delta(oy),
        _delta(_q([b["base"] - Z_OFFSET for b in B])),
        _u8(_q([b["floor0"] for b in B], 0.1)),
        _planes(np.clip(np.round(ang / (np.pi / 2) * 65535), 0, 65535)),
        _u8([b["form"] | b["flags"] for b in B]),
        _u8([len(b["blocks"]) + len(b["parts"]) for b in B]),
        _u8([len(b["units"]) for b in B]),
        _u8([b["kind"] for b in B]),
        _u8([b["use"] for b in B]),
        _u8(wall),
        _u8(trim),
        _u8(accent),
        _u8([b["wallmat"] | b["roofmat"] << 4 for b in B]),
        _u8(roof[:, 0]),
        _u8(roof[:, 1]),
        _u8(roof[:, 2]),
        _u8([b["year"] - FIRST_YEAR if b["year"] else 0 for b in B]),
        _u8(_q([b["floor"] for b in B])),
        _u8(_q([b["ground"] for b in B])),
        _u8([b["front"] for b in B]),
        _i8(_q([b["tilt"][0] for b in B], 1 / 250)),
        _i8(_q([b["tilt"][1] for b in B], 1 / 250)),
        _u8([b.get("cell", 0) for b in B]),
    ]
    cu, cv = (blocks[:, 0] + blocks[:, 2]) / 2, (blocks[:, 1] + blocks[:, 3]) / 2
    out += [
        _zig(_q(cu)),
        _zig(_q(cv)),
        _planes(np.maximum(_q((blocks[:, 2] - blocks[:, 0]) / 2), 1)),
        _planes(np.maximum(_q((blocks[:, 3] - blocks[:, 1]) / 2), 1)),
        _u8(blocks[:, 4] + blocks[:, 5] * 8 + blocks[:, 8] * 32),
        _planes(np.maximum(_q(blocks[:, 6]), 0)),
        _u8(np.round(blocks[:, 7] * 150)),
    ]
    out += [
        _u8([len(p["rings"]) for p in parts]),
        _zig(_q([p["z"] for p in parts])),
        _i8(_q([p["b"] for p in parts], 0.01)),
        _i8(_q([p["c"] for p in parts], 0.01)),
        _u8(_q([p["lip"] for p in parts])),
        _planes([len(r) for r in rings]),
        _delta(_q(corners[:, 0])),
        _delta(_q(corners[:, 1])),
        _u8(corners[:, 2]),
        _u8(_q(corners[:, 3], 0.1)),
    ]
    out += [
        _zig(_q([q["u"] for q in units])),
        _zig(_q([q["v"] for q in units])),
        _planes(np.maximum(_q([q["z"] for q in units]), 0)),
        _u8(np.maximum(_q([q["hu"] for q in units], 0.1), 1)),
        _u8(np.maximum(_q([q["hv"] for q in units], 0.1), 1)),
        _u8(np.maximum(_q([q["h"] for q in units], 0.1), 1)),
        _u8([q["kind"] for q in units]),
    ]
    share = lambda e, k, d: int(np.clip(round(e.get(k, d) * 255), 0, 255))
    out += [
        _planes([i for i, _ in extras]),
        _u8(_q([e.get("bay", 0) for _, e in extras])),
        _u8([share(e, "w", 0) for _, e in extras]),
        _u8([share(e, "h", 0) for _, e in extras]),
        _u8([e.get("window", 255) for _, e in extras]),
        _u8([e["_frame"] for _, e in extras]),
        _u8([e["_glass"] for _, e in extras]),
        _u8([e.get("street", 255) for _, e in extras]),
        _u8([e.get("night", 0) for _, e in extras]),
    ]
    return gz(b"".join(out))


def sample():
    """Five small buildings for tests/buildings.test.ts: a house with a porch, a shop with two roof levels, a tank, a ring, a wide shallow hip."""
    ring = lambda u0, v0, u1, v1, roles, g=0.0: [(u0, v0, roles[0], g), (u1, v0, roles[1], g), (u1, v1, roles[2], g), (u0, v1, roles[3], g)]
    usual = dict(floor0=0.0, tilt=(0.0, 0.0), use=0, wall=(150, 100, 90), trim=(220, 215, 205), accent=(60, 40, 36), roof=(110, 105, 100), wallmat=0, roofmat=0, year=1925, floor=3.0, ground=0.0, front=3, blocks=[], parts=[], units=[], flags=MEASURED)
    house = dict(usual, c=(100.0, 200.0), ang=0.3, base=20.0, floor0=0.6, form=BLOCKS, kind=2, front=3 | 1 << 4, blocks=[(-4.0, -7.0, 4.0, 7.0, 1, 1, 3.6, 0.5, BODY), (-3.5, -9.4, 3.5, -7.0, 4, 0, 3.0, 0.15, PORCH)], units=[dict(u=1.5, v=2.0, z=5.0, hu=0.4, hv=0.3, h=1.4, kind=CHIMNEY)])
    tall = dict(rings=[ring(-6, -10, 6, 5, (FRONT, YARD, INNER, PARTY))], z=12.0, b=0.0, c=0.0, lip=0.8)
    low = dict(rings=[ring(-6, 5, 6, 15, (INNER, YARD, ALLEY, PARTY))], z=5.0, b=0.0, c=0.0, lip=0.3)
    shop = dict(usual, c=(300.0, 300.0), ang=0.0, base=15.0, form=PARTS, kind=11, use=2, roofmat=1, ground=4.3, floor=3.8, flags=MEASURED | OLD_TOWN | EXACT_YEAR | NAMED, parts=[tall, low], units=[dict(u=0.0, v=0.0, z=12.0, hu=1.5, hv=1.0, h=2.0, kind=BOX)], extra=dict(bay=3.0, w=0.5, h=0.6, street=1, glass=(40, 46, 50)))
    tank = dict(usual, c=(500.0, 500.0), ang=0.0, base=10.0, form=TANK, kind=28, use=3, year=0, blocks=[(-9.0, -9.0, 9.0, 9.0, 7, 0, 12.0, 0.2, BODY)])
    court = [(q[0], q[1], q[2], q[3]) for q in reversed(ring(-5, -5, 5, 5, (INNER,) * 4))]
    block = dict(usual, c=(700.0, 640.0), ang=1.2, base=30.0, form=PARTS, kind=22, use=8, roofmat=1, parts=[dict(rings=[ring(-15, -15, 15, 15, (FRONT, STREET, YARD, YARD)), court], z=16.0, b=0.0, c=0.0, lip=1.0)])
    row = dict(usual, c=(900.0, 300.0), ang=0.0, base=12.0, form=BLOCKS, kind=17, use=8, blocks=[(-4.0, -20.0, 5.0, 20.0, 0, 1, 3.0, 0.5, BODY)])
    return encode_tile([house, shop, tank, block, row], 6, 32, 32, "near")


if __name__ == "__main__":
    import sys

    open(sys.argv[1], "wb").write(sample())  # python pipeline/building_format.py tests/fixtures/buildings.bin
