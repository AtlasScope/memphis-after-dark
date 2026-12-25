"""What lies about on the building sites: containers, stacks of pipe and steel, crates, reels, trailers.

Places and colours of the bigger groups are read off satellite previews of October 2026 and the company's photographs;
single pieces are arranged by a fixed seed.
"""
import numpy as np

from .halls import shade
from .kit import BOARDS, C, DARK, PANEL, WRAPPED, container
from .heights import ground_at
from . import plan
from arch import up
from mesh_format import MATTE, PAINT, RUBBER

WHITE, CREAM, GREEN, BLUE, RED, TAN, BROWN = (226, 228, 226), (214, 206, 180), (70, 100, 76), (44, 86, 150), (150, 58, 46), (184, 164, 128), (120, 92, 66)


def level(p):
    return plan.y(float(ground_at(p[0], p[1])))


def axes(turn):
    a = np.radians(turn)
    return np.array([np.cos(a), np.sin(a)]), np.array([-np.sin(a), np.cos(a)])


def boxes(b, rows):
    """Containers and site trailers: (e, n, length, turn from east, colour) or with width and height added."""
    for r in rows:
        e, n, L, turn, col, *more = r
        W, H = more if more else (2.44, 2.6)
        container(b, (e, n), (L, W, H), np.radians(turn) + np.pi / 2, level((e, n)), col)


def pipes(b, e, n, turn, L=12.0, r=0.45, rows=3, base=6, color=(28, 29, 31)):
    """Pyramid of pipes on timber."""
    u, v = axes(turn)
    y = level((e, n))
    c = np.array([e, n])
    for i in range(rows):
        for k in range(base - i):
            q = c + v * (k - (base - 1 - i) / 2) * r * 2.08
            h = y + 0.2 + r + i * r * 1.76
            b.tube([up(q - u * L / 2, h), up(q + u * L / 2, h)], r, sides=6, color=shade(color, 1 + 0.05 * ((i * 7 + k * 3) % 3 - 1)), mat=PAINT)


def steel(b, e, n, turn, L=9.0, w=4.0, h=1.2, color=None, seed=1):
    """Bundles of beams and frames, laid flat."""
    u, v = axes(turn)
    y = level((e, n))
    rng = np.random.default_rng(seed + int(abs(e) * 7 + abs(n)))
    k = max(2, int(w / 0.8))
    for i in range(k):
        q = np.array([e, n]) + v * ((i + 0.5) / k - 0.5) * w + u * rng.uniform(-0.6, 0.6)
        l, hh = L * rng.uniform(0.7, 1.0), h * rng.uniform(0.45, 1.0)
        b.box(up(q, y + 0.12 + hh / 2), (l, hh, w / k * 0.72), yaw=float(np.arctan2(-u[1], u[0])), color=shade(color or C["steel_galv"], rng.uniform(0.85, 1.1)), mat=PAINT, skip=("-y",))


def crates(b, e, n, turn, rows, cols, size=(2.4, 1.2, 1.4), gap=0.35, colors=(TAN, BROWN, WHITE), fill=0.85, seed=3):
    u, v = axes(turn)
    y = level((e, n))
    rng = np.random.default_rng(seed + int(abs(e) * 3 + abs(n) * 5))
    for i in range(rows):
        for j in range(cols):
            if rng.random() > fill:
                continue
            q = np.array([e, n]) + u * (i - (rows - 1) / 2) * (size[0] + gap) + v * (j - (cols - 1) / 2) * (size[1] + gap)
            h = size[2] * rng.uniform(0.6, 1.1)
            c = colors[int(rng.integers(len(colors)))]
            b.box(up(q, y + h / 2), (size[0], h, size[1]), yaw=float(np.arctan2(-u[1], u[0])) + rng.normal(0, 0.03), color=shade(c, rng.uniform(0.88, 1.06)), mat=BOARDS if c in (TAN, BROWN) else WRAPPED, skip=("-y",))


