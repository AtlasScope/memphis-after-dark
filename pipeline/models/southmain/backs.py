"""Backs for thin walls.

A mesh shows only the front of its faces, and a parapet, a canopy or a bracket is easily drawn from one side only. This walks round a
finished building on the pavement and flies round it. Every face that is seen from behind on the way gets a second one that looks back.
"""
import numpy as np
import shapely
import shapely.ops
from numba import njit

from mesh_format import LAMP, LIGHTBOX, MATTE, PAINT, SCREEN, SIGN

W, H = 440, 330


@njit(cache=True, fastmath=True)
def look(P, T, own, eye, turn, focus, hits):
    """Adds to `hits` how many pixels of every face are seen from behind from one place. Faces from `own` on only hide others."""
    near = 0.12
    V = np.empty_like(P)
    for i in range(len(P)):
        for k in range(3):
            V[i, k] = turn[k, 0] * (P[i, 0] - eye[0]) + turn[k, 1] * (P[i, 1] - eye[1]) + turn[k, 2] * (P[i, 2] - eye[2])
    depth, face, back = np.full((H, W), 1e30), np.full((H, W), -1, np.int64), np.zeros((H, W), np.uint8)
    q, X, Y, I = np.zeros((4, 3)), np.zeros(3), np.zeros(3), np.zeros(3)
    for t in range(len(T)):
        n = 0
        for k in range(3):  # what lies before the eye
            a, b = T[t, k], T[t, (k + 1) % 3]
            za, zb = V[a, 2], V[b, 2]
            if za > near:
                q[n] = V[a]
                n += 1
            if (za > near) != (zb > near):
                s = (near - za) / (zb - za)
                q[n] = V[a] + s * (V[b] - V[a])
                n += 1
        for f in range(1, n - 1):
            for k, j in ((0, 0), (1, f), (2, f + 1)):
                I[k] = 1 / q[j, 2]
                X[k], Y[k] = W / 2 + focus * q[j, 0] * I[k], H / 2 - focus * q[j, 1] * I[k]
            area = (X[1] - X[0]) * (Y[2] - Y[0]) - (X[2] - X[0]) * (Y[1] - Y[0])
            if abs(area) < 1e-9:
                continue
            x0, x1 = max(0, int(np.floor(X.min()))), min(W - 1, int(np.ceil(X.max())))
            y0, y1 = max(0, int(np.floor(Y.min()))), min(H - 1, int(np.ceil(Y.max())))
            behind = area > 0  # rows run down
            for y in range(y0, y1 + 1):
                for x in range(x0, x1 + 1):
                    px, py = x + 0.5, y + 0.5
                    a = ((X[1] - px) * (Y[2] - py) - (X[2] - px) * (Y[1] - py)) / area
                    b = ((X[2] - px) * (Y[0] - py) - (X[0] - px) * (Y[2] - py)) / area
                    c = 1 - a - b
                    if a < -1e-6 or b < -1e-6 or c < -1e-6:
                        continue
                    z = 1 / (a * I[0] + b * I[1] + c * I[2])
                    # A back counts only where it stands clearly in front of everything else: boards have two faces at one place.
                    if z < depth[y, x] - (0.03 if behind else 0.0) or (not behind and back[y, x] and z < depth[y, x] + 0.03):
                        depth[y, x], face[y, x], back[y, x] = z, t, 1 if behind else 0
    for y in range(1, H - 1):
        for x in range(1, W - 1):
            if back[y, x] and face[y, x] < own and (back[y - 1, x] or back[y + 1, x]) and (back[y, x - 1] or back[y, x + 1]):
                hits[face[y, x]] += 1


def camera(eye, at):
    """Axes of a view: right, up, forward."""
    f = np.asarray(at, float) - eye
    f /= np.linalg.norm(f)
    r = np.cross(f, (0.0, 1.0, 0.0))
    r /= np.linalg.norm(r)
    return np.stack([r, np.cross(r, f), f])


