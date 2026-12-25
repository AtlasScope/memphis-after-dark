"""What people wear in Memphis, cut from the MakeHuman wardrobe (CC0) and altered: shorts, coats, hoods, tank tops.

Zones: a figure is coloured by zone, and every person has his own colour for each of them.
"""
from dataclasses import dataclass, replace

import cv2
import numpy as np

from . import makehuman as mh, skeleton as sk
from .mesh import Piece, join, keep, parts, smooth, split, weld

SKIN, HAIR, TOP, UNDER, BOTTOM, SHOES, SOLE, EXTRA, BAG, GLOW, EYE = range(11)
ZONES = ['skin', 'hair', 'top', 'under', 'bottom', 'shoes', 'sole', 'extra', 'bag', 'glow', 'eye']


@dataclass
class Body:
    """A person before getting dressed."""
    name: str
    raw: np.ndarray
    stout: np.ndarray
    joints: np.ndarray
    drift: np.ndarray  # how far the bones of the heavy body lie from those of the usual one
    skin: Piece

    @property
    def eye(self):
        """The left one."""
        return flat(self.raw, self.raw[14598:14670]).mean(0)

    def collar(self, points):
        """How far a point lies above the cut between head and body, which runs across the middle of the neck."""
        neck, top = self.joints[sk.INDEX['neck']], self.joints[sk.INDEX['head']]
        up = (top - neck) / np.linalg.norm(top - neck)
        return (points - neck) @ up - .012


# The heaviest body of the measured set is only a little stout, America is not: the difference is taken further, and the
# belly, the neck and the upper arms grow with it
STOUT = 1.75
FAT = [('neck/neck-double-incr', .5), ('head/head-fat-incr', .6), ('torso/torso-scale-depth-incr', .35), ('hip/hip-scale-depth-incr', .3)]
FAT += [(f'armslegs/{s}-{part}-fat-incr', w) for s in 'lr' for part, w in (('upperarm', .8), ('lowerarm', .5), ('upperleg', .7), ('lowerleg', .3))]


def make(name, belly=.55, **dial):
    """Builds the usual and the heavy version of one person. The heavy one keeps the bones of the usual one."""
    plain, big = mh.body(**dial), mh.body(**(dial | {'weight': 1.0, 'muscle': .45}))
    big = plain + (big - plain) * STOUT
    for target, w in FAT + [('stomach/stomach-pregnant-incr', belly)]:
        index, move = mh.target(target)
        big[index] += move * w
    raw, big = sk.curl(plain), sk.curl(big)
    points, other = mh.ground(raw), mh.ground(big)
    joints = sk.joints(points)
    drift = sk.joints(other) - joints
    share = sk.skin()
    faces, _, _ = mh.faces('base')
    faces = faces[(faces < 13380).all(1)]
    heavy = other - points - share @ drift
    return Body(name, raw, big, joints, drift, Piece(points[:13380], faces, share[:13380], heavy[:13380], SKIN))


def flat(raw, points):
    """Metres above the sole of the body that a garment was fitted to."""
    out = points / 10
    out[:, 1] -= raw[:13380, 1].min() / 10
    return out


