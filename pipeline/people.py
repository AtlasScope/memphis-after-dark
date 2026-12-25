"""Builds the people of the city: public/data/models/people.bin (figures) and public/data/people/motion.bin (movement).

    python pipeline/people.py [--only name,name] [--motion]

Raw input is described in pipeline/models/people/fetch.py. A finished figure is kept in the raw folder, so that --only can
renew single pieces. Both files are gzip: a length, a JSON head, then plain arrays, see `write`.
"""
import argparse
import gzip
import json
import pickle
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent / 'models'))
from common import OUT, RAW  # noqa: E402
from people import heads as hd, mesh, motion, outfits, skeleton as sk, things, wardrobe as wd  # noqa: E402

STORE = RAW / 'people' / 'built'
LOW = ['hips', 'thigh.l', 'shin.l', 'foot.l', 'toe.l', 'thigh.r', 'shin.r', 'foot.r', 'toe.r', 'trunk', 'prop', 'root']
SLOTS = LOW + motion.HIGH
MIDDLE_HEAD, FAR_BODY, FAR_HEAD = 64, 48, 16


def bodies():
    yield wd.make('man', sex=1, age=.55, muscle=.55, weight=.55, african=.8), outfits.men, [dict(sex=1, age=.52, african=1, asian=0), dict(sex=1, age=.62, african=0, asian=.1)]
    yield wd.make('woman', sex=0, age=.55, muscle=.5, weight=.55, african=.8), outfits.women, [dict(sex=0, age=.5, african=1, asian=0), dict(sex=0, age=.55, african=0, asian=.2)]
    yield wd.make('child', sex=.5, age=.2, muscle=.5, weight=.5, african=.8, belly=.2), outfits.children, [dict(sex=.5, age=.2, african=.8, asian=0)]


def puffs(h):
    """Two balls of hair behind the ears."""
    out = [mesh.thin(h.grown(.009, rough=.003, size=.012), 150, own=.3)]
    for k in (1, -1):
        a = np.arange(60) + .5
        z = 1 - 2 * a / 60
        r = np.sqrt(1 - z * z)
        p = np.stack([r * np.cos(2.39996 * a), z, r * np.sin(2.39996 * a)], -1) * [.046, .044, .046]
        from scipy.spatial import ConvexHull
        f = ConvexHull(p).simplices.copy()
        n = np.cross(p[f[:, 1]] - p[f[:, 0]], p[f[:, 2]] - p[f[:, 0]])
        turned = (n * p[f].mean(1)).sum(1) < 0
        f[turned] = f[turned][:, ::-1]
        at = np.array([.083 * k, h.top - .050, h.middle[2] - .035])
        out.append(mesh.Piece(p + at, f, hd.only(60, 'head'), np.zeros((60, 3)), wd.HAIR))
    return mesh.join(out)


def hairs(who):
    """What can be on a head, and how many triangles it may have."""
    worn = lambda name, n, zone=wd.HAIR: lambda h: h.worn(name, zone, n)
    short = lambda height, n: lambda h: mesh.thin(h.grown(height, rough=.004, size=.012), n, own=.3)
    ball = lambda size, n: lambda h: mesh.thin(h.ball(size), n, own=.3)
    if who == 'man':
        return {'short': short(.010, 250), 'round': ball(.118, 256), 'locs': lambda h: hd.strands(h, 40, .17, .011, 440), 'parted': worn('hair_short02', 380),
                'crop': worn('hair_culturalibre_hair_02', 380), 'cap': hd.cap, 'beanie': hd.beanie, 'fedora': worn('hat_fedora01', 256, wd.EXTRA), 'hood': hd.hood}
    if who == 'woman':
        return {'short': short(.016, 250), 'afro': ball(.146, 320), 'braids': lambda h: hd.strands(h, 46, .36, .0095, 448), 'locs': lambda h: hd.strands(h, 40, .24, .011, 440),
                'bun': worn('hair_rehmanpolanski_hair_bun_brown', 384), 'tail': worn('hair_ponytail01', 384), 'bob': worn('hair_toigo_curled_under_bob', 320),
                'long': worn('hair_long01', 448), 'wrap': hd.wrap, 'beanie': hd.beanie, 'drape': hd.drape}
    return {'short': short(.011, 250), 'puffs': puffs, 'tail': worn('hair_ponytail01', 320), 'cap': hd.cap, 'beanie': hd.beanie}