def reels(b, e, n, turn, count, r=1.25, w=1.3, color=(170, 136, 96), pitch=2.9):
    """Cable reels standing in a row along `turn`."""
    u, v = axes(turn)
    y = level((e, n))
    for k in range(count):
        q = np.array([e, n]) + u * (k - (count - 1) / 2) * pitch
        b.tube([up(q - v * w * 0.45, y + r), up(q + v * w * 0.45, y + r)], r * 0.64, sides=8, caps=False, color=(34, 34, 36), mat=RUBBER)
        for s in (-1, 1):
            c = q + v * s * w * 0.46
            ring = [up(c + u * r * np.cos(t), y + r + r * np.sin(t)) for t in np.linspace(0, 2 * np.pi, 11)[:-1]]
            b.flat(ring, [tuple(range(10)), tuple(range(9, -1, -1))], color=color, mat=MATTE)


def trailers(b, rows):
    """Road trailers without tractor: (e, n, turn from east, colour)."""
    for e, n, turn, col in rows:
        u, v = axes(turn)
        y = level((e, n))
        yaw = float(np.arctan2(-u[1], u[0]))
        b.box(up((e, n), y + 2.55), (14.6, 2.8, 2.6), yaw=yaw, color=col, mat=PANEL)
        for s in (-5.4, -4.2):
            q = np.array([e, n]) + u * s
            b.box(up(q, y + 0.52), (1.02, 1.04, 2.44), yaw=yaw, color=(27, 27, 28), mat=RUBBER, skip=("-y",))
        q = np.array([e, n]) + u * 4.2
        b.box(up(q, y + 0.6), (0.2, 1.2, 1.9), yaw=yaw, color=DARK, mat=PAINT)


def barrier(b, path, color=(206, 204, 196), step=3.2):
    """Row of concrete road barriers."""
    pts, dirs = plan.along(path, step)
    for p, t in zip(pts, dirs):
        b.box(up(p, level(p) + 0.4), (step * 0.94, 0.8, 0.5), yaw=float(np.arctan2(-t[1], t[0])), color=color, mat=PAINT, skip=("-y",))


def toilets(b, e, n, turn, colors=((150, 40, 34), (44, 84, 160), (170, 172, 170), (44, 84, 160))):
    u, _ = axes(turn)
    y = level((e, n))
    for k, col in enumerate(colors):
        q = np.array([e, n]) + u * (k - (len(colors) - 1) / 2) * 1.5
        yaw = float(np.arctan2(-u[1], u[0]))
        b.box(up(q, y + 1.1), (1.15, 2.2, 1.15), yaw=yaw, color=col, mat=PAINT, skip=("-y",))
        b.box(up(q, y + 2.27), (1.2, 0.14, 1.2), yaw=yaw, color=(222, 224, 222), mat=PAINT)


def light_tower(b, e, n, h=6.0, turn=0.0):
    """Portable light tower: generator box, mast, four heads (the light itself is in lamps.py)."""
    y = level((e, n))
    u, v = axes(turn)
    yaw = float(np.arctan2(-u[1], u[0]))
    b.box(up((e, n), y + 0.95), (2.2, 1.1, 1.2), yaw=yaw, color=(214, 208, 190), mat=PAINT, skip=("-y",))
    b.beam(up((e, n), y + 1.4), up((e, n), y + h), 0.12, 0.12, up=(1, 0, 0.01), color=(190, 192, 190), mat=PAINT)
    for s in (-0.55, 0.55):
        for dy in (0.0, 0.42):
            b.box(up(np.array([e, n]) + u * s, y + h + dy), (0.5, 0.36, 0.18), yaw=yaw, color=(44, 46, 48), mat=PAINT)


def silt_fence(b, path, off, seed=1, color=(20, 21, 23), h=0.7):
    """Black fabric along a ditch, wandering a little."""
    rng = np.random.default_rng(seed)
    pts, dirs = plan.along(path, 7.0)
    n = np.stack([-dirs[:, 1], dirs[:, 0]], 1)
    w = np.cumsum(rng.normal(0, 0.9, len(pts)))
    w = off + (w - np.linspace(w[0], w[-1], len(w))) * 0.8
    q = pts + n * w[:, None]
    for a, c in zip(q, q[1:]):
        ya, yc = level(a), level(c)
        for s in (0, 1):
            p = (a, c) if s else (c, a)
            z = (ya, yc) if s else (yc, ya)
            b.flat([up(p[0], z[0] - 0.4), up(p[1], z[1] - 0.4), up(p[1], z[1] + h), up(p[0], z[0] + h)], [(0, 1, 2, 3)], color=color, mat=MATTE)
