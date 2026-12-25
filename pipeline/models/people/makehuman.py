"""Human shapes from the MakeHuman base mesh and its measured body shapes (CC0).

The base mesh knows what a body looks like at every age, build and height, and every garment of the MakeHuman
wardrobe is tied to it, so one coat fits a slim woman and a heavy man without being modelled twice.
"""
import gzip
import json
import struct
from functools import lru_cache

import numpy as np

from common import RAW

HOME = RAW / 'people' / 'makehuman'
RIG = RAW / 'people' / 'rig'
KINDS = {'Float32Array': np.float32, 'Uint32Array': np.uint32, 'Int32Array': np.int32, 'Uint16Array': np.uint16,
         'Int16Array': np.int16, 'Uint8Array': np.uint8, 'Int8Array': np.int8}


@lru_cache(maxsize=None)
def pack(name):
    """A pack is a small json header followed by typed arrays."""
    raw = gzip.decompress((HOME / f'{name}.pack').read_bytes())
    if raw[:4] != b'MHP1':
        raise ValueError(f'{name} is not a MakeHuman pack')
    size = struct.unpack('<I', raw[4:8])[0]
    head = json.loads(raw[8:8 + size])
    start = 8 + size
    return head['meta'], {a['name']: np.frombuffer(raw, KINDS[a['type']], a['length'], start + a['offset']) for a in head['arrays']}


@lru_cache(maxsize=None)
def catalog():
    return json.loads((HOME / 'catalog.json').read_text())


@lru_cache(maxsize=None)
def target(name):
    """Where a body shape moves the points of the base mesh. The pack keeps differences from point to point."""
    meta, a = pack('targets')
    first, count, step = meta['targets'][name]
    s = slice(first, first + count)
    axis = [np.cumsum(a[f'{k}lo'][s].astype(np.int64) | (a[f'{k}hi'][s].astype(np.int64) << 8)) & 65535 for k in 'xyz']
    move = np.stack([np.where(v > 32767, v - 65536, v) for v in axis], -1) * step
    return np.cumsum(a['idx'][s].astype(np.int64)), move


def split(value, names):
    """Weights of the named steps of a dial from 0 to 1, for example minimum, average, maximum."""
    at = np.clip(value, 0, 1) * (len(names) - 1)
    low = min(int(at), len(names) - 2)
    part = at - low
    return [(names[low], 1 - part), (names[low + 1], part)]


def body(sex=1.0, age=.5, muscle=.5, weight=.5, height=.5, ideal=.6, african=.67, asian=.03, extra=()):
    """The points of the base mesh for one person, in metres, feet at zero, facing +Z (MakeHuman's own axes)."""
    _, a = pack('base')
    points = a['positions'].reshape(-1, 3).astype(float).copy()
    sexes = [('male', sex), ('female', 1 - sex)]
    ages = [('child', 1 - (age - .1875) / .3125), ('young', (age - .1875) / .3125)] if age < .5 else [('young', 1 - (age - .5) * 2), ('old', (age - .5) * 2)]
    muscles = split(muscle, ['minmuscle', 'averagemuscle', 'maxmuscle'])
    weights = split(weight, ['minweight', 'averageweight', 'maxweight'])
    tall = [('maxheight', max(0, height * 2 - 1)), ('minheight', max(0, 1 - height * 2))]
    shape = [('idealproportions', max(0, ideal * 2 - 1)), ('uncommonproportions', max(0, 1 - ideal * 2))]
    peoples = [('african', african), ('asian', asian), ('caucasian', 1 - african - asian)]

    def add(name, w):
        if w > 1e-4:
            index, move = target(name)
            points[index] += move * w

    for g, wg in sexes:
        for y, wy in ages:
            for p, wp in peoples:
                add(f'macrodetails/{p}-{g}-{y}', wg * wy * wp)
            for m, wm in muscles:
                for f, wf in weights:
                    w = wg * wy * wm * wf
                    add(f'macrodetails/universal-{g}-{y}-{m}-{f}', w)
                    for h, wh in tall:
                        add(f'macrodetails/height/{g}-{y}-{m}-{f}-{h}', w * wh)
                    for q, wq in shape:
                        add(f'macrodetails/proportions/{g}-{y}-{m}-{f}-{q}', w * wq)
    for name, w in extra:
        add(name, w)
    return points


def ground(points):
    """MakeHuman counts in decimetres from the middle of the body; the city counts in metres from the sole."""
    skin = points[:13380]
    out = points / 10
    out[:, 1] -= skin[:, 1].min() / 10
    return out


def fit(name, points):
    """A garment or hair piece laid on a body: every point hangs from a triangle of the base mesh."""
    meta, a = pack(f'proxies/{name}')
    ref = a['refs'].reshape(-1, 3)
    w = a['weights'].reshape(-1, 3)
    off = a['offsets'].reshape(-1, 3)
    size = np.array([abs(points[s[0]][k] - points[s[1]][k]) / s[2] if s else 1 for k, s in enumerate(meta['scale'] or [None] * 3)])
    return (points[ref] * w[..., None]).sum(1) + off * size


def faces(name):
    """Triangles, their texture corners and the texture points of a pack."""
    _, a = pack(name)
    size = a['faceSizes'].astype(int) if 'faceSizes' in a else np.full(len(a['faceVerts']) // 4, 4)
    start = np.concatenate([[0], np.cumsum(size)[:-1]])
    out, tex = [], []
    for k in range(2, size.max()):
        ok = size > k
        s = start[ok]
        out.append(np.stack([a['faceVerts'][s], a['faceVerts'][s + k - 1], a['faceVerts'][s + k]], -1))
        tex.append(np.stack([a['faceUVs'][s], a['faceUVs'][s + k - 1], a['faceUVs'][s + k]], -1))
    f, t = np.concatenate(out).astype(int), np.concatenate(tex).astype(int)
    ok = (f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 0] != f[:, 2])
    return f[ok], t[ok], a['uvs'].reshape(-1, 2)
