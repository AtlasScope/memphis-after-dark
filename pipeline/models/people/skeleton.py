"""The twenty-one bones of every figure, where they sit in a body, and which skin follows which bone."""
import json
from functools import lru_cache

import numpy as np

from .makehuman import RIG

BONES = ['hips', 'waist', 'chest', 'neck', 'head',
         'shoulder.l', 'arm.l', 'fore.l', 'hand.l', 'shoulder.r', 'arm.r', 'fore.r', 'hand.r',
         'thigh.l', 'shin.l', 'foot.l', 'toe.l', 'thigh.r', 'shin.r', 'foot.r', 'toe.r']
INDEX = {b: i for i, b in enumerate(BONES)}
PARENT = [-1, 0, 1, 2, 3, 2, 5, 6, 7, 2, 9, 10, 11, 0, 13, 14, 15, 0, 17, 18, 19]
# Bones of the MakeHuman rig for game engines, and the bone of ours that takes over their skin
OF = {'Root': 'hips', 'pelvis': 'hips', 'spine_01': 'waist', 'spine_02': 'waist', 'spine_03': 'chest', 'neck_01': 'neck', 'head': 'head'}
for side in 'lr':
    OF |= {f'clavicle_{side}': f'shoulder.{side}', f'upperarm_{side}': f'arm.{side}', f'lowerarm_{side}': f'fore.{side}', f'hand_{side}': f'hand.{side}',
           f'thigh_{side}': f'thigh.{side}', f'calf_{side}': f'shin.{side}', f'foot_{side}': f'foot.{side}', f'ball_{side}': f'toe.{side}'}
FIRST = {'hips': 'pelvis', 'waist': 'spine_01', 'chest': 'spine_03', 'neck': 'neck_01', 'head': 'head'}
FINGERS = [f'{f}_0{k}_{s}' for s in 'lr' for f in ('thumb', 'index', 'middle', 'ring', 'pinky') for k in (1, 2, 3)]


@lru_cache(maxsize=None)
def rig():
    base = RIG / 'rigs' / 'standard'
    bones = json.loads((base / 'rig.game_engine.json').read_text())
    bones = bones.get('bones', bones)
    weights = json.loads((base / 'weights.game_engine.json').read_text())['weights']
    groups = json.loads((RIG / 'mesh_metadata' / 'basemesh_vertex_groups.json').read_text())
    return bones, weights, groups


def spot(points, end):
    """Where a joint of the rig lies in this body: the middle of its small cube, or of the points it names."""
    _, _, groups = rig()
    if end['strategy'] == 'CUBE':
        first, last = groups[end['cube_name']][0]
        return points[first:last + 1].mean(0)
    return points[end['vertex_indices']].mean(0)


def joints(points):
    """Head of every bone, in the axes of `points`."""
    bones, _, _ = rig()
    back = {v: k for k, v in OF.items() if k not in ('Root', 'spine_02')}
    return np.array([spot(points, bones[FIRST.get(b) or back[b]]['head']) for b in BONES])


@lru_cache(maxsize=None)
def skin():
    """Share of every bone in every point of the base mesh, 19158 by 21."""
    _, weights, _ = rig()
    out = np.zeros((19158, len(BONES)))
    for name, pairs in weights.items():
        to = OF.get(name) or ('hand.' + name[-1])
        for i, w in pairs:
            if i < len(out):
                out[int(i), INDEX[to]] += w
    total = out.sum(1, keepdims=True)
    out[total[:, 0] == 0, 0] = 1
    return out / np.maximum(out.sum(1, keepdims=True), 1e-9)


def turn(axis, angle):
    """Rotation matrix about an axis."""
    a = np.asarray(axis, float)
    a = a / np.linalg.norm(a)
    k = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]])
    return np.eye(3) + np.sin(angle) * k + (1 - np.cos(angle)) * k @ k


def curl(points, amount=(.3, .5, .4), thumb=.25, spread=.35):
    """Bends the straight fingers of the base mesh the way a hand hangs, and brings them closer together."""
    bones, weights, _ = rig()
    out = points.copy()
    for s in 'lr':
        at = {f'{f}_0{k}_{s}': spot(points, bones[f'{f}_0{k}_{s}']['head']) for f in ('thumb', 'index', 'middle', 'ring', 'pinky') for k in (1, 2, 3)}
        wrist = spot(points, bones[f'hand_{s}']['head'])
        along = at[f'middle_01_{s}'] - wrist
        along /= np.linalg.norm(along)
        across = at[f'index_01_{s}'] - at[f'pinky_01_{s}']
        across -= along * (across @ along)
        across /= np.linalg.norm(across)
        palm = np.cross(across, along) * (1 if s == 'l' else -1)
        down = 1 if palm @ np.array([0, -1.0, 0]) > 0 else -1
        for f in ('thumb', 'index', 'middle', 'ring', 'pinky'):
            m, move = np.eye(3), np.zeros(3)
            ray = at[f'{f}_02_{s}'] - at[f'{f}_01_{s}']
            ray /= np.linalg.norm(ray)
            for k in (1, 2, 3):
                name = f'{f}_0{k}_{s}'
                if f == 'thumb':
                    r = turn(across * 0.4 + along * .6, thumb * (.5 if k == 1 else 1) * (1 if s == 'l' else -1))
                else:
                    r = turn(across, amount[k - 1] * {'index': .8, 'middle': 1, 'ring': 1.1, 'pinky': 1.2}[f] * down * (1 if s == 'l' else -1))
                    if k == 1:
                        side = np.arctan2(np.dot(np.cross(ray, along), palm), ray @ along)
                        r = r @ turn(palm, side * spread)
                head = at[name]
                # The bone turns about its own head, which the bones before it have already moved
                move = m @ head + move - m @ r @ head
                m = m @ r
                for i, w in weights[name]:
                    if i < len(out):
                        out[int(i)] += w * (m @ points[int(i)] + move - points[int(i)])
    return out


def pose(points, share, heads, rotation, root=(0, 0, 0)):
    """Points of a figure with every bone turned by its own matrix, for pictures and for the light of the folds."""
    place, spin = [None] * len(BONES), [None] * len(BONES)
    out = np.zeros_like(points)
    for b in range(len(BONES)):
        p = PARENT[b]
        r = rotation.get(BONES[b], np.eye(3)) if isinstance(rotation, dict) else rotation[b]
        if p < 0:
            spin[b] = r
            place[b] = heads[b] + np.asarray(root, float)
        else:
            spin[b] = spin[p] @ r
            place[b] = place[p] + spin[p] @ (heads[b] - heads[p])
        out += share[:, b:b + 1] * ((points - heads[b]) @ spin[b].T + place[b])
    return out
