"""Small tools for cloth and skin: cut, cover, thin out without losing the folds, and see where light cannot reach."""
from dataclasses import dataclass, replace

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components


@dataclass
class Piece:
    """A part of a figure. Everything but the triangles is kept per point."""
    points: np.ndarray
    faces: np.ndarray
    share: np.ndarray  # of every bone
    heavy: np.ndarray  # where a heavy body puts the point instead, as a move
    zone: int = 0
    normals: np.ndarray | None = None
    paint: np.ndarray | None = None  # 0 to 1, free for each zone, see wardrobe.py
    zones: np.ndarray | None = None  # per triangle, where one piece has several
    loose: float = .07  # how far from the skin the cloth hangs at most, a skirt far more than a shirt

    def __post_init__(self):
        if self.normals is None:
            self.normals = smooth(self.points, self.faces)
        if self.paint is None:
            self.paint = np.zeros(len(self.points))
        if self.zones is None:
            self.zones = np.full(len(self.faces), self.zone)


def smooth(points, faces):
    """Point normals, every triangle counted by the angle it spans at the point."""
    p = points[faces]
    n = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0])
    n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-15)
    out = np.zeros_like(points, dtype=float)
    for k in range(3):
        a, b = p[:, (k + 1) % 3] - p[:, k], p[:, (k + 2) % 3] - p[:, k]
        c = (a * b).sum(1) / np.maximum(np.linalg.norm(a, axis=1) * np.linalg.norm(b, axis=1), 1e-15)
        np.add.at(out, faces[:, k], n * np.arccos(np.clip(c, -1, 1))[:, None])
    return out / np.maximum(np.linalg.norm(out, axis=1, keepdims=True), 1e-15)


def weld(points, faces, *others, step=1e-5):
    """Joins points that lie on each other: a texture has seams, cloth has none."""
    _, first, to = np.unique(np.round(points / step).astype(np.int64), axis=0, return_index=True, return_inverse=True)
    f = to.ravel()[faces]
    ok = (f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 0] != f[:, 2])
    return (points[first], f[ok], ok, *[o[first] for o in others])


def parts(faces, count):
    """Number of the connected part that each triangle belongs to."""
    e = np.concatenate([faces[:, [0, 1]], faces[:, [1, 2]]])
    _, label = connected_components(coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), shape=(count, count)), directed=False)
    return label[faces[:, 0]]


def keep(piece, mask):
    """Only the marked triangles, and only the points they need."""
    f = piece.faces[mask]
    used, to = np.unique(f, return_inverse=True)
    return replace(piece, points=piece.points[used], faces=to.reshape(-1, 3), share=piece.share[used], heavy=piece.heavy[used],
                   normals=piece.normals[used], paint=piece.paint[used], zones=piece.zones[mask])


def split(piece, d):
    """Cuts a piece where `d`, one number per point, changes its sign, keeps what is above zero and leaves a clean edge."""
    side = d > 0
    f, inside = piece.faces, side[piece.faces]
    count = inside.sum(1)
    arrays = [piece.points, piece.share, piece.heavy, piece.normals, piece.paint[:, None]]
    fresh = [[a] for a in arrays]
    made, new, zone = {}, [], []
    size = len(piece.points)

    def between(a, b):
        key = (min(a, b), max(a, b))
        if key not in made:
            t = d[a] / (d[a] - d[b])
            for store, arr in zip(fresh, arrays):
                store.append((arr[a] * (1 - t) + arr[b] * t)[None])
            made[key] = size + len(made)
        return made[key]

    for i in np.nonzero((count == 1) | (count == 2))[0]:
        a, b, c = f[i]
        for _ in range(3):
            if (count[i] == 1 and side[a]) or (count[i] == 2 and not side[a]):
                break
            a, b, c = b, c, a
        p, q = between(a, b), between(a, c)
        if count[i] == 1:
            new.append((a, p, q))
            zone.append(piece.zones[i])
        else:
            new += [(p, b, c), (p, c, q)]
            zone += [piece.zones[i]] * 2
    whole = count == 3
    pts, share, heavy, normals, paint = [np.concatenate(s) for s in fresh]
    faces = np.concatenate([f[whole], np.array(new, int).reshape(-1, 3)])
    out = replace(piece, points=pts, faces=faces, share=share, heavy=heavy, normals=normals, paint=paint[:, 0], zones=np.concatenate([piece.zones[whole], np.array(zone, int)]))
    return keep(out, np.ones(len(faces), bool))


