"""Finds the lamps in the published models of buildings, parks and squares, so that they light the ground around them.

    python pipeline/lamp_scan.py     lists how many each area has

A lamp is a small piece of LAMP material that goes on with the street lamps, two to seven and a half metres above the ground.
pipeline/lights.py adds them to its own; the posts are part of the models and are not drawn twice.
"""
import gzip
import json
import struct

import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree

from common import OUT
from mesh_format import LAMP, WITH_LAMPS

# These draw the glare of their lamps themselves and hand over lists, see listed() in lights.py.
OTHERS = ("grid.", "colossus.", "airport", "air", "towers.december")


def meshes(path):
    """Yields name, positions, materials, glow bytes and triangles of a bundle written by mesh_format.py, in both its forms."""
    raw = path.read_bytes()
    raw = gzip.decompress(raw) if raw[:2] == b"\x1f\x8b" else raw
    at = 8
    for _ in range(struct.unpack_from("<I", raw, 4)[0]):
        size = raw[at]
        name = raw[at + 1 : at + 1 + size].decode()
        at += 1 + size
        nv, ni, form = struct.unpack_from("<IIB", raw, at)
        *low, scale = struct.unpack_from("<4f", raw, at + 9)
        at += 26 + 96 * raw[at + 25]

        def number(rows, size):
            nonlocal at
            a = np.frombuffer(raw, np.uint8, rows * size, at).reshape(size, rows).astype(np.int64)
            at += rows * size
            return sum(a[k] << (8 * k) for k in range(size))

        planes = []
        for size, width in ((2, 4), (1, 4), (1, 4), (1, 4), (2, 2)):  # position, normal, colour, glow, uv
            if form < 2:
                planes.append(np.frombuffer(raw, "<u2" if size == 2 else "u1", nv * width, at).reshape(nv, width).astype(np.int64))
                at += nv * width * size
                continue
            steps = [number(nv, size) for _ in range(width)]
            if size == 2:
                steps = [(z >> 1) ^ -(z & 1) for z in steps]
            planes.append(np.stack([np.cumsum(z) & (0xFFFF if size == 2 else 0xFF) for z in steps], 1))
        if form < 2:
            index = np.frombuffer(raw, "<u4" if form else "<u2", ni, at).astype(np.int64)
            at += ni * (4 if form else 2)
        else:
            back = number(ni, 4)
            index = np.r_[0, np.cumsum(back == 0)[:-1]] - back
        yield name, planes[0][:, :3] * scale + low, planes[2][:, 3], planes[3], index.reshape(-1, 3)


def pieces(p, glow, tri):
    """Connected pieces of glowing surface: middle, extent, area and what they send out in thousands of lumens."""
    corner = np.unique(np.round(p * 50).astype(np.int64), axis=0, return_inverse=True)[1].reshape(-1)[tri]
    a, b = np.r_[corner[:, 0], corner[:, 1]], np.r_[corner[:, 1], corner[:, 2]]
    m = corner.max() + 1
    part = connected_components(coo_matrix((np.ones(len(a)), (a, b)), shape=(m, m)), directed=False)[1][corner[:, 0]]
    v = p[tri]
    area = np.linalg.norm(np.cross(v[:, 1] - v[:, 0], v[:, 2] - v[:, 0]), axis=1) / 2
    kcd = 10.0 ** ((glow[tri[:, 0], 0] - 1) / 254 * 6 - 5)
    for k in np.unique(part):
        w = part == k
        if area[w].sum() > 0.02:
            yield (v[w].mean(1) * area[w][:, None]).sum(0) / area[w].sum(), np.ptp(v[w].reshape(-1, 3), axis=0).max(), area[w].sum(), np.pi * (kcd * area)[w].sum()


def glowing():
    """Rows of east, north, scene height, thousands of lumens and number of the area, and the names of the areas."""
    rows, names = [], []
    for f in sorted((OUT / "models").glob("*.area.json")):
        name = f.name[: -len(".area.json")]
        if (name + ".").startswith(OTHERS):
            continue
        at = {m["name"]: m["at"] for m in json.loads(f.read_text())["meshes"]}
        names.append(name)
        for path in (f.with_name(name + ".bin"), f.with_name(name + ".fine.bin")):
            for mesh, p, mat, glow, tri in meshes(path) if path.exists() else ():
                on = (mat == LAMP) & (glow[:, 0] > 0) & (glow[:, 1] == WITH_LAMPS)
                tri = tri[on[tri].all(1)]
                if mesh not in at or not len(tri):
                    continue
                used, tri = np.unique(tri, return_inverse=True)
                e, y, n = at[mesh]
                rows += [(e + c[0], n - c[2], y + c[1], klm, len(names) - 1) for c, size, area, klm in pieces(p[used], glow[used], tri.reshape(-1, 3)) if size < 1.2 and area > 0.1]
    a = np.array(rows, float).reshape(-1, 5)
    # Several globes on one post are one lamp.
    pairs = cKDTree(a[:, :3]).query_pairs(1.1, output_type="ndarray")
    post = connected_components(coo_matrix((np.ones(len(pairs)), pairs.T), shape=(len(a), len(a))), directed=False)[1] if len(a) else np.zeros(0, int)
    light = np.bincount(post, a[:, 3])
    mean = lambda k: np.bincount(post, a[:, k] * a[:, 3]) / light
    return np.c_[mean(0), mean(1), mean(2), light, np.round(mean(4))], names


if __name__ == "__main__":
    a, names = glowing()
    for k, name in enumerate(names):
        q = a[a[:, 4] == k]
        if len(q):
            print(f"{name:18s} {len(q):4d} lamps, {np.median(q[:, 3]):5.1f} klm")