def far(pieces, triangles, size):
    """A whole figure, or a head, in a handful of triangles: one skin around everything, thinned out."""
    q = mesh.join(pieces)
    closed, faces = mesh.cap(q.points, q.faces)
    for coarse in (1, 1.6, 2.4, 3.4):
        points, now = mesh.solid(closed, faces, size * coarse, 1)
        whole = mesh.carry(q, points, now)
        # Loose strands and gaps are gone at this distance
        label = mesh.parts(whole.faces, len(whole.points))
        whole = mesh.keep(whole, label == np.bincount(label).argmax())
        out = mesh.thin(whole, triangles, own=.5)
        if len(out.faces) <= triangles:
            break
    # The colour of a triangle is that of most of what it stands for
    where = mesh.tree(q.points, q.faces)
    zones = []
    for t in out.points[out.faces]:
        votes = [q.zones[where.find_nearest(mesh.Vector(w @ t))[2]] for w in WEIGHTS]
        zones.append(np.bincount(votes).argmax())
    return mesh.replace(out, zones=np.array(zones))


def mid(near, triangles):
    """A head of hair for the middle distance. Ropes and strands that do not get simpler on their own melt into one shape."""
    out = mesh.thin(near, triangles, own=.3)
    for size in (.012, .018, .026):
        if len(out.faces) <= triangles:
            break
        points, faces = mesh.solid(*mesh.cap(near.points, near.faces), size, 2)
        out = mesh.thin(mesh.carry(near, points, faces), triangles, own=.3)
    return out


WEIGHTS = np.array([(1, 1, 1), (2, 1, 1), (1, 2, 1), (1, 1, 2), (4, 1, 1), (1, 4, 1), (1, 1, 4), (3, 3, 1), (1, 3, 3), (3, 1, 3)], float)
WEIGHTS /= WEIGHTS.sum(1, keepdims=True)


def shaded(piece, body, others=(), low='stand', high='hang'):
    """How open every point lies, measured while the figure stands at ease."""
    f = things.pose(body.joints, low, high, .1)
    q = mesh.join([wide(p) for p in (piece, *others)])
    points, normals = skinned(q, f)
    return mesh.openness(points, normals, q.faces)[:len(piece.points)]


def wide(p):
    """Shares for all bones, with those of the things."""
    if p.share.shape[1] == len(things.ALL):
        return p
    return mesh.replace(p, share=np.pad(p.share, ((0, 0), (0, len(things.ALL) - p.share.shape[1]))))


def skinned(q, f):
    points, normals = np.zeros_like(q.points), np.zeros_like(q.points)
    for b, name in enumerate(things.ALL):
        w = q.share[:, b:b + 1]
        if w.max() == 0:
            continue
        if name == 'root':
            r, at, j = np.eye(3), np.zeros(3), np.zeros(3)
        elif name == 'prop':
            r, at, j = *f.prop, np.zeros(3)
        else:
            r, at, j = f.r[name], f.at(name), f.of(name)
        points += w * ((q.points - j) @ r.T + at)
        normals += w * (q.normals @ r.T)
    return points, normals / np.maximum(np.linalg.norm(normals, axis=1, keepdims=True), 1e-9)


def build(only):
    STORE.mkdir(parents=True, exist_ok=True)

    def make(name, work):
        file = STORE / (name.replace(' ', '_').replace('/', '-') + '.pkl')
        if file.exists() and (not only or name not in only and name.split('/')[0] + '/*' not in only):
            return pickle.loads(file.read_bytes())
        out = work()
        file.write_bytes(pickle.dumps(out))
        print(name, [len(p.faces) for p in (out if isinstance(out, list) else [out])], flush=True)
        return out

    figures = {}
    for body, dress, faces in bodies():
        who = body.name
        skull = [hd.Head(body, **dial) for dial in faces]
        for i, h in enumerate(skull):
            def face(h=h):
                near = h.face()
                return [near, mesh.thin(near, MIDDLE_HEAD, own=.2)]
            figures[f'{who}/face/{i}'] = make(f'{who}/face/{i}', face)
        first = figures[f'{who}/face/0'][0]

        def bald():
            return [far([first], FAR_HEAD, .014)]
        figures[f'{who}/hair/none'] = make(f'{who}/hair/none', bald)
        for name, grow in hairs(who).items():
            def hair(grow=grow):
                near = grow(skull[0])
                near = mesh.thin(near, 448)
                near.open_ = shaded(near, body, [first])
                return [near, mid(near, MIDDLE_HEAD), far([near, first], FAR_HEAD, .014)]
            figures[f'{who}/hair/{name}'] = make(f'{who}/hair/{name}', hair)
        for o in dress(body):
            def outfit(o=o):
                near, middle = outfits.finish(o)
                near.open_ = shaded(near, body, [first])
                return [near, middle, far([near], FAR_BODY, .024)]
            figures[f'{who}/body/{o.name}'] = make(f'{who}/body/{o.name}', outfit)
        if who == 'man':
            for name, work in {
                'phone': lambda: things.telephone(body.joints), 'camera': lambda: things.camera(body.joints), 'cup': lambda: things.cup(body.joints), 'umbrella': lambda: things.umbrella(body.joints),
                'cane': lambda: things.stick(body.joints), 'backpack': lambda: things.backpack(body), 'bag': lambda: things.shoulder_bag(body), 'guitar': lambda: things.guitar(body.joints),
                'saxophone': lambda: things.saxophone(body.joints), 'rod': lambda: things.fishing_rod(body.joints), 'stroller': things.stroller, 'wheelchair': things.wheelchair, 'bicycle': things.bicycle,
                'lead small': lambda: things.lead(body.joints, .8), 'lead large': lambda: things.lead(body.joints, 1.06),
            }.items():
                def thing(work=work):
                    p = work()
                    return [p, mesh.thin(p, 192, own=.3) if len(p.faces) > 192 else p]
                figures[f'thing/{name}'] = make(f'thing/{name}', thing)
        figures[f'{who}/frame'] = dict(joints=body.joints, eye=skull[0].eye, mouth=skull[0].mouth, chin=skull[0].chin, top=skull[0].top)

    def dog():
        fine, order, joints = things.dog()
        near = mesh.thin(fine, 448, own=.1)
        near.open_ = mesh.openness(near.points, near.normals, near.faces)
        out = [near, mesh.thin(fine, 192, own=.2), mesh.thin(fine, 64, own=.3)]
        for p in out:
            p.order, p.joints = order, joints
        return out
    figures['dog'] = make('dog', dog)
    return figures