def tree(points, faces):
    return BVHTree.FromPolygons([Vector(p) for p in points], faces.tolist())


def rays(where, start, way, reach):
    """Distance to the first thing hit, or infinity."""
    out = np.full(len(start), np.inf)
    for i, (s, w) in enumerate(zip(start, way)):
        hit = where.ray_cast(Vector(s), Vector(w), reach)
        if hit[0] is not None:
            out[i] = hit[3]
    return out


def outside(piece, body, reach=.05):
    """Takes away the inner layer of a garment that nobody sees: cloth that looks at the skin close by."""
    p = piece.points[piece.faces]
    n = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0])
    n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-15)
    where = tree(body.points, body.faces)
    inner = np.zeros(len(p), bool)
    for i, (c, w) in enumerate(zip(p.mean(1), n)):
        at, normal, _, far = where.find_nearest(Vector(c))
        inner[i] = far < reach and np.dot(w, normal) < -.25
    out = keep(piece, ~inner)
    return replace(out, normals=smooth(out.points, out.faces))


def patch(piece, where):
    """Closes the holes whose middle satisfies `where`, for example the slit between the lips."""
    f = piece.faces
    e = np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]])
    known = set(map(tuple, e.tolist()))
    edge = np.array([(b, a) for a, b in e.tolist() if (b, a) not in known]).reshape(-1, 2)
    if not len(edge):
        return piece
    _, label = connected_components(coo_matrix((np.ones(len(edge)), (edge[:, 0], edge[:, 1])), shape=(len(piece.points),) * 2), directed=False)
    out, faces, count = [[a] for a in (piece.points, piece.share, piece.heavy, piece.normals, piece.paint)], [f], len(piece.points)
    for k in np.unique(label[edge[:, 0]]):
        ring = edge[label[edge[:, 0]] == k]
        i = np.unique(ring)
        if where(piece.points[i].mean(0)):
            faces.append(np.column_stack([ring, np.full(len(ring), count)]))
            for store, a in zip(out, (piece.points, piece.share, piece.heavy, piece.normals, piece.paint)):
                store.append(a[i].mean(0, keepdims=True))
            count += 1
    faces = np.concatenate(faces)
    zones = np.concatenate([piece.zones, np.full(len(faces) - len(f), piece.zones[0])])
    return Piece(np.concatenate(out[0]), faces, np.concatenate(out[1]), np.concatenate(out[2]), piece.zone, np.concatenate(out[3]), np.concatenate(out[4]), zones)


def seen(piece, others=(), around=40, reach=1.0, least=1):
    """Only the triangles that somebody outside can see, not the inside of a mouth or of an eye socket."""
    shell = join([piece, *others]) if others else piece
    where = tree(shell.points, shell.faces)
    p = piece.points[piece.faces]
    n = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0])
    n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-15)
    k = np.arange(around) + .5
    z = 1 - 2 * k / around
    ways = np.stack([np.sqrt(1 - z * z) * np.cos(2.39996 * k), z, np.sqrt(1 - z * z) * np.sin(2.39996 * k)], -1)
    free = np.zeros(len(p), int)
    for i, (c, w) in enumerate(zip(p.mean(1), n)):
        for d in ways[ways @ w > .1]:
            if where.ray_cast(Vector(c + w * 2e-4), Vector(d), reach)[0] is None:
                free[i] += 1
                if free[i] >= least:
                    break
    return keep(piece, free >= least)