def places(p, plan, top):
    """Where to look from and at what: seven and twenty metres out on the pavement with eyes at 1.65 m, and from the air."""
    for out, step, rise in ((7.0, 9.0, 2.5), (22.0, 24.0, 6.0), (16.0, 24.0, None)):
        for part in shapely.get_parts(plan.buffer(out, join_style="mitre")):
            line = part.exterior
            for s in np.arange(0, line.length, max(step, line.length / 48)):
                e = line.interpolate(s)
                g = shapely.ops.nearest_points(plan, e)[0]
                if plan.distance(e) < out * 0.4:
                    continue
                d = np.array([g.x - e.x, g.y - e.y])
                g = np.array([g.x, g.y]) + (0 if rise else 9.0) * d / np.linalg.norm(d)
                y = p.low(e.x, e.y) + 1.65 if rise else top + 14.0
                yield np.array([e.x, y, -e.y]), np.array([g[0], y + rise if rise else top - 3.0, -g[1]])


def add(m, pick):
    """The picked faces of a mesh once more, turned round."""
    P, N, C, G, uv = (np.concatenate(q) for q in (m.p, m.n, m.c, m.g, m.uv))
    used, corner = np.unique(np.concatenate(m.i)[pick], return_inverse=True)
    pos, color, g = P[used].copy(), C[used].copy(), G[used].copy()
    pane = np.array([False] + [2 * q[2] > 0.97 * q[0] and 2 * q[3] > 0.97 * q[1] for q in m.presets])[pos[:, 3].astype(int)]
    glowing = np.isin(color[:, 3], (LAMP, LIGHTBOX, SIGN, SCREEN))
    color[pane] = (38, 40, 42, MATTE)
    color[glowing, :3] *= 0.6
    color[glowing, 3] = PAINT
    pos[:, 3] = 0
    g[:, 0] = 0
    for q, a in ((m.p, pos), (m.n, -N[used]), (m.c, color), (m.g, g), (m.uv, uv[used]), (m.i, corner.reshape(-1, 3)[:, ::-1] + m.count)):
        q.append(a)
    m.count += len(used)


def backs(p, least=6):
    """Looks at a finished plot from all sides and closes what shows its back. Returns the number of faces added."""
    meshes = [m for m in (p.b, p.d) if m.p]
    P, T, n = [], [], 0
    for m in meshes:
        P.append(np.concatenate(m.p)[:, :3])
        T.append(np.concatenate(m.i) + n)
        n += len(P[-1])
    own = sum(len(t) for t in T)
    rings = [shapely.Polygon([p.local(*q) for q in a["ring"]]).buffer(0) for a in p.places] or [shapely.MultiPoint(P[0][:, [0, 2]] * (1, -1)).convex_hull]
    plan = shapely.unary_union(rings)
    if plan.is_empty or plan.area < 0.5:
        return 0
    # The pavement hides what goes on below it.
    u0, v0, u1, v1 = plan.buffer(30).bounds
    step = max(2.5, max(u1 - u0, v1 - v0) / 60)
    U, S = np.arange(u0, u1 + step, step), np.arange(v0, v1 + step, step)
    k = len(U)
    P.append(np.array([(u, p.low(u, v), -v) for v in S for u in U]))
    i = (np.arange(len(S) - 1)[:, None] * k + np.arange(k - 1)[None]).ravel() + n
    T += [np.stack([i, i + 1, i + k + 1], 1), np.stack([i, i + k + 1, i + k], 1)]
    P, T = np.concatenate(P), np.concatenate(T)
    hits = np.zeros(len(T), np.int64)
    for eye, at in places(p, plan, P[:n, 1].max()):
        look(P, T, own, eye, camera(eye, at), H / 2 / np.tan(np.radians(42)), hits)
    first = total = 0
    for m in meshes:
        size = sum(len(q) for q in m.i)
        pick = np.flatnonzero(hits[first:first + size] >= (least if m is p.b else 2 * least))
        if len(pick):
            add(m, pick)
        first, total = first + size, total + len(pick)
    return total