# ---- files ----------------------------------------------------------------------------------------------------------------

def write(path, head, arrays):
    """gzip of: length of the head, head as JSON, then the arrays, each at a multiple of four bytes."""
    blobs, at = [], 0
    head['arrays'] = {}
    for name, a in arrays.items():
        raw = a.tobytes()
        head['arrays'][name] = [a.dtype.str[1:], at, a.size]
        raw += b'\0' * (-len(raw) % 4)
        blobs.append(raw)
        at += len(raw)
    text = json.dumps(head, separators=(',', ':')).encode()
    text += b' ' * (-(len(text) + 4) % 4)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(gzip.compress(len(text).to_bytes(4, 'little') + text + b''.join(blobs), 9, mtime=0))
    print(path, path.stat().st_size)


def oct_(n):
    n = n / np.maximum(np.abs(n).sum(1, keepdims=True), 1e-9)
    p = n[:, :2].copy()
    low = n[:, 2] < 0
    p[low] = ((1 - np.abs(n[:, [1, 0]])) * np.where(n[:, :2] >= 0, 1, -1))[low]
    return np.round(p * 127).astype(np.int8)


TURN = np.array([-1, 1, -1.0])  # from the axes of the body meshes to those of the scene, where models look along -Z


def pack(figures):
    """One block of points for everything. Points are put in the order of use and written as differences: small numbers."""
    pieces, cols = [], {k: [] for k in ('points', 'heavy', 'normals', 'bones', 'weight', 'paint', 'open', 'zones', 'faces')}
    for name, levels in figures.items():
        if name.endswith('/frame'):
            continue
        for level, p in enumerate(levels):
            order = getattr(p, 'order', None)
            names = [{'waist': 'waist'}.get(b, b) for b in (order or things.ALL)]
            to = np.array([SLOTS.index(b) for b in names])
            f = p.faces
            _, first = np.unique(f.ravel(), return_index=True)
            use = f.ravel()[np.sort(first)]
            back = np.full(len(p.points), -1)
            back[use] = np.arange(len(use))
            f = back[f]
            share = p.share[use]
            top = np.argsort(-share, 1)[:, :2] if share.shape[1] > 1 else np.zeros((len(use), 2), int)
            w = np.take_along_axis(share, top, 1)
            part = w[:, 0] / np.maximum(w.sum(1), 1e-9)
            two = part < .985
            bones = to[top]
            bones[~two, 1] = bones[~two, 0]
            pts = np.round(p.points[use] * TURN * 1e4).astype(np.int32)
            cols['points'].append(np.diff(pts, axis=0, prepend=np.zeros((1, 3), int)).astype(np.int16))
            cols['heavy'].append(np.clip(np.round(p.heavy[use, :3] * TURN * 800), -127, 127).astype(np.int8))
            cols['normals'].append(oct_(p.normals[use] * TURN))
            cols['bones'].append(bones.astype(np.uint8))
            cols['weight'].append(np.where(two, np.round(part * 63), 63).astype(np.uint8))
            cols['paint'].append(np.round(np.clip(p.paint[use], 0, 1) * 63).astype(np.uint8))
            cols['open'].append(np.round(np.clip(getattr(p, 'open_', np.full(len(p.points), .8))[use], 0, 1) * 63).astype(np.uint8))
            cols['zones'].append(p.zones.astype(np.uint8))
            high = np.maximum.accumulate(np.concatenate([[-1], f.ravel()]))[:-1] + 1
            cols['faces'].append((high - f.ravel()).astype(np.uint16))
            pieces.append([name, level, len(use), len(f)])
    arrays = {k: np.concatenate(v) for k, v in cols.items()}
    for k in ('points', 'heavy', 'normals', 'bones'):
        arrays[k] = arrays[k].T.copy()
    frames = {}
    for who in ('man', 'woman', 'child'):
        r = figures[f'{who}/frame']
        frames[who] = {'eye': (r['eye'] * TURN).round(4).tolist(), 'mouth': (r['mouth'] * TURN).round(4).tolist(), 'chin': round(float(r['chin']), 4), 'top': round(float(r['top']), 4)}
    write(OUT / 'models' / 'people.bin', {'pieces': pieces, 'frames': frames}, arrays)


