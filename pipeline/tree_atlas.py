"""Pictures of the trees for the distance, the twig sprays for close by, and the skeletons, from tree_forms.py.

    MAD_RAW=... python pipeline/tree_atlas.py paint [form ...]   draws the trees into work files (about 20 minutes)
    MAD_RAW=... python pipeline/tree_atlas.py sprays             the same for twigs, mistletoe and grasses
    MAD_RAW=... python pipeline/tree_atlas.py pack               lays it out in public/data/trees/

far.webp      two planes one above the other: coverage of the bare tree (as its square root), coverage of the leaves
far_aux.webp  planes of half that size: on the left bare normal x, y, twig share, mistletoe; on the right leaf
              normal x, y, open sky, variation
spray.webp    twigs and leaves for close views: square root of twig coverage, leaf coverage, then at half size leaf
              normal x and y, shade, and the order in which the leaves of a spray fall
*_small.webp  the same at half the resolution for phones
forms.bin     skeletons of the models; forms.json says where everything is
Every picture is grey and holds several planes, because lossy WebP keeps only brightness at full resolution.
"""
from __future__ import annotations

import gzip
import json
import math
import sys
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
from numba import njit
from PIL import Image
from scipy import ndimage

import tree_forms as tf

# Elevations of the pictures in radians, how many of each and over which turn. Seen from the side, the far half of the
# circle is the mirror image of the near half. From above, one picture turned in its plane does for every direction.
VIEWS = [(0.0, 4, np.pi), (0.56, 6, 2 * np.pi), (1.31, 1, 2 * np.pi)]
OVER = 4
CELLS = {
    'oak': (256, 256), 'vase': (256, 256), 'upright': (128, 256), 'bottom': (128, 256), 'willow': (128, 128), 'cypress': (128, 256), 'pine': (128, 256),
    'magnolia': (256, 256), 'small': (128, 128), 'pear': (128, 128), 'cedar': (128, 128), 'young': (64, 128), 'shrub': (128, 128),
    'grove': (128, 128), 'wood': (256, 128), 'pines': (128, 128),
}
WIDE = 4096
# Closed forest: the trees it is made of, how many, metres across, seed, share of the leaves kept, range of sizes.
STANDS = [
    ('grove', (('bottom', 0), ('upright', 0), ('oak', 1), ('bottom', 1)), 9, 30, 5, 0.5, (0.72, 1.0)),
    ('wood', (('bottom', 0), ('bottom', 1), ('upright', 0)), 46, 84, 6, 0.12, (0.7, 1.0)),
    ('pines', (('pine', 0), ('pine', 0), ('pine', 0), ('upright', 0)), 10, 27, 7, 0.15, (0.75, 1.05)),
]


@dataclass
class Scene:
    """What one impostor shows: a single tree or a stand of them, as raw twigs, wood and leaves."""

    name: str
    wood: np.ndarray
    twig: np.ndarray
    leaf: np.ndarray
    hue: np.ndarray
    mist: np.ndarray
    height: float
    radius: float
    spots: list = field(default_factory=list)  # mistletoe: middle and radius


def mistletoe(tree: tf.Tree, rng, spots=None) -> np.ndarray:
    """Dark green balls high in the crown, seen all over Memphis once the leaves are down."""
    if tree.form.spray not in ('oak', 'fine', 'broad') or tree.form.height < 15:
        return np.zeros((0, 9))
    sp = tree.spray
    r = np.hypot(sp[:, 0], sp[:, 2])
    ok = np.flatnonzero((sp[:, 1] > 0.5 * tree.form.height) & (r < 0.8 * tree.form.radius))
    out = []
    for i in rng.choice(ok, 7, replace=False):
        c = sp[i, :3]
        s = rng.uniform(0.22, 0.42)
        if spots is not None:
            spots.append([round(float(v), 2) for v in (*c, s)])
        n = int(900 * s * s / 0.1)
        v = rng.normal(size=(n, 3))
        v /= np.linalg.norm(v, axis=1, keepdims=True)
        p = c + v * s * rng.uniform(0.3, 1, (n, 1)) ** 0.5
        a = np.cross(v, rng.normal(size=(n, 3)))
        a /= np.linalg.norm(a, axis=1, keepdims=True)
        out.append(np.hstack([p, a * 0.035, np.cross(v, a) * 0.02]))
    return np.vstack(out)


def one(form: tf.Form, seed: int) -> tuple[Scene, tf.Tree]:
    t = tf.grow(form, seed)
    rng = np.random.default_rng(seed + 50)
    leaf = tf.all_leaves(t)
    m = len(leaf) // max(1, len(t.spray))
    hue = rng.random(len(leaf)) * 0.35 + 0.65 * _patches(leaf[:, :3], rng, 1.6)
    spots = []
    mist = mistletoe(t, rng, spots)
    return Scene(form.name, tf.branches(t), tf.all_twigs(t), leaf, hue, mist, form.height, form.radius, spots), t