def shade(name, faces, corners, spots, count):
    """How light the cloth is painted at every point against the whole garment: washed thighs, worn edges, seams."""
    info = next((o for kind in ('outfits', 'shoes') for o in mh.catalog()[kind] if o['file'] == f'proxies/{name}.pack'), None)
    if info is None:
        return np.full(count, .5)
    image = cv2.imread(str(mh.HOME / 'textures' / info['material']['diffuse']), cv2.IMREAD_COLOR)
    image = cv2.blur(image, (image.shape[1] // 48,) * 2).astype(float) @ [.07, .72, .21]
    h, w = image.shape
    at = spots[corners]
    light = image[np.clip(((1 - at[..., 1] % 1) * h).astype(int), 0, h - 1), np.clip((at[..., 0] % 1 * w).astype(int), 0, w - 1)]
    total, n = np.zeros(count), np.zeros(count)
    np.add.at(total, faces.ravel(), light.ravel())
    np.add.at(n, faces.ravel(), 1)
    return total / np.maximum(n, 1)


def wear(body, name, part=None, zone=TOP):
    """A garment of the wardrobe on this body. `part` picks connected parts, the largest first."""
    a, b = flat(body.raw, mh.fit(name, body.raw)), flat(body.stout, mh.fit(name, body.stout))
    _, pack = mh.pack(f'proxies/{name}')
    ref, w = pack['refs'].reshape(-1, 3), pack['weights'].reshape(-1, 3)
    share = np.clip((sk.skin()[ref] * w[..., None]).sum(1), 0, None)
    share /= np.maximum(share.sum(1, keepdims=True), 1e-9)
    faces, corners, spots = mh.faces(f'proxies/{name}')
    paint = shade(name, faces, corners, spots, len(a))
    points, faces, _, share, other, paint = weld(a, faces, share, b, paint)
    piece = Piece(points, faces, share, other - points - share @ body.drift, zone, paint=paint)
    if part is not None:
        label = parts(piece.faces, len(piece.points))
        order = np.argsort(-np.bincount(label))
        piece = keep(piece, np.isin(label, order[np.atleast_1d(part)]))
    usual = np.median(piece.paint)
    return replace(piece, zones=np.full(len(piece.faces), zone), paint=np.clip(piece.paint / max(usual, 1e-6) * .5, 0, 1))


def swell(piece, amount):
    """Moves cloth away from the body, by one number or one per point."""
    n = smooth(piece.points, piece.faces)
    points = piece.points + n * np.broadcast_to(amount, len(piece.points))[:, None]
    return replace(piece, points=points, normals=smooth(points, piece.faces))


def reshape(piece, points):
    return replace(piece, points=points, normals=smooth(points, piece.faces))


def ramp(x, a, b):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def relax(piece, rounds, hold=None, strength=.5):
    """Evens cloth out so that it no longer follows every hollow of the body. Edges stay where they are."""
    f = piece.faces
    e = np.unique(np.sort(np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]), 1), axis=0)
    n = len(piece.points)
    all_e = np.concatenate([e, e[:, ::-1]])
    degree = np.bincount(all_e[:, 0], minlength=n)
    fix = np.zeros(n, bool) if hold is None else hold.copy()
    sides = np.sort(np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]), 1)
    u, c = np.unique(sides, axis=0, return_counts=True)
    fix[u[c == 1].ravel()] = True
    p, h = piece.points.copy(), piece.heavy.copy()
    for _ in range(rounds):
        for arr in (p, h):
            m = np.zeros_like(arr)
            np.add.at(m, all_e[:, 0], arr[all_e[:, 1]])
            m /= np.maximum(degree, 1)[:, None]
            arr[~fix] += (m - arr)[~fix] * strength
    return replace(piece, points=p, heavy=h, normals=smooth(p, f))


def legs(body, piece, hem, flare=0.0, up=.35):
    """Trousers cut off at a height, a little wider towards the hem."""
    knee, hip = body.joints[sk.INDEX['shin.l']], body.joints[sk.INDEX['thigh.l']]
    p = piece.points.copy()
    side = np.sign(p[:, 0])
    t = np.clip((hip[1] - p[:, 1]) / (hip[1] - knee[1]), 0, 1.4)
    axis = np.stack([side * (hip[0] + (knee[0] - hip[0]) * t), p[:, 1], hip[2] + (knee[2] - hip[2]) * t], -1)
    out = p - axis
    out[:, 1] = 0
    out /= np.maximum(np.linalg.norm(out, axis=1, keepdims=True), 1e-9)
    p += out * (flare * ramp(p[:, 1], hem + up, hem))[:, None]
    piece = reshape(piece, p)
    return split(piece, piece.points[:, 1] - hem)
