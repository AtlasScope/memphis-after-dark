"""Shrubs, small conifers and grasses in tubs and beds that belong to the buildings. The trees come from elsewhere."""
import numpy as np

from .kit import PLANTING

LEAFY = 1950.0  # added to both uv of PLANTING, it makes solid.frag.glsl draw small leaves; uv in metres


def unit(v):
    return v / np.linalg.norm(v, axis=1, keepdims=True)


def leafy(q):
    """uv for a bed whose ground cover shows its leaves close by."""
    return LEAFY - 48 + q - q.min(0)


def bush(b, at, y, outline, tone, rng, sides=11, leaves=50, size=0.12, lump=0.07):
    """A lumpy body turned about its stem, and loose leaves that break its edge against the sky.

    outline: (radius, height above y) from the foot to the top, which must close. leaves: how many to the square metre.
    """
    r, h = np.asarray(outline, float).T
    t = np.arange(sides) * 2 * np.pi / sides + rng.random()
    way = np.stack([np.cos(t), 0 * t, -np.sin(t)], 1)
    p = way * (r[:, None] * (1 + rng.uniform(-lump, lump, (len(r), sides))))[..., None] + (at[0], y, -at[1])
    p[..., 1] += h[:, None] + rng.uniform(-lump, lump, (len(r), sides)) * r[:, None]
    dr, dh = np.gradient(r), np.gradient(h)
    n = (way * dh[:, None, None] - np.array([0, 1, 0]) * dr[:, None, None]) / np.hypot(dr, dh)[:, None, None]
    # The leaves are laid out from the top downwards, so that there is no seam.
    down = np.append(np.cumsum(np.hypot(np.diff(r), np.diff(h))[::-1])[::-1], 0)
    uv = LEAFY + down[:, None, None] * way[..., [0, 2]]
    i, j = np.meshgrid(np.arange(len(r) - 1), np.arange(sides), indexing="ij")
    k = lambda i, j: (i * sides + j % sides).ravel()
    tri = np.concatenate([np.stack([k(i, j), k(i, j + 1), k(i + 1, j + 1)], 1), np.stack([k(i, j), k(i + 1, j + 1), k(i + 1, j)], 1)])
    p, n, uv = p.reshape(-1, 3), n.reshape(-1, 3), uv.reshape(-1, 2)
    area = np.linalg.norm(np.cross(p[tri[:, 1]] - p[tri[:, 0]], p[tri[:, 2]] - p[tri[:, 0]]), axis=1) / 2
    tri, area = tri[area > 1e-5], area[area > 1e-5]
    tone = np.asarray(tone, float)
    b.add(p, n, tri, uv=uv, color=tone * rng.choice([0.62, 0.74, 0.86], (len(p), 1)), mat=PLANTING)
    pick = tri[rng.choice(len(tri), int(area.sum() * leaves), p=area / area.sum())]
    m, share = len(pick), rng.dirichlet((1, 1, 1), len(pick))
    foot, out, skin = (np.einsum("ni,nij->nj", share, a[pick]) for a in (p, n, uv))
    out = unit(out)
    side = unit(np.cross(out, rng.normal(size=(m, 3))))
    along = unit(np.cross(side, out) + out * rng.uniform(0.1, 1.0, (m, 1)))
    s = size * rng.uniform(0.7, 1.3, (m, 1))
    leaf = np.stack([foot + (side * 0.28 - along * 0.4) * s, foot - (side * 0.28 + along * 0.4) * s, foot + along * 0.7 * s], 1)
    light = unit(out + (0, 0.25, 0) + rng.normal(0, 0.25, (m, 3)))
    place = (skin[:, None] + np.array([(0.28, -0.4), (-0.28, -0.4), (0.0, 0.7)]) * s[:, None]).reshape(-1, 2)
    b.add(leaf.reshape(-1, 3), np.repeat(light, 3, 0), np.arange(3 * m).reshape(-1, 3), uv=place, mat=PLANTING,
          color=np.repeat(tone * rng.choice([0.7, 0.85, 1.0, 1.16], (m, 1)), 3, 0))


def mound(b, at, y, r, h, tone, rng, **kw):
    """A low round shrub, `r` wide at half its height `h`."""
    bush(b, at, y, [(0.82 * r, 0.0), (r, 0.3 * h), (0.93 * r, 0.6 * h), (0.62 * r, 0.87 * h), (0.0, h)], tone, rng, **kw)


def conifer(b, at, y, r, h, tone, rng, **kw):
    """A slim evergreen cone."""
    bush(b, at, y, [(0.55 * r, 0.0), (r, 0.12 * h), (0.84 * r, 0.34 * h), (0.6 * r, 0.58 * h), (0.33 * r, 0.8 * h), (0.0, h)], tone, rng, **kw)


def tuft(b, at, y, tall, tone, rng, blades=9):
    """Winter grass: narrow blades leaning outwards, seen from both sides."""
    t = rng.uniform(0, 2 * np.pi, blades)
    way, side = np.stack([np.cos(t), 0 * t, -np.sin(t)], 1), np.stack([np.sin(t), 0 * t, np.cos(t)], 1)
    h, lean = rng.uniform(0.6, 1.0, (blades, 1)) * tall, rng.uniform(0.1, 0.65, (blades, 1)) * tall
    foot = np.array([at[0], y, -at[1]]) + way * 0.04
    blade = np.stack([foot - side * 0.02, foot + side * 0.02, foot + way * lean + (0, 1, 0) * h], 1)
    n = np.repeat(unit(way * 0.5 + (0, 1.0, 0)), 3, 0)
    k = np.arange(3 * blades).reshape(-1, 3)
    b.add(blade.reshape(-1, 3), n, np.concatenate([k, k[:, ::-1]]), color=np.repeat(np.asarray(tone, float) * rng.choice([0.75, 0.95, 1.15], (blades, 1)), 3, 0), mat=PLANTING)
