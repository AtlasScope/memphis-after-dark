"""The file of all vehicles, public/data/models/vehicles.bin, read by src/workers/traffic.decode.ts.

gzip of 'MADT', length of the JSON head, the head, then byte planes over all meshes: positions (3 x u16, zigzag of the
step from the vertex before, low bytes then high bytes), normals (2 x u8 steps), look (u16 row of the palette, steps),
corners (u16, how far below the next new vertex). Every model stands on the road (y = 0) with its nose towards -z and
its middle at the origin.
"""
import json
import struct
from pathlib import Path

import numpy as np

from common import gz

from . import build as models_

OUT = Path(__file__).resolve().parents[3] / "public/data/models/vehicles.bin"
STEP = 1 / 2500
MODELS = models_.CARS + ("police", "tractor") + models_.TRAILERS + ("boxtruck", "dump", "parcel", "citybus", "schoolbus", "ambulance", "motorcycle", "carriage", "pedicab")


def packed(b):
    """Unique corners of one mesh and its triangles in the order of first use."""
    p, n = np.concatenate(b.p)[:, :3], np.concatenate(b.n)
    c, g = np.concatenate(b.c), np.concatenate(b.g)
    idx = np.concatenate(b.i).reshape(-1, 3)
    part = np.concatenate(b.p)[:, 3]
    nn = n / np.maximum(np.abs(n).sum(1, keepdims=True), 1e-9)
    fold = nn[:, 1] < 0
    ox = np.where(fold, (1 - np.abs(nn[:, 2])) * np.where(nn[:, 0] >= 0, 1, -1), nn[:, 0])
    oz = np.where(fold, (1 - np.abs(nn[:, 0])) * np.where(nn[:, 2] >= 0, 1, -1), nn[:, 2])
    q = np.round(p / STEP).astype(np.int64) + 32768
    assert q.min() >= 0 and q.max() < 65536
    rows = np.stack([q[:, 0], q[:, 1], q[:, 2], np.round(ox * 127) + 128, np.round(oz * 127) + 128, *np.clip(np.round(c), 0, 255).T, *g[:, :3].astype(int).T, part], 1).astype(np.int64)
    u, inv = np.unique(rows, axis=0, return_inverse=True)
    idx = inv.reshape(-1)[idx]
    ok = (idx[:, 0] != idx[:, 1]) & (idx[:, 1] != idx[:, 2]) & (idx[:, 0] != idx[:, 2])
    idx = idx[ok].reshape(-1)
    used, first = np.unique(idx, return_index=True)
    order = used[np.argsort(first)]
    place = np.zeros(len(u), np.int64)
    place[order] = np.arange(len(order))
    return u[order], place[idx]


def planes(a):
    """Low bytes, then high bytes."""
    a = np.asarray(a, np.int64) & 0xFFFF
    return (a & 255).astype(np.uint8).tobytes() + (a >> 8).astype(np.uint8).tobytes()


def zigzag(a):
    d = np.diff(a, prepend=0)
    d = ((d + 0x8000) & 0xFFFF) - 0x8000
    return ((d << 1) ^ (d >> 63)) & 0xFFFF


def build_all(names=MODELS):
    meshes, models, rows, corners = [], [], [], []
    for name in names:
        levels = []
        for lod in range(3):
            b, info = models_.make(f"{name}.{lod}")
            u, i = packed(b)
            levels.append(len(i) // 3)
            meshes.append([len(u), len(i)])
            rows.append(u)
            corners.append(i)
        r = lambda v: None if v is None else round(float(v), 3) if np.isscalar(v) else [r(q) for q in v]
        models.append(dict(name=name, triangles=levels, **{k: r(v) for k, v in info.items()}))
        print(f"  {name}: {levels}")
    return meshes, models, rows, corners


def build(names=MODELS):
    meshes, models, rows, corners = build_all(names)
    u = np.concatenate(rows)
    palette, look = np.unique(u[:, 5:], axis=0, return_inverse=True)
    head = json.dumps(dict(step=STEP, meshes=meshes, palette=palette.tolist(), models=models), separators=(",", ":")).encode()
    head += b" " * (-len(head) % 4)
    out = [b"MADT", struct.pack("<I", len(head)), head]
    for k in range(3):
        out.append(planes(zigzag(u[:, k])))
    for k in (3, 4):
        out.append((np.diff(u[:, k], prepend=0) & 255).astype(np.uint8).tobytes())
    out.append(planes(zigzag(look.reshape(-1))))
    back = []
    for i in corners:
        fresh = np.concatenate([[0], np.maximum.accumulate(i)[:-1] + 1])
        back.append(fresh - i)
    out.append(planes(np.concatenate(back)))
    data = gz(b"".join(out))
    OUT.write_bytes(data)
    print(f"{OUT.name}: {len(u)} vertices, {sum(m[1] for m in meshes) // 3} triangles, {len(palette)} looks, {len(data) / 1000:.1f} KB")
