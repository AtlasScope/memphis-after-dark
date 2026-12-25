"""Hedges and shrubs that hold up close by: a dark lumpy body in the main mesh, sprays of leaves over it in the fine one."""
import numpy as np

from mesh_format import PLANTING


def foliage(b, fine, p, nrm, tri, tone, rng, density=70, size=0.125):
    """Adds a body (corners, normals, triangles) and scatters leaves over its surface, so many to the square metre."""
    p, nrm, tri, tone = np.asarray(p, float), np.asarray(nrm, float), np.asarray(tri, int), np.asarray(tone, float)
    shade = np.clip(tone * (0.62 + 0.22 * rng.random((len(p), 1))), 0, 255)
    b.add(p, nrm, tri, uv=p[:, [0, 2]], color=shade, mat=PLANTING)
    a, c, d = p[tri[:, 0]], p[tri[:, 1]], p[tri[:, 2]]
    area = np.linalg.norm(np.cross(c - a, d - a), axis=1) / 2
    n = int(area.sum() * density)
    k = rng.choice(len(tri), n, p=area / area.sum())
    u, v = rng.random((2, n, 1))
    over = u + v > 1
    u, v = np.where(over, 1 - u, u), np.where(over, 1 - v, v)
    at = a[k] + (c - a)[k] * u + (d - a)[k] * v
    out = nrm[tri[k, 0]] * (1 - u - v) + nrm[tri[k, 1]] * u + nrm[tri[k, 2]] * v
    out /= np.linalg.norm(out, axis=1, keepdims=True)
    # Every spray leans its own way, but shows its face to whoever looks at the bush.
    face = out + rng.normal(0, 0.55, (n, 3))
    face /= np.linalg.norm(face, axis=1, keepdims=True)
    face[np.sum(face * out, 1) < 0.1] = out[np.sum(face * out, 1) < 0.1]
    along = np.cross(face, rng.normal(size=(n, 3)))
    along /= np.linalg.norm(along, axis=1, keepdims=True)
    side = np.cross(face, along)
    long = size * (0.7 + 0.6 * rng.random((n, 1)))
    o = at + out * long * 0.3
    q = np.stack([o - along * long * 0.5, o + side * long * 0.24, o + along * long * 0.5, o - side * long * 0.24], 1)
    t = np.arange(n)[:, None] * 4
    faces = np.concatenate([t + [0, 2, 1], t + [0, 3, 2]])
    turned = np.cross(q[:, 2] - q[:, 0], q[:, 1] - q[:, 0])
    if np.mean(np.sum(turned * face, 1)) < 0:
        faces = faces[:, ::-1]
    light = 0.8 * out + 0.45 * face
    light /= np.linalg.norm(light, axis=1, keepdims=True)
    colour = np.clip(tone * (0.72 + 0.62 * rng.random((n, 1))) + rng.normal(0, 5, (n, 3)) * [1.2, 0.6, 0.6], 0, 255)
    fine.add(q.reshape(-1, 3), np.repeat(light, 4, 0), faces, uv=q.reshape(-1, 3)[:, [0, 2]], color=np.repeat(colour, 4, 0), mat=PLANTING)


def shrub(b, fine, at, r, h, tone, rng, density=80, square=0.85, size=0.125):
    """One bush standing at a point of the mesh. square: below 1 for a clipped one with a flatter top."""
    rows, cols = 6, 10
    phi, th = np.linspace(-0.45, np.pi / 2, rows)[:, None], np.linspace(0, 2 * np.pi, cols, endpoint=False)[None] + rng.random()
    bend = lambda x: np.sign(x) * np.abs(x) ** square
    lump = 1 + np.clip(rng.normal(0, 0.09, (rows, cols)), -0.16, 0.16)
    lump[-1] = lump[-1, 0]
    rise = 0.34 + 0.66 * bend(np.sin(phi)) * lump
    x, z = r * bend(np.cos(phi)) * np.cos(th) * lump, r * bend(np.cos(phi)) * np.sin(th) * lump
    p = np.stack([x, np.broadcast_to(h * rise, x.shape), z], -1)
    nrm = np.stack([x / r**2, np.broadcast_to(np.sin(phi) / h, x.shape), z / r**2], -1)
    nrm /= np.linalg.norm(nrm, axis=2, keepdims=True)
    i, j = np.meshgrid(np.arange(rows - 1), np.arange(cols), indexing="ij")
    v = lambda i, j: (i * cols + j % cols).ravel()
    tri = np.concatenate([np.stack([v(i, j), v(i + 1, j), v(i + 1, j + 1)], 1), np.stack([v(i, j), v(i + 1, j + 1), v(i, j + 1)], 1)])
    q, m = p.reshape(-1, 3), nrm.reshape(-1, 3)
    f = np.cross(q[tri[:, 1]] - q[tri[:, 0]], q[tri[:, 2]] - q[tri[:, 0]])
    size2 = np.linalg.norm(f, axis=1)
    tri, f = tri[size2 > 1e-6], f[size2 > 1e-6]
    turn = np.sum(f * m[tri[:, 0]], 1) < 0
    tri[turn] = tri[turn][:, ::-1]
    foliage(b, fine, q + np.asarray(at, float), m, tri, tone, rng, density, size)


def hedge(b, fine, place, lu, lv, tall, tone, rng, density=62):
    """A clipped block with an uneven top. place(x, y, h) gives mesh positions for places inside the block."""
    n, m = max(4, round(lu / 0.45)), max(4, round(lv / 0.45))
    x, y = np.linspace(-lu / 2, lu / 2, n), np.linspace(-lv / 2, lv / 2, m)
    X, Y = np.meshgrid(x, y, indexing="ij")
    rim = np.minimum(np.minimum(X - x[0], x[-1] - X), np.minimum(Y - y[0], y[-1] - Y)) < 0.05
    # The rim is folded down to the ground a little inside the outline, so that the sides stand nearly upright.
    H = np.where(rim, 0.05, tall + 0.1 * rng.normal(size=X.shape).clip(-1.4, 1.4))
    X, Y = np.where(rim, X * 0.97, X * 1.03) + rng.normal(0, 0.05, X.shape), np.where(rim, Y * 0.97, Y * 1.03) + rng.normal(0, 0.05, X.shape)
    p = np.array([[place(X[i, j], Y[i, j], H[i, j]) for j in range(m)] for i in range(n)])
    nrm = np.cross(np.gradient(p, axis=1), np.gradient(p, axis=0))
    nrm[nrm[..., 1] < 0] *= -1
    nrm /= np.linalg.norm(nrm, axis=2, keepdims=True)
    i = np.arange(n - 1)[:, None] * m + np.arange(m - 1)[None]
    tri = np.concatenate([np.stack([i, i + m, i + m + 1], -1).reshape(-1, 3), np.stack([i, i + m + 1, i + 1], -1).reshape(-1, 3)])
    q = p.reshape(-1, 3)
    f = np.cross(q[tri[:, 1]] - q[tri[:, 0]], q[tri[:, 2]] - q[tri[:, 0]])
    tri[f[:, 1] < 0] = tri[f[:, 1] < 0][:, ::-1]
    foliage(b, fine, q, nrm.reshape(-1, 3), tri, tone, rng, density)