def _patches(p, rng, size):
    """Smooth noise in space, so that whole twigs turn or fall together."""
    k = rng.normal(size=(24, 3)) * (1.1 / size)
    ph = rng.uniform(0, 6.28, 24)
    v = np.zeros(len(p))
    for a, b in zip(k, ph):
        v += np.sin(p @ a + b)
    return np.clip(0.5 + v / np.sqrt(24) * 0.36, 0, 1)


def stand(name, scenes, count, width, seed, thin=1.0, spread=(0.8, 1.15)):
    """Trees grouped as in a wood: crowns touch, heights vary, the group is a rounded patch."""
    rng = np.random.default_rng(seed)
    pts = []
    tries = 0
    gap = 0.72 * width / np.sqrt(count)
    while len(pts) < count and tries < 20000:
        tries += 1
        a, r = rng.uniform(0, 6.2832), np.sqrt(rng.random()) * width * 0.44
        p = np.array([np.cos(a) * r, np.sin(a) * r])
        if all(np.hypot(*(p - q)) > gap * 0.8 for q in pts):
            pts.append(p)
    wood, twig, leaf, hue, mist = [], [], [], [], []
    top = 0
    for i, p in enumerate(pts):
        s = scenes[rng.integers(len(scenes))]
        yaw, k, kr = rng.uniform(0, 6.2832), rng.uniform(*spread), rng.uniform(0.75, 1.0)
        c, sn = np.cos(yaw), np.sin(yaw)

        def move(a, vectors=()):
            b = a.copy()
            for j in (0, 4) if a.shape[1] == 8 else (0,):
                x, y, z = a[:, j] * k * kr, a[:, j + 1] * k, a[:, j + 2] * k * kr
                b[:, j], b[:, j + 1], b[:, j + 2] = x * c + z * sn + p[0], y, -x * sn + z * c + p[1]
            for j in vectors:
                x, y, z = a[:, j], a[:, j + 1], a[:, j + 2]
                b[:, j], b[:, j + 1], b[:, j + 2] = x * c + z * sn, y, -x * sn + z * c
            return b

        pick = lambda a: rng.random(len(a)) < thin
        wood.append(move(s.wood))
        m = pick(s.twig)
        t = move(s.twig[m])
        t[:, 3] /= thin
        t[:, 7] /= thin
        twig.append(t)
        m = pick(s.leaf)
        l = move(s.leaf[m], (3, 6))
        l[:, 3:] /= np.sqrt(thin)
        leaf.append(l)
        hue.append(np.clip(s.hue[m] * 0.5 + rng.random() * 0.5, 0, 1))
        if rng.random() < 0.35:
            mist.append(move(s.mist, (3, 6)))
        top = max(top, s.height * k)
    return Scene(name, *(np.vstack(a).astype(np.float32) for a in (wood, twig, leaf)), np.concatenate(hue), np.vstack(mist) if mist else np.zeros((0, 9)), top, width / 2)


# ---------------------------------------------------------------------------------------------------------------


@njit(cache=True)
def draw_leaves(z, img, leaf, val, w, h, outline=0):
    """Nearest leaf at every sample. leaf: x, y, depth and the two half axes (ux, uy, uz, vx, vy, vz) in pixels.
    outline: 0 oval, enough from afar; 1 pointed; 2 five lobes, as on maple, sycamore and sweetgum."""
    for i in range(len(leaf)):
        cx, cy, cz, ux, uy, uz, vx, vy, vz = leaf[i]
        det = ux * vy - uy * vx
        big = (ux * ux + uy * uy) ** 0.5
        if abs(det) < 0.18 * max(big, 0.6):  # edge on: keep a sliver
            f = 0.18 * max(big, 0.6) / max(abs(det), 1e-3)
            if big > 0.3:
                nx, ny = -uy / big, ux / big
                vx, vy = nx * 0.35, ny * 0.35
            else:
                ux, uy, vx, vy = 0.5, 0.0, 0.0, 0.5
            det = ux * vy - uy * vx
            if abs(det) < 1e-9:
                continue
        ex = (ux * ux + vx * vx) ** 0.5
        ey = (uy * uy + vy * vy) ** 0.5
        x0, x1 = max(0, int(cx - ex)), min(w - 1, int(cx + ex) + 1)
        y0, y1 = max(0, int(cy - ey)), min(h - 1, int(cy + ey) + 1)
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                dx, dy = x + 0.5 - cx, y + 0.5 - cy
                a = (dx * vy - dy * vx) / det
                b = (ux * dy - uy * dx) / det
                if a * a + b * b > 1.0:
                    continue
                if outline == 1 and b * b > (1 - a * a) ** 1.8:
                    continue
                if outline == 2:  # points at the lobes, shallow bays between them
                    f = math.atan2(b, a) / (0.4 * math.pi) + 0.5
                    if (a * a + b * b) ** 0.5 > 0.52 + 0.48 * (1 - 2 * abs(f - math.floor(f) - 0.5)) ** 1.25:
                        continue
                d = cz + a * uz + b * vz
                if d > z[y, x]:
                    z[y, x] = d
                    for k in range(val.shape[1]):
                        img[y, x, k] = val[i, k]