def cover(skin, garments, rings=1):
    """The skin that shows: what no cloth covers, and a little more so that no gap opens when the body bends."""
    hidden, wide = np.zeros(len(skin.points), bool), np.zeros(len(skin.points), bool)
    for g in garments:
        # From a little under the skin, because tight cloth may dip below it
        hit = np.isfinite(rays(tree(g.points, g.faces), skin.points - skin.normals * .012, skin.normals, g.loose + .012))
        hidden |= hit
        if g.loose > .1:
            wide |= hit
    under = hidden.copy()
    for i in range(rings + 1):
        seen = ~hidden[skin.faces].all(1)
        free = np.zeros(len(skin.points), bool)
        free[skin.faces[seen].ravel()] = True
        # Under a skirt the leg goes on a little further up, one looks into it from below
        hidden &= ~(free & (wide | (i < rings)))
    seen = ~hidden[skin.faces].all(1)
    # What lies under cloth gives way a little, so that no knee comes through
    return keep(replace(skin, points=skin.points - skin.normals * np.where(under, np.where(wide, .014, .006), 0)[:, None]), seen)


def clear(piece, body, gap=.004, within=.05):
    """Pushes cloth out of the skin where smoothing drew it in."""
    where = tree(body.points, body.faces)
    points = piece.points.copy()
    for i, p in enumerate(points):
        at, n, _, far = where.find_nearest(Vector(p))
        d = (p - np.array(at)) @ np.array(n)
        if d < gap and far < within:
            points[i] += np.array(n) * (gap - d)
    return replace(piece, points=points, normals=smooth(points, piece.faces))


def thin(piece, triangles, lens=None, own=0.0):
    """Fewer triangles in the same shape. The normals of the fine shape stay, so the folds still catch the light.

    `lens` enlarges places that deserve more triangles, one factor per point; `own` is the share of the normals that
    comes from the new triangles, for shapes that live by their planes."""
    if len(piece.faces) <= triangles:
        return piece
    centre = piece.points.mean(0)
    shown = piece.points if lens is None else centre + (piece.points - centre) * lens[:, None]
    mesh = bpy.data.meshes.new('piece')
    mesh.from_pydata(shown.tolist(), [], piece.faces.tolist())
    body = bpy.data.objects.new('piece', mesh)
    bpy.context.scene.collection.objects.link(body)
    m = body.modifiers.new('thin', 'DECIMATE')
    m.ratio = triangles / len(piece.faces)
    m.use_collapse_triangulate = True
    points, faces = read(body)
    bpy.data.objects.remove(body)
    bpy.data.meshes.remove(mesh)
    if lens is None:
        out = carry(piece, points, faces)
    else:
        out = carry(replace(piece, points=shown, heavy=np.concatenate([piece.heavy, piece.points], 1)), points, faces)
        out = replace(out, points=out.heavy[:, 3:], heavy=out.heavy[:, :3])
    if own:
        n = out.normals * (1 - own) + smooth(out.points, out.faces) * own
        out = replace(out, normals=n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9))
    return out


def read(body):
    graph = bpy.context.evaluated_depsgraph_get()
    done = body.evaluated_get(graph).to_mesh()
    v = np.empty(len(done.vertices) * 3)
    done.vertices.foreach_get('co', v)
    done.calc_loop_triangles()
    f = np.empty(len(done.loop_triangles) * 3, np.int32)
    done.loop_triangles.foreach_get('vertices', f)
    return v.reshape(-1, 3), f.reshape(-1, 3)


def solid(points, faces, size, even=2):
    """One closed skin around everything, with the voxel size as its finest detail. Slits and inner layers disappear."""
    mesh = bpy.data.meshes.new('solid')
    mesh.from_pydata(points.tolist(), [], faces.tolist())
    body = bpy.data.objects.new('solid', mesh)
    bpy.context.scene.collection.objects.link(body)
    m = body.modifiers.new('voxels', 'REMESH')
    m.mode, m.voxel_size, m.adaptivity = 'VOXEL', size, 0
    if even:
        g = body.modifiers.new('even', 'SMOOTH')
        g.factor, g.iterations = .5, even
    out = read(body)
    bpy.data.objects.remove(body)
    bpy.data.meshes.remove(mesh)
    return out


