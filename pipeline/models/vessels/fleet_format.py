"""The file all vessels travel in: every mesh in one pair of buffers, so that the page can draw the whole river at once.

After gunzip: 'MADV', length of the JSON head, the head, then byte planes. Vertices come in the order the triangles use
them. Positions and uv are differences to the vertex before, indices are distances below the highest index seen so far;
both make long runs of small numbers, which is what gzip likes. Read by src/world/vessels/format.ts.
"""

import json
import struct

import numpy as np

from common import gz

STEP = 1 / 400  # metres per unit; positions run from -81.92 to 81.92 m
BASE = 32768


def zigzag(values):
    """Differences modulo 65536, small ones of either sign first."""
    d = np.diff(values.astype(np.int64), prepend=0)
    d = (d + 32768) % 65536 - 32768
    return ((d << 1) ^ (d >> 63)).astype(np.uint16)


def planes(words):
    return [(words & 255).astype(np.uint8), (words >> 8).astype(np.uint8)]


def flatten(mesh, coarse):
    """One mesh as integer columns, shared vertices merged, in the order of first use."""
    p, n = np.concatenate(mesh.p), np.concatenate(mesh.n)
    c, g = np.concatenate(mesh.c), np.concatenate(mesh.g)
    uv, idx = np.concatenate(mesh.uv), np.concatenate(mesh.i).reshape(-1)
    nn = n / np.maximum(np.abs(n).sum(1, keepdims=True), 1e-9)
    fold = nn[:, 1] < 0
    ox = np.where(fold, (1 - np.abs(nn[:, 2])) * np.where(nn[:, 0] >= 0, 1, -1), nn[:, 0])
    oz = np.where(fold, (1 - np.abs(nn[:, 0])) * np.where(nn[:, 2] >= 0, 1, -1), nn[:, 2])
    q = np.round(np.round(p[:, :3] / coarse) * coarse / STEP) + BASE
    rec = np.concatenate([q, p[:, 3:4], np.round(ox * 127)[:, None] + 128, np.round(oz * 127)[:, None] + 128, np.clip(np.round(c), 0, 255), g, np.clip(np.round(uv * 32), 0, 65535)], 1).astype(np.int64)
    uniq, inv = np.unique(rec, axis=0, return_inverse=True)
    tri = inv.reshape(-1)[idx].reshape(-1, 3)
    tri = tri[(tri[:, 0] != tri[:, 1]) & (tri[:, 1] != tri[:, 2]) & (tri[:, 0] != tri[:, 2])].reshape(-1)
    order, first = np.unique(tri, return_index=True)
    order = order[np.argsort(first)]
    place = np.empty(len(uniq), np.int64)
    place[order] = np.arange(len(order))
    return uniq[order], place[tri]


def save_fleet(path, meshes, about):
    """meshes: (name, MeshBuilder, metres of rounding). Writes the file and prints what each one costs."""
    table, columns, codes = [], [], []
    for name, mesh, coarse in meshes:
        v, i = flatten(mesh, coarse)
        top = np.maximum.accumulate(np.r_[0, i + 1])[:-1]
        codes.append((top - i).astype(np.uint16))
        columns.append(v)
        table.append([name, len(v), len(i)])
    v = np.concatenate(columns)
    out = []
    for k in range(3):
        out += planes(zigzag(v[:, k]))
    out += [v[:, k].astype(np.uint8) for k in range(3, 14)]
    for k in (14, 15):
        out += planes(zigzag(v[:, k]))
    out += planes(np.concatenate(codes))
    head = json.dumps({"meshes": table, **about}, separators=(",", ":")).encode()
    head += b" " * (-len(head) % 4)
    data = gz(struct.pack("<4sI", b"MADV", len(head)) + head + b"".join(p.tobytes() for p in out))
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    print(f"{path.name}: {len(meshes)} meshes, {len(v)} vertices, {sum(len(c) for c in codes) // 3} triangles, {len(data) / 1000:.0f} KB")
