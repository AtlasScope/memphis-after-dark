"""Uphill side of the Bluff Walk: a low wall of squared stone that holds the slope below the gardens.

The walk runs three metres below the gardens of the houses. Where the wall stands and how high the ground behind it lies comes
from the lidar of 2017 (ground_detail/bluff_wall.py), its pale cap from the picture of June 2025. The row of shrubs above it
is in that picture too; that most of them are evergreen is a guess.
"""
from .bluff import CAP, LIMESTONE, offset
from .kit import *
import bluff_wall  # noqa: E402

THICK = 0.40
SHRUBS = 3.3  # metres from the wall to the middle of the row
FACES = [face for faces in bluff_wall.FACES.values() for face in faces]


def stretch(b, site, line, s0, s1):
    s = np.linspace(s0, s1, max(2, int(round((s1 - s0) / 3.0)) + 1))
    foot = shapely.get_coordinates(shapely.line_interpolate_point(line, s))
    side = lambda d: offset(foot, -d)  # uphill lies to the left of someone walking south
    path = ground(side(-bluff_wall.LEVEL))
    # The cap follows the ground behind it, evened out
    top = bluff_wall.tops(foot, foot - side(1.0), np.zeros(len(foot)), ground)
    k = np.array([1, 2, 3, 2, 1]) / 9
    top = path + np.convolve(np.pad(top, 2, mode="edge"), k, mode="valid")
    front = -bluff_wall.FRONT
    face, back = side(front), side(front + THICK)
    lip, rear = side(front - 0.05), side(front + THICK + 0.05)
    P = lambda a, i, y: site.p(*a[i], y)
    tone = np.array(LIMESTONE) * 0.9
    for i in range(len(s) - 1):
        j = i + 1
        uv = [(ROCKY + s[i], 0), (ROCKY + s[j], 0), (ROCKY + s[j], top[j] - path[j] + 0.5), (ROCKY + s[i], top[i] - path[i] + 0.5)]
        v = [P(face, i, path[i] - 0.5), P(face, j, path[j] - 0.5), P(face, j, top[j] - 0.10), P(face, i, top[i] - 0.10)]
        quad(b, v, uv=uv, color=tone, mat=STONE)
        for u in ([P(lip, i, top[i] - 0.10), P(lip, j, top[j] - 0.10), P(lip, j, top[j]), P(lip, i, top[i])],
                  [P(lip, i, top[i]), P(lip, j, top[j]), P(rear, j, top[j]), P(rear, i, top[i])],
                  [P(rear, j, top[j] - 0.4), P(rear, i, top[i] - 0.4), P(rear, i, top[i]), P(rear, j, top[j])]):
            quad(b, u, color=np.array(CAP) * 1.15, mat=STONE)
    for i, way in ((0, 1), (len(s) - 1, -1)):
        v = [P(back, i, path[i] - 0.5), P(face, i, path[i] - 0.5), P(face, i, top[i]), P(back, i, top[i])]
        quad(b, v if way > 0 else v[::-1], color=tone, mat=STONE)


def hedge(f, site, line, s0, s1, seed):
    """The row of shrubs at the edge of the gardens: every bush a height and tone of its own, a skin of small leaves, loose sprays."""
    rng = np.random.default_rng(seed)
    n = int((s1 - s0) / 0.65)
    s = np.linspace(s0, s1, 2 * (n // 2) + 1)
    at_ = lambda q: shapely.get_coordinates(shapely.line_interpolate_point(line, np.clip(q, 0, line.length)))
    p, t = at_(s), at_(s + 0.4) - at_(s - 0.4)
    t /= np.linalg.norm(t, axis=1, keepdims=True)
    up_hill = np.stack([-t[:, 1], t[:, 0]], 1)
    m = 9
    a = np.linspace(0, np.pi, m)
    bush = (np.arange(len(s)) + 1) // 2  # its middle and the gap behind it
    gap = np.arange(len(s)) % 2 == 0
    tall = rng.uniform(0.58, 1.02, bush[-1] + 1)[bush] * np.where(gap, 0.66, 1.0)
    wide = rng.uniform(0.42, 0.62, bush[-1] + 1)[bush] * np.where(gap, 0.74, 1.0)
    kinds = np.array([(52, 64, 38), (60, 70, 42), (46, 58, 38), (64, 72, 48), (92, 78, 56)])
    tone = kinds[rng.integers(len(kinds), size=bush[-1] + 1)][bush] * rng.uniform(0.85, 1.12, (len(s), 1))
    q = p[:, None] + up_hill[:, None] * (SHRUBS - np.cos(a) * wide[:, None])[..., None]
    y = ground(q.reshape(-1, 2)).reshape(len(s), m) - 0.12 + (tall[:, None] + 0.12) * np.sin(a) ** 0.62
    y += rng.normal(0, 0.035, y.shape) * np.sin(a)
    grid = np.stack([q[..., 0] - site.e, y - site.y, site.n - q[..., 1]], -1)
    shade = 0.62 + 0.38 * np.sin(a)
    skin = np.stack([np.repeat(s[:, None], m, 1), np.repeat((a * 0.75)[None], len(s), 0)], -1)
    # A new sheet every 60 m, because uv has little room above the mark
    for i in range(0, len(s) - 1, 92):
        k = slice(i, min(i + 93, len(s)))
        uv = LEAFY + skin[k] - (s[i], 0.0)
        cloth(f, grid[k], uv=uv.reshape(-1, 2), color=np.repeat(tone[k], m, 0), ao=np.tile(shade, len(uv)), mat=PLANTING)
    count = int((s1 - s0) * 11)
    i, c = rng.integers(0, len(s) - 1, count), rng.integers(2, m - 3, count)
    w = rng.random((count, 1))
    out = np.stack([-up_hill[i, 0] * np.cos(a[c]), np.sin(a[c]) + 0.2, up_hill[i, 1] * np.cos(a[c])], 1)
    sprigs(f, grid[i, c] * (1 - w) + grid[i + 1, c] * w, out, 0.24, kinds[:4] * 1.1, seed + 7)


def build(site, near):
    """Every stretch, cut where the groups of the area meet."""
    b, f = MeshBuilder("terrace"), MeshBuilder("terrace-fine")
    for k, face in enumerate(FACES):
        line = shapely.LineString(face)
        s = np.linspace(0, line.length, max(2, round(line.length / 3.0) + 1))
        inside = np.flatnonzero([near(q) for q in shapely.get_coordinates(shapely.line_interpolate_point(line, s))])
        if len(inside) > 1:
            a, c = s[inside[0]], s[min(inside[-1] + 1, len(s) - 1)]
            stretch(b, site, line, a, c)
            hedge(f, site, line, max(a, 3.0), min(c, line.length - 3.0), 40 + k)
    return b, f