def density(leaf, cell, reach, height):
    n = int(2 * reach / cell) + 5
    m = int(height / cell) + 6
    lo = np.array([-reach - 2 * cell, -2 * cell, -reach - 2 * cell])
    area = np.pi * np.linalg.norm(np.cross(leaf[:, 3:6], leaf[:, 6:9]), axis=1)
    idx = ((leaf[:, :3] - lo) / cell).astype(int)
    ok = ((idx >= 0) & (idx < (n, m, n))).all(1)
    D = np.zeros((n, m, n))
    np.add.at(D, tuple(idx[ok].T), area[ok])
    return D / cell**3, lo


def light_field(leaf, reach, height, cell):
    """Openness to the sky and outward normals of the foliage, from its density."""
    D, lo = density(leaf, cell, reach, height)
    Ds = ndimage.gaussian_filter(D, 0.6)
    total = np.zeros_like(D)
    weight = 0
    rays = [(0, 1, 0, 1.0)] + [(np.cos(a) * 0.75, 0.66, np.sin(a) * 0.75, 0.75) for a in np.arange(6) * np.pi / 3] + [
        (np.cos(a), 0.12, np.sin(a), 0.4) for a in np.arange(6) * np.pi / 3 + 0.5]
    for x, y, z, w in rays:
        d = np.array([x, y, z]) / np.linalg.norm([x, y, z])
        tau = np.zeros_like(D)
        for s in range(1, 14):
            tau += ndimage.shift(Ds, -d * s, order=1, mode='constant')
        total += w * np.exp(-0.42 * cell * tau)
        weight += w
    soft = ndimage.gaussian_filter(D, 1.3) + 0.45 * ndimage.gaussian_filter(D, 3.0)
    g = np.stack(np.gradient(soft), -1)
    return total / weight, -g, lo