def quats(m):
    from scipy.spatial.transform import Rotation
    q = Rotation.from_matrix(m.reshape(-1, 3, 3)).as_quat().reshape(*m.shape[:-2], 4)
    q[..., 0] *= -1
    q[..., 2] *= -1
    # No jump of sign from frame to frame
    for i in range(1, len(q)):
        turned = (q[i] * q[i - 1]).sum(-1) < 0
        q[i][turned] *= -1
    return np.round(q * 32767).astype(np.int16)


def movements(figures):
    """Turns of all bones in every loop. The lower halves are made for each skeleton, so that feet touch the ground."""
    clips, cols, at = [], [], 0
    skeletons = {who: figures[f'{who}/frame']['joints'] for who in ('man', 'woman', 'child')}

    def store(turns, places=None):
        nonlocal at
        block = [np.diff(turns.astype(np.int32), axis=0, prepend=0).astype(np.int16).transpose(1, 2, 0).ravel()]
        if places is not None:
            block.append(np.diff(np.round(places * TURN * 1e4).astype(np.int32), axis=0, prepend=0).astype(np.int16).transpose(1, 2, 0).ravel())
        for b in block:
            cols.append(b)
            at += len(b)

    names = {}
    for c in motion.CLIPS:
        phases = np.arange(c.frames + 1) / c.frames
        info = {'name': c.name, 'frames': c.frames, 'seconds': c.seconds, 'beats': c.beats}
        if c.half in ('low', 'both'):
            info['low'] = at
            info['stride'] = [round(float(c.stride * motion.Figure(j).leg), 4) for j in skeletons.values()] if c.stride else 0
            for j in skeletons.values():
                turns, places = [], []
                for t in phases:
                    f = motion.Figure(j)
                    c.make(f, t % 1 if t < 1 else 0)
                    turns.append([*[f.r[b] for b in LOW[:9]], motion.trunk_of(f), f.prop[0]])
                    places.append([f.root, f.prop[1]])
                store(quats(np.array(turns)), np.array(places))
        if c.half in ('high', 'both'):
            info['high'] = at
            turns = []
            for t in phases:
                f = motion.Figure(skeletons['man'])
                c.make(f, t if t < 1 else 0)
                base = motion.trunk_of(f) if c.half == 'both' else np.eye(3)
                turns.append([base.T @ f.r[b] for b in motion.HIGH])
            store(quats(np.array(turns)))
        clips.append(info)
    dog = figures['dog'][0]
    for name, (frames, seconds, stride) in motion.DOG_CLIPS.items():
        info = {'name': name, 'frames': frames, 'seconds': seconds, 'beats': 0, 'low': at, 'stride': [stride]}
        turns, places = [], []
        for t in np.arange(frames + 1) / frames:
            r, root = motion.dog_pose(name, t % 1 if t < 1 else 0, dog.joints, dog.order)
            turns.append([r.get(b, np.eye(3)) for b in LOW[:11]])
            places.append([root, np.zeros(3)])
        store(quats(np.array(turns)), np.array(places))
        clips.append(info)
    parents = {**{b: sk.BONES[p] if p >= 0 else None for b, p in zip(sk.BONES, sk.PARENT)}}
    head = {'low': LOW, 'high': motion.HIGH, 'parents': parents, 'clips': clips,
            'joints': {who: {b: (j[i] * TURN).round(5).tolist() for i, b in enumerate(sk.BONES)} for who, j in skeletons.items()}
            | {'dog': {b: (dog.joints[i] * TURN).round(5).tolist() for i, b in enumerate(dog.order)}}}
    write(OUT / 'people' / 'motion.bin', head, {'turns': np.concatenate(cols)})


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('--only', default='')
    p.add_argument('--motion', action='store_true', help='renew the movement only')
    a = p.parse_args()
    f = build([x for x in a.only.split(',') if x])
    movements(f)
    if not a.motion:
        pack(f)