def cap(points, faces):
    """Closes every open edge with a fan, so that a cut neck or sleeve has an inside."""
    e = np.concatenate([faces[:, [0, 1]], faces[:, [1, 2]], faces[:, [2, 0]]])
    known = set(map(tuple, e.tolist()))
    edge = np.array([(b, a) for a, b in e.tolist() if (b, a) not in known]).reshape(-1, 2)
    if not len(edge):
        return points, faces
    _, label = connected_components(coo_matrix((np.ones(len(edge)), (edge[:, 0], edge[:, 1])), shape=(len(points),) * 2), directed=False)
    more, new = [], []
    for k in np.unique(label[edge[:, 0]]):
        ring = edge[label[edge[:, 0]] == k]
        new.append(np.column_stack([ring, np.full(len(ring), len(points) + len(more))]))
        more.append(points[np.unique(ring)].mean(0))
    return np.concatenate([points, more]), np.concatenate([faces, *new])


def carry(piece, points, faces):
    """Gives a new surface the bones, normals and paint of the nearest place on the old one."""
    where = tree(piece.points, piece.faces)
    n = len(points)
    share, heavy, normals, paint = np.zeros((n, piece.share.shape[1])), np.zeros((n, piece.heavy.shape[1])), np.zeros((n, 3)), np.zeros(n)
    own = smooth(points, faces)
    of = np.zeros(n, int)
    for i, p in enumerate(points):
        at, _, index, _ = where.find_nearest(Vector(p))
        a, b, c = piece.points[piece.faces[index]]
        q = np.array(at)
        area = np.cross(b - a, c - a)
        s = max(area @ area, 1e-20)
        u, v = np.cross(c - b, q - b) @ area / s, np.cross(a - c, q - c) @ area / s
        w = np.clip([u, v, 1 - u - v], 0, 1)
        w /= w.sum()
        t = piece.faces[index]
        share[i], heavy[i], normals[i], paint[i] = w @ piece.share[t], w @ piece.heavy[t], w @ piece.normals[t], w @ piece.paint[t]
        of[i] = piece.zones[index]
    # On an edge the nearest place may look the other way
    normals = np.where(((normals * own).sum(1) < .2)[:, None], own, normals)
    normals /= np.maximum(np.linalg.norm(normals, axis=1, keepdims=True), 1e-12)
    if len(np.unique(piece.zones)) > 1:
        zones = np.array([piece.zones[where.find_nearest(Vector(c))[2]] for c in points[faces].mean(1)])
    else:
        zones = np.full(len(faces), piece.zones[0])
    return replace(piece, points=points, faces=faces, share=share, heavy=heavy, normals=normals, paint=paint, zones=zones)


def join(pieces):
    """Several pieces as one."""
    start = np.cumsum([0] + [len(p.points) for p in pieces])
    return Piece(points=np.concatenate([p.points for p in pieces]), faces=np.concatenate([p.faces + s for p, s in zip(pieces, start)]),
                 share=np.concatenate([p.share for p in pieces]), heavy=np.concatenate([p.heavy for p in pieces]),
                 normals=np.concatenate([p.normals for p in pieces]), paint=np.concatenate([p.paint for p in pieces]),
                 zones=np.concatenate([p.zones for p in pieces]))


def openness(points, normals, faces, around=48, reach=.6, ground=True):
    """How much of the sky and of the lit surroundings a point sees past the rest of the figure, from 0 to 1."""
    where = tree(points, faces)
    k = np.arange(around) + .5
    z = 1 - k / around
    r, a = np.sqrt(1 - z * z), np.pi * (1 + 5 ** .5) * k
    local = np.stack([r * np.cos(a), r * np.sin(a), z], -1)
    out = np.zeros(len(points))
    for i, (p, n) in enumerate(zip(points, normals)):
        if n @ n < .5:
            n = np.array([0, 1.0, 0])
        t = np.cross(n, (0, 1, 0) if abs(n[1]) < .9 else (1, 0, 0))
        t /= np.linalg.norm(t)
        ways = local @ np.stack([t, np.cross(n, t), n])
        total = seen = 0
        for w, c in zip(ways, z):
            total += c
            # The floor is close and dark, it takes part of the light from below
            free = 1 - .5 * max(-w[1], 0) if ground else 1
            if where.ray_cast(Vector(p + n * .004), Vector(w), reach)[0] is None:
                seen += c * free
        out[i] = seen / total
    return out