def pull(img, cov):
    """Spread values into empty pixels, from coarse to fine, so that shrinking the picture brings in no foreign colour."""
    levels = [(img * cov[..., None], cov)]
    while min(levels[-1][1].shape) > 1:
        a, c = levels[-1]
        h, w = (a.shape[0] + 1) // 2 * 2, (a.shape[1] + 1) // 2 * 2
        a = np.pad(a, ((0, h - a.shape[0]), (0, w - a.shape[1]), (0, 0)))
        c = np.pad(c, ((0, h - c.shape[0]), (0, w - c.shape[1])))
        levels.append((a.reshape(h // 2, 2, w // 2, 2, -1).mean((1, 3)), c.reshape(h // 2, 2, w // 2, 2).mean((1, 3))))
    a, c = levels[-1]
    out = a / np.maximum(c, 1e-6)[..., None]
    for a, c in levels[-2::-1]:
        up = np.repeat(np.repeat(out, 2, 0), 2, 1)[: a.shape[0], : a.shape[1]]
        k = np.clip(c * 4, 0, 1)[..., None]
        out = up * (1 - k) + a / np.maximum(c, 1e-6)[..., None] * k
    return out


def leaf_picture(sc: Scene, field, M, centre, ex, w, h, over):
    """Coverage, normal x and y in the picture plane, openness, variation."""
    cell, (openness, grad, lo) = field
    W, H = w * over, h * over
    k = W / ex
    P = (sc.leaf[:, :3] - centre) @ M.T
    U, V = sc.leaf[:, 3:6] @ M.T, sc.leaf[:, 6:9] @ M.T
    idx = ((sc.leaf[:, :3] - lo) / cell - 0.5).T
    op = ndimage.map_coordinates(openness, idx, order=1, mode='nearest')
    g = np.stack([ndimage.map_coordinates(grad[..., i], idx, order=1, mode='nearest') for i in range(3)], 1)
    g /= np.linalg.norm(g, axis=1, keepdims=True) + 1e-6
    ln = np.cross(sc.leaf[:, 3:6], sc.leaf[:, 6:9])
    ln /= np.linalg.norm(ln, axis=1, keepdims=True) + 1e-9
    ln *= np.sign((ln * g).sum(1, keepdims=True) + 1e-9)
    n = g * 0.8 + ln * 0.35
    n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-9
    n = n @ M.T
    leaf = np.column_stack([P[:, 0] * k + W / 2, H / 2 - P[:, 1] * k, P[:, 2] * k, U[:, 0] * k, -U[:, 1] * k, U[:, 2] * k, V[:, 0] * k, -V[:, 1] * k, V[:, 2] * k])
    val = np.column_stack([n[:, 0], n[:, 1], op, sc.hue]).astype(np.float32)
    z = np.full((H, W), -1e9, np.float32)
    img = np.zeros((H, W, 4), np.float32)
    draw_leaves(z, img, leaf, val, W, H)
    hit = z > -1e8
    box = lambda a: a.reshape(h, over, w, over, *a.shape[2:]).mean((1, 3))
    c = box(hit.astype(np.float32))
    v = box(img * hit[..., None]) / np.maximum(c, 1e-6)[..., None]
    return c, pull(v, c)


def bare_picture(sc: Scene, M, centre, ex, w, h, over):
    W, H = w * over, h * over
    T = np.ones((H, W), np.float32)
    A = np.zeros((H, W, 3), np.float32)
    k = W / ex

    def lines(seg, tone):
        a = (seg[:, 0:3] - centre) @ M.T
        b = (seg[:, 4:7] - centre) @ M.T
        p = np.column_stack([a[:, 0] * k + W / 2, H / 2 - a[:, 1] * k, seg[:, 3] * k, b[:, 0] * k + W / 2, H / 2 - b[:, 1] * k, seg[:, 7] * k])
        o = np.argsort(-a[:, 2], kind='stable')
        tf.draw_segments(T, A, p[o].astype(np.float64), tone[o].astype(np.float64), 0.0)

    # Mistletoe hangs among the twigs: draw it first as solid specks, then let the wood in front cover some of it.
    G = np.zeros((H, W), np.float32)
    if len(sc.mist):
        P = (sc.mist[:, :3] - centre) @ M.T
        U, V = sc.mist[:, 3:6] @ M.T, sc.mist[:, 6:9] @ M.T
        leaf = np.column_stack([P[:, 0] * k + W / 2, H / 2 - P[:, 1] * k, P[:, 2] * k, U[:, 0] * k, -U[:, 1] * k, U[:, 2] * k, V[:, 0] * k, -V[:, 1] * k, V[:, 2] * k])
        z = np.full((H, W), -1e9, np.float32)
        img = np.zeros((H, W, 1), np.float32)
        draw_leaves(z, img, leaf, np.ones((len(leaf), 1), np.float32), W, H)
        G = img[..., 0]
    lines(sc.wood, np.clip(1 - (sc.wood[:, 3] - 0.006) / 0.05, 0, 0.8))
    lines(sc.twig, np.ones(len(sc.twig)))
    box = lambda a: a.reshape(h, over, w, over, *a.shape[2:]).mean((1, 3))
    c = box(1 - T)
    v = box(A) / np.maximum(c, 1e-6)[..., None]
    return c, pull(v, c), box(G)


def frame(sc: Scene, M, el):
    """The rectangle that holds the tree from this side: centre in space, width and height in metres."""
    p = np.vstack([sc.leaf[::7, :3], sc.wood[:, :3], sc.wood[:, 4:7]])
    q = p @ M.T
    lo, hi = np.quantile(q, 0.0004, axis=0), np.quantile(q, 0.9996, axis=0)
    base = (np.zeros(3) @ M.T)[1]
    lo[1] = min(lo[1], base)
    half = max(-lo[0], hi[0]) + 0.012 * sc.height
    mid = (lo[1] + hi[1]) / 2
    return np.array([0, mid]), 2 * half, (hi[1] - lo[1]) * 1.03


def names_of():
    return [(f.name, v) for f in tf.FORMS for v in range(len(f.seeds))] + [(n, 0) for n in ('grove', 'wood', 'pines')]


def scenes(names=None):
    """Every impostor in the atlas, in order, with the model it belongs to (or None)."""
    out = []
    singles = {}
    for f in tf.FORMS:
        for v, seed in enumerate(f.seeds):
            if names and f.name not in names:
                continue
            sc, tree = one(f, seed)
            singles[(f.name, v)] = sc
            out.append((sc, tree))
    for name, members, count, wide, seed, thin, spread in STANDS:
        if names and name not in names:
            continue
        for n, v in set(members):
            if (n, v) not in singles:
                singles[(n, v)] = one(tf.BY_NAME[n], tf.BY_NAME[n].seeds[v])[0]
        out.append((stand(name, [singles[a] for a in members], count, wide, seed, thin=thin, spread=spread), None))
    return out


# ---------------------------------------------------------------------------------------------------------------


def cache_dir():
    from common import RAW

    d = RAW / 'trees' / 'atlas'
    d.mkdir(parents=True, exist_ok=True)
    return d


def paint(name):
    """All pictures and the skeleton of the models of one name, kept as work files."""
    for v, (sc, tree) in enumerate(scenes([name])):
        cell = max(0.45, sc.height / 40) if sc.radius < 12 else 1.0
        field = (cell, light_field(sc.leaf, sc.radius * 1.35, sc.height * 1.08, cell))
        out = {}
        i = 0
        for el, count, turn in VIEWS:
            for a in range(count):
                w, h = CELLS[name]
                if el > 1:
                    h = w = min(w, 128)
                M = tf.turn(a * turn / count, el)
                c, ex, ey = frame(sc, M, el)
                k = min((w - 4) / ex, (h - 4) / ey)
                e = w / k
                ctr = M.T @ np.array([0, c[1], 0])
                cov, val = leaf_picture(sc, field, M, ctr, e, w, h, OVER)
                cb, vb, mi = bare_picture(sc, M, ctr, e, w, h, 3)
                # Used part of the cell in pixels, and the same rectangle in metres round the foot of the tree.
                pw, ph = min(w, ex * k + 4), min(h, ey * k + 4)
                out[f'far{i}'] = np.stack([cb, cov]).astype(np.float16)
                aux = np.concatenate([vb[..., 1:3], vb[..., :1], mi[..., None], val], -1)
                out[f'aux{i}'] = np.stack([shrink(aux[..., j], np.maximum(cb if j < 3 else cov, 0.02) if j != 3 else None) for j in range(8)]).astype(np.float16)
                out[f'box{i}'] = np.array([(w - pw) / 2, (h - ph) / 2, pw, ph, pw / k, ph / k, c[1], el])
                i += 1
        out['size'] = np.array([sc.height, sc.radius])
        if tree is not None:
            out.update(skeleton(tree, field))
        np.savez_compressed(cache_dir() / f'{name}_{v}.npz', **out)
        print(name, v, i, 'views', flush=True)


def shrink(a, weight=None):
    h, w = a.shape
    if weight is None:
        return a.reshape(h // 2, 2, w // 2, 2).mean((1, 3))
    s = (a * weight).reshape(h // 2, 2, w // 2, 2).mean((1, 3))
    return s / weight.reshape(h // 2, 2, w // 2, 2).mean((1, 3))


def octa(n):
    """Unit vectors in two bytes."""
    n = n / (np.abs(n).sum(1, keepdims=True) + 1e-9)
    x, y, z = n.T
    fx = np.where(y < 0, (1 - np.abs(z)) * np.where(x >= 0, 1, -1), x)
    fz = np.where(y < 0, (1 - np.abs(x)) * np.where(z >= 0, 1, -1), z)
    return np.clip(np.round(np.column_stack([fx, fz]) * 127 + 127), 0, 254).astype(np.uint8)


def morton(p):
    q = np.clip((p - p.min(0)) / (np.ptp(p, axis=0) + 1e-6) * 255, 0, 255).astype(np.uint64)
    k = np.zeros(len(p), np.uint64)
    for b in range(8):
        for a in range(3):
            k |= ((q[:, a] >> np.uint64(b)) & np.uint64(1)) << np.uint64(3 * b + a)
    return np.argsort(k, kind='stable')


def skeleton(t: tf.Tree, field):
    """The tree for close views, small enough to send: chains of nodes and the sprays on them.
    Positions in 1/2000 of the box of the model, radii on a logarithmic scale."""
    cell, (openness, grad, lo) = field

    def sample(p):
        idx = ((p - lo) / cell - 0.5).T
        g = np.stack([ndimage.map_coordinates(grad[..., i], idx, order=1, mode='nearest') for i in range(3)], 1)
        return ndimage.map_coordinates(openness, idx, order=1, mode='nearest'), g + (p - [0, t.form.height * 0.45, 0]) * 1e-3

    n = len(t.node)
    starts = np.ones(n, bool)
    starts[t.first + 1] = False
    op, _ = sample(t.node[:, :3])
    pos = np.round(t.node[:, :3] / 0.001).astype(np.int32)  # millimetres
    rad = np.clip(np.round((np.log2(np.maximum(t.node[:, 3], 0.002)) + 9) * 25), 0, 255).astype(np.uint8)
    # Differences along a chain are small and pack well.
    d = pos.copy()
    d[1:] -= np.where(starts[1:, None], 0, pos[:-1])
    sp = t.spray[morton(t.spray[:, :3])]
    so, sg = sample(sp[:, :3] + sp[:, 3:6] * sp[:, 6:7] * 0.5)
    q = np.round(sp[:, :3] / 0.002).astype(np.int32)
    dq = q.copy()
    dq[1:] -= q[:-1]
    return {
        'node': d, 'start': starts.astype(np.uint8), 'rad': rad, 'nopen': np.clip(op * 255, 0, 255).astype(np.uint8),
        'spray': dq, 'sdir': octa(sp[:, 3:6]), 'snorm': octa(sg), 'sopen': np.clip(so * 255, 0, 255).astype(np.uint8),
        'slen': np.clip(np.round(sp[:, 6] * 100), 1, 255).astype(np.uint8), 'skind': (sp[:, 7].astype(np.uint8) + 4 * tf.SPRAYS.index(t.form.spray)).astype(np.uint8),
    }


def ball():
    """A clump of mistletoe, one unit across: stems that fork from one point, thick leaves in pairs on the outer ones."""
    rng = np.random.default_rng(77)
    unit = lambda v: v / np.linalg.norm(v)
    lumps = [(unit(rng.normal(size=3)), rng.uniform(-0.3, 0.16)) for _ in range(7)]
    stems, leaves = [], []

    def grow(p, d, long, r, level):
        q = p + d * long
        stems.append([*p, r, *q, r * 0.75])
        if level > 0:
            for t in (0.45, 1.0):
                w = unit(np.cross(d, rng.normal(size=3)))
                for s in (-1, 1):
                    a = unit(w * s + d * rng.uniform(0.3, 1.0)) * rng.uniform(0.026, 0.040)
                    leaves.append([*(p + d * long * t + a), *a, *(unit(np.cross(a, rng.normal(size=3))) * 0.0145)])
        if level < 3:
            w = unit(np.cross(d, rng.normal(size=3)))
            for s in (-1, 1):
                grow(q, unit(d + w * s * rng.uniform(0.35, 0.8) + rng.normal(0, 0.12, 3)), long * rng.uniform(0.68, 0.86), r * 0.7, level + 1)

    for _ in range(34):
        d = unit(rng.normal(size=3))
        grow(np.array([0, 0.5, 0]), d, 0.17 * (1 + sum(k * max(0.0, float(d @ v)) ** 3 for v, k in lumps)) * rng.uniform(0.75, 1.08), 0.007, 0)
    return tf.Spray(np.array(stems), np.array(leaves))


def blades(rng, count, width, tall, thick, bend, spread=0.5):
    """Grass: blades that leave the ground together and arch outwards, each a chain of tapering pieces."""
    out = []
    for _ in range(count):
        x = rng.normal(0, width)
        h = tall * rng.uniform(0.45, 1)
        out_ = np.clip(x / max(width, 1e-6) * 0.35 + rng.normal(0, spread), -1.3, 1.3)
        z = rng.normal(0, 0.1)
        p, a, r = np.array([x, 0.0, z]), out_ * 0.45, thick * rng.uniform(0.7, 1.2)
        n = 7
        for i in range(n):
            q = p + np.array([np.sin(a), np.cos(a), 0]) * h / n
            out.append([*p, r * (1 - i / n) + 0.0004, *q, r * (1 - (i + 1) / n) + 0.0004])
            p, a = q, a + bend * out_ * (0.4 + i / n)
    return np.array(out)


def lawn():
    """A tuft of mown Bermuda, seen level with the ground."""
    rng = np.random.default_rng(5)
    seg = blades(rng, 120, 0.21, 0.72, 0.006, 0.16)
    return tf.Spray(seg, specks(rng, seg, 10, 0.012))


def meadow():
    """Tall grass gone to seed: broomsedge and Johnson grass of the river side."""
    rng = np.random.default_rng(6)
    low = blades(rng, 70, 0.13, 0.62, 0.0045, 0.2)
    high = blades(rng, 15, 0.08, 1.0, 0.0028, 0.05, 0.3)
    tops = high.reshape(15, 7, 8)[:, 4:].reshape(-1, 8)
    return tf.Spray(np.vstack([low, high]), specks(rng, tops, 260, 0.011))


def weeds():
    """Stems with narrow leaves: willow shoots, asters and cane at the water's edge."""
    rng = np.random.default_rng(7)
    seg = blades(rng, 11, 0.12, 1.0, 0.0055, 0.05, 0.35)
    stems = seg.reshape(11, 7, 8)
    leaf = []
    for s in stems:
        for a in s[1:]:
            for _ in range(4):
                t = rng.random()
                c = a[:3] * (1 - t) + a[4:7] * t
                ang = rng.choice([-1, 1]) * rng.uniform(0.5, 1.2)
                u = np.array([np.sin(ang), np.cos(ang), rng.normal(0, 0.3)]) * rng.uniform(0.03, 0.06)
                leaf.append([*(c + u), *u, *(np.array([-u[1], u[0], 0]) * 0.16)])
    return tf.Spray(seg, np.array(leaf))


def specks(rng, seg, count, size):
    """Small leaves or seeds along the given pieces."""
    s = seg[rng.integers(len(seg), size=count)]
    t = rng.random((count, 1))
    c = s[:, :3] * (1 - t) + s[:, 4:7] * t + rng.normal(0, 0.006, (count, 3))
    a = rng.normal(0, 0.5, count)
    u = np.column_stack([np.sin(a), np.cos(a), np.zeros(count)]) * size
    return np.hstack([c, u, np.column_stack([-u[:, 1], u[:, 0], u[:, 2]]) * 0.35])


GROUND = {'mistletoe': ball, 'lawn': lawn, 'meadow': meadow, 'weeds': weeds}


def spray_cards(size=256):
    """Twigs and leaves of each spray template, then mistletoe and grasses, seen flat: planes twig, leaf, normal x, y, shade, order of falling."""
    cards = [tf.spray(kind, k) for kind in tf.SPRAYS for k in range(tf.TEMPLATES)] + [f() for f in GROUND.values()]
    names = [kind for kind in tf.SPRAYS for _ in range(tf.TEMPLATES)] + list(GROUND)
    out = np.zeros((6, len(cards), size, size), np.float32)
    for j, s in enumerate(cards):
        over = 6
        W = size * over
        # The card is 1.16 long and as wide, its foot at 4 % from the bottom.
        m = W / 1.16
        to = lambda p: (p[:, 0] * m + W / 2, W - (p[:, 1] + 0.05) * m)
        T = np.ones((W, W), np.float32)
        A = np.zeros((W, W, 3), np.float32)
        a, b = to(s.twig[:, 0:3]), to(s.twig[:, 4:7])
        seg = np.column_stack([a[0], a[1], s.twig[:, 3] * m, b[0], b[1], s.twig[:, 7] * m])
        tf.draw_segments(T, A, seg.astype(np.float64), np.ones(len(seg)), 0.0)
        L = s.leaf
        c = to(L[:, 0:3])
        leaf = np.column_stack([c[0], c[1], L[:, 2] * m, L[:, 3] * m, -L[:, 4] * m, L[:, 5] * m, L[:, 6] * m, -L[:, 7] * m, L[:, 8] * m])
        n = np.cross(L[:, 3:6], L[:, 6:9])
        n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-9
        n *= np.sign(n[:, 2:3] + 1e-9)
        if names[j] == 'mistletoe':  # leaves lie every way, but the clump as a whole is round
            n = n * 0.45 + (L[:, 0:3] - [0, 0.5, 0]) / 0.5
        rng = np.random.default_rng(j)
        d = (L[:, 2] - L[:, 2].min()) / (np.ptp(L[:, 2]) + 1e-6)
        val = np.column_stack([n[:, 0], n[:, 1], 0.25 + 0.45 * d + 0.3 * rng.random(len(L)), rng.random(len(L))]).astype(np.float32)
        z = np.full((W, W), -1e9, np.float32)
        img = np.zeros((W, W, 4), np.float32)
        draw_leaves(z, img, leaf.astype(np.float64), val, W, W, {'broad': 2, 'mistletoe': 0}.get(names[j], 1))
        hit = (z > -1e8).astype(np.float32)
        box = lambda a: a.reshape(size, over, size, over, *a.shape[2:]).mean((1, 3))
        cv = box(hit)
        v = pull(box(img * hit[..., None]) / np.maximum(cv, 1e-6)[..., None], cv)
        out[0, j], out[1, j] = box(1 - T), cv
        out[2:, j] = np.moveaxis(v, -1, 0)
    return out


grey = lambda a: (np.clip(a, 0, 1) * 255).round().astype(np.uint8)
half2 = lambda a: a.reshape(a.shape[0] // 2, 2, a.shape[1] // 2, 2).mean((1, 3))


def save(name, planes, q):
    """The picture and a version of half the size for phones."""
    from common import OUT

    Image.fromarray(grey(planes(lambda a: a))).save(OUT / 'trees' / f'{name}.webp', quality=q, method=6)
    Image.fromarray(grey(planes(half2))).save(OUT / 'trees' / f'{name}_small.webp', quality=q + 6, method=6)


def pack_sprays():
    cards = np.load(cache_dir() / 'sprays.npz')['cards'].astype(np.float32)
    n, s = cards.shape[1], cards.shape[2]
    full = np.zeros((2, 4 * s, 8 * s), np.float32)
    half = np.zeros((4, 2 * s, 4 * s), np.float32) + 0.5
    for j in range(n):
        y, x = j // 8 * s, j % 8 * s
        full[0, y : y + s, x : x + s] = cards[0, j]
        full[1, y : y + s, x : x + s] = cards[1, j]
        for k in range(4):
            v = shrink(cards[2 + k, j])
            half[k, y // 2 : (y + s) // 2, x // 2 : (x + s) // 2] = v * 0.5 + 0.5 if k < 2 else v
    save('spray', lambda f: np.vstack([np.sqrt(np.clip(f(full[0]), 0, 1)), f(full[1]), np.hstack([f(half[0]), f(half[1])]), np.hstack([f(half[2]), f(half[3])])]), 66)


def pack(quality=62, quality_aux=70):
    """Lays the pictures out in one sheet and writes everything the browser needs to draw a tree."""
    from common import OUT

    out = OUT / 'trees'
    out.mkdir(parents=True, exist_ok=True)
    models = names_of()
    data = {m: dict(np.load(cache_dir() / f'{m[0]}_{m[1]}.npz')) for m in models}
    cells = []
    for m in models:
        n = sum(k.startswith('far') for k in data[m])
        for i in range(n):
            h, w = data[m][f'far{i}'].shape[1:]
            cells.append((m, i, w, h))
    # Largest first, each on a multiple of its own size, so that shrinking never mixes neighbours.
    used = np.zeros((2048 // 64, WIDE // 64), bool)
    at = {}
    for m, i, w, h in sorted(cells, key=lambda c: -c[2] * c[3]):
        for y in range(0, 2048, h):
            for x in range(0, WIDE, w):
                box = (slice(y // 64, (y + h) // 64), slice(x // 64, (x + w) // 64))
                if not used[box].any():
                    used[box] = True
                    at[(m, i)] = (x, y)
                    break
            else:
                continue
            break
        else:
            raise RuntimeError('the sheet is full')
    H = int(np.ceil((np.flatnonzero(used.any(1)).max() + 1) / 4)) * 256
    far = np.zeros((2, H, WIDE), np.float32)
    aux = np.zeros((8, H // 2, WIDE // 2), np.float32)
    aux[[0, 1, 4, 5]] = 0.0
    for (m, i), (x, y) in at.items():
        f, a = data[m][f'far{i}'], data[m][f'aux{i}']
        h, w = f.shape[1:]
        far[:, y : y + h, x : x + w] = f
        aux[:, y // 2 : (y + h) // 2, x // 2 : (x + w) // 2] = a
    aux[[0, 1, 4, 5]] = aux[[0, 1, 4, 5]] * 0.5 + 0.5
    # Bare coverage is mostly faint: a square root spends the code values where the eye needs them.
    save('far', lambda f: np.vstack([np.sqrt(np.clip(f(far[0]), 0, 1)), f(far[1])]), quality)
    save('far_aux', lambda f: np.vstack([np.hstack([f(aux[j]), f(aux[j + 4])]) for j in range(4)]), quality_aux)

    pack_sprays()

    info, blob = [], []
    offset = 0
    for m in models:
        d = data[m]
        views = []
        for i in range(sum(k.startswith('far') for k in d)):
            x, y = at[(m, i)]
            bx, by, pw, ph, mw, mh, mid, el = d[f'box{i}']
            views.append([round(float(v), 3) for v in (x + bx, y + by, pw, ph, mw, mh, mid, el)])
        rec = {'name': m[0], 'variant': m[1], 'height': float(d['size'][0]), 'radius': float(d['size'][1]), 'views': views}
        if 'node' in d:
            f = tf.BY_NAME[m[0]]
            spots = one(f, f.seeds[m[1]])[0].spots
            rec.update(evergreen=f.evergreen, gauge=round(tf.twig_gauge(f), 3), nodes=len(d['node']), sprays=len(d['spray']), at=offset, mist=spots)
            for k in ('node', 'spray'):
                z = d[k]
                z = ((z << 1) ^ (z >> 31)).astype(np.uint16).T.ravel()  # zigzag, one axis after the other
                blob += [(z & 255).astype(np.uint8), (z >> 8).astype(np.uint8)]
            blob += [d['start'], d['rad'], d['nopen'], d['sdir'].T.ravel(), d['snorm'].T.ravel(), d['sopen'], d['slen'], d['skind']]
            offset += 6 * len(d['node']) + 6 * len(d['spray']) + 3 * len(d['node']) + 7 * len(d['spray'])
        else:
            rec.update(evergreen=m[0] == 'pines', gauge=1, nodes=0, sprays=0, at=0, mist=[])
        info.append(rec)
    raw = np.concatenate(blob).tobytes()
    assert len(raw) == offset, (len(raw), offset)
    (out / 'forms.bin').write_bytes(gzip.compress(raw, 9, mtime=0))
    (out / 'forms.json').write_text(json.dumps({'width': WIDE, 'height': H, 'models': info}, separators=(',', ':')))
    for f in ('far.webp', 'far_aux.webp', 'spray.webp', 'far_small.webp', 'far_aux_small.webp', 'spray_small.webp', 'forms.bin', 'forms.json'):
        print(f, (out / f).stat().st_size // 1024, 'kB')
    print('sheet', WIDE, H, 'nodes', sum(i['nodes'] for i in info), 'sprays', sum(i['sprays'] for i in info))


if __name__ == '__main__':
    from multiprocessing import Pool

    if sys.argv[1] == 'paint':
        todo = sys.argv[2:] or [n for n in dict.fromkeys(n for n, _ in names_of())]
        if len(todo) == 1:
            paint(todo[0])
        else:
            with Pool(2, maxtasksperchild=1) as p:
                for _ in p.imap_unordered(paint, todo, chunksize=1):
                    pass
    elif sys.argv[1] == 'sprays':
        np.savez_compressed(cache_dir() / 'sprays.npz', cards=spray_cards().astype(np.float16))
        pack_sprays()
    elif sys.argv[1] == 'pack':
        pack()
