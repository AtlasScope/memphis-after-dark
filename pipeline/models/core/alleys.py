"""Small things at the foot of plain walls, for whoever walks behind the fronts: service doors with a lamp over them,
meters, pipes, vents, and the brass hose connection that every tall building has on the street.

No photograph shows these walls, so nothing here is a record. The walls decide: the finished building is cut by level
planes, and only stretches that are plain, open in front and tall enough are used. The seed is the name of the building.
"""
import zlib

import numpy as np

from .kit import *  # noqa: F403

PLAIN_WALLS = [BRICK, STONE, CONCRETE, CLADDING, CORRUGATED, PAINT, MATTE]
UNTOUCHED = {"magevney", "calvary", "stpeter", "trinity", "bpj", "welcomewagon", "front_garage"}  # known from photographs, or too fine for it
# Middle lines of the streets on the axes of the grid, which is turned 18 degrees.
AVENUES, STREETS = (491, 615, 738, 858, 1115, 1136), (-8, 107, 224, 290, 340, 389, 458, 572, 700)
GRID = np.radians(18)
CELL = 0.1
LEVELS = np.arange(-2.0, 5.0, 0.35)
DOORS = [(86, 88, 86), (70, 62, 54), (52, 60, 56), (104, 100, 92), (64, 40, 34)]


def _leaf(b):
    b.box((0, 1.08, 0.02), (0.96, 2.08, 0.04), skip=("-z",), color=(255, 255, 255), mat=PAINT)


def _frame(b):
    """Steel frame, step, handle, closer and the lamp on the wall above."""
    for x in (-0.53, 0.53):
        b.box((x, 1.1, 0.045), (0.08, 2.2, 0.09), skip=("-z",), **paint(58, 58, 58))
    b.box((0, 2.16, 0.045), (1.14, 0.08, 0.09), skip=("-z",), **paint(58, 58, 58))
    b.box((0, -0.2, 0.3), (1.3, 0.46, 0.6), skip=("-z", "-y"), **concrete(150, 146, 138))
    b.box((0.38, 1.05, 0.07), (0.05, 0.22, 0.06), skip=("-z",), **metal(180, 178, 172))
    b.box((0, 0.17, 0.045), (0.9, 0.24, 0.01), skip=("-z",), **metal(150, 148, 142))
    b.box((0, 2.62, 0.09), (0.3, 0.2, 0.18), skip=("-z", "-y"), **paint(52, 50, 48))
    b.flat([(-0.13, 2.53, 0.19), (0.13, 2.53, 0.19), (0.13, 2.66, 0.19), (-0.13, 2.66, 0.19)], [(0, 1, 2, 3)], color=(255, 232, 200), mat=LAMP, light=1.4, prog=WITH_LAMPS)
    b.flat([(-0.14, 2.52, 0.0), (0.14, 2.52, 0.0), (0.14, 2.52, 0.18), (-0.14, 2.52, 0.18)], [(0, 1, 2, 3)], color=(255, 232, 200), mat=LAMP, light=1.8, prog=WITH_LAMPS)
    b.beam((0, 2.72, 0.03), (0, 3.5, 0.03), 0.03, 0.03, up=(0, 0, 1), **paint(120, 118, 112))


def _roller(b):
    """Roller shutter of a loading bay between steel posts, with rubber bumpers."""
    for x in (-1.5, 1.5):
        b.box((x, 1.5, 0.08), (0.12, 3.0, 0.16), skip=("-z",), **paint(150, 128, 48))
        b.box((x * 0.86, 0.42, 0.1), (0.16, 0.5, 0.2), skip=("-z",), **matte(30, 30, 30))
    b.box((0, 3.12, 0.17), (3.12, 0.36, 0.34), skip=("-z",), **paint(112, 112, 108))
    for k in range(12):
        y = 0.02 + 0.245 * k
        b.flat([(-1.44, y, 0.05), (1.44, y, 0.05), (1.44, y + 0.12, 0.075), (-1.44, y + 0.12, 0.075)], [(0, 1, 2, 3)], **paint(146, 148, 146))
        b.flat([(-1.44, y + 0.12, 0.075), (1.44, y + 0.12, 0.075), (1.44, y + 0.245, 0.05), (-1.44, y + 0.245, 0.05)], [(0, 1, 2, 3)], **paint(126, 128, 126))


def _meter(b):
    b.box((0, 0, 0.09), (0.32, 0.5, 0.18), skip=("-z",), **paint(138, 140, 138))
    b.tube([(0, 0.08, 0.17), (0, 0.08, 0.28)], 0.085, sides=8, **metal(178, 182, 184))
    b.beam((0, 0.25, 0.06), (0, 1.5, 0.06), 0.05, 0.05, up=(0, 0, 1), **paint(150, 150, 146))


def _vent(b):
    b.box((0, 0, 0.02), (0.9, 0.62, 0.04), skip=("-z",), **matte(44, 44, 44))
    for x in (-0.43, 0.43):
        b.box((x, 0, 0.05), (0.05, 0.64, 0.1), skip=("-z",), **paint(142, 140, 134))
    for k in range(6):
        y = -0.27 + 0.1 * k
        b.flat([(-0.41, y, 0.09), (0.41, y, 0.09), (0.41, y + 0.07, 0.04), (-0.41, y + 0.07, 0.04)], [(0, 1, 2, 3)], **paint(150, 148, 142))


def _hose(b):
    """Twin hose connection of the fire brigade on its brass plate, and the bell over it."""
    brass = metal(178, 140, 74)
    b.box((0, 0, 0.015), (0.44, 0.24, 0.03), skip=("-z",), **brass)
    for x in (-0.11, 0.11):
        b.tube([(x, 0, 0.0), (x * 1.25, 0, 0.13)], 0.055, sides=8, **brass)
        b.tube([(x * 1.25, 0, 0.13), (x * 1.32, 0, 0.17)], 0.065, sides=8, **paint(150, 34, 28))
    b.tube([(0, 1.75, 0.0), (0, 1.75, 0.07)], 0.12, sides=10, **paint(162, 32, 28))


LEAF, FRAME, ROLLER, METER, VENT, HOSE = (Stamp(q) for q in (_leaf, _frame, _roller, _meter, _vent, _hose))


def _section(b, h):
    """Where a level plane meets the upright faces: ends in plan (n, 2, 2), outward directions, and which of them are plain wall."""
    P, N, C, I = (np.concatenate(x) for x in (b.p, b.n, b.c, b.i))
    y = P[I][:, :, 1]
    above = y > h
    k = above.sum(1)
    ok = (k > 0) & (k < 3) & (np.abs(N[I[:, 0], 1]) < 0.3)
    I, above, k = I[ok], above[ok], k[ok]
    lone = np.where(k == 1, np.argmax(above, 1), np.argmin(above, 1))
    r = np.arange(len(I))
    a = P[I[r, lone]]
    ends = []
    for step in (1, 2):
        c = P[I[r, (lone + step) % 3]]
        t = ((h - a[:, 1]) / (c[:, 1] - a[:, 1]))[:, None]
        q = a[:, :3] + (c[:, :3] - a[:, :3]) * t
        ends.append(np.stack([q[:, 0], -q[:, 2]], 1))
    n = N[I[:, 0]]
    away = np.stack([n[:, 0], -n[:, 2]], 1)
    away = away / np.maximum(np.linalg.norm(away, axis=1, keepdims=True), 1e-9)
    plain = (a[:, 3] == 0) & np.isin(C[I[:, 0], 3], PLAIN_WALLS)
    return np.stack(ends, 1), away, plain


def plain_walls(p):
    """Every flat wall near the ground as (face, free): free[level, cell] says where it is plain and nothing stands before it."""
    cuts = [_section(p.b, h) for h in LEVELS]
    lines = []
    for q, away, plain in cuts:
        for (a, c), o in zip(q[plain], away[plain]):
            if np.hypot(*(c - a)) < 0.5:
                continue
            for l in lines:
                if o @ l[0] > 0.9998 and abs(l[0] @ a - l[1]) < 0.03 and abs(l[0] @ c - l[1]) < 0.03:
                    l[2].append((a, c))
                    break
            else:
                lines.append((o, float(o @ a), [(a, c)]))
    for o, d, rows in lines:
        t = np.array([-o[1], o[0]])
        s = np.array(rows) @ t
        s0, s1 = s.min(), s.max()
        if s1 - s0 < 2.0:
            continue
        n = int((s1 - s0) / CELL)
        mid = s0 + (np.arange(n) + 0.5) * CELL
        free = np.zeros((len(LEVELS), n), bool)
        for i, (q, away, plain) in enumerate(cuts):
            along, front = q @ t, q @ o - d
            lo, hi = along.min(1), along.max(1)
            here = plain & (np.abs(front).max(1) < 0.02) & (away @ o > 0.99)
            for a, c in zip(lo[here], hi[here]):
                free[i] |= (mid > a) & (mid < c)
            stands = (front.max(1) > 0.03) & (front.min(1) < 1.6) & (hi > s0) & (lo < s1)
            for a, c in zip(lo[stands], hi[stands]):
                free[i] &= ~((mid > a - 0.12) & (mid < c + 0.12))
        yield p.face(t * s0 + o * d, t * s1 + o * d), free


def _faces_street(p, f):
    """Whether this side looks onto a street of the grid within the width of a pavement and a carriageway."""
    turn = np.array([[np.cos(GRID), -np.sin(GRID)], [np.sin(GRID), np.cos(GRID)]])
    a, c = (turn @ np.asarray(p.frame(*q), float) for q in (f.plan(f.L / 2, 0.0), f.plan(f.L / 2, 1.0)))
    k = int(np.argmax(np.abs(c - a)))
    ahead = (np.array(AVENUES if k == 0 else STREETS) - a[k]) * np.sign(c[k] - a[k])
    return bool(((ahead > 1) & (ahead < 22)).any())


class _Wall:
    """Takes places along a wall and remembers what is used up."""

    def __init__(self, p, f, free):
        self.f, self.free = f, free
        n = free.shape[1]
        self.s = (np.arange(n) + 0.5) * CELL
        k = np.linspace(0, f.L, max(2, int(f.L / 2) + 1))
        self.g = np.interp(self.s, k, [f.low(x, 0.4) for x in k])
        beside = [p.terrain.open(*p.frame(*f.plan(x, 1.8))) for x in k]
        self.free = free & (np.interp(self.s, k, np.array(beside, float)) > 0.99)

    def take(self, rng, width, h0, h1, near=None, pad=0.5, apart=()):
        """Middle of a free stretch between two heights over the pavement, or None.

        near: as close as possible to this place; apart: at least seven metres from all of these.
        """
        n, w = self.free.shape[1], int(np.ceil(width / CELL))
        if n < w:
            return None
        rows = LEVELS[:, None] - self.g[None]
        fits = (self.free | (rows < h0) | (rows > h1)).all(0) & ((rows >= h0) & (rows <= h1) & self.free).any(0)
        run = np.convolve(fits, np.ones(w), "valid") > w - 0.5
        at = np.flatnonzero(run)
        for q in apart:
            at = at[np.abs((at + w / 2) * CELL - q) > 7]
        if not len(at):
            return None
        k = int(at[np.argmin(np.abs(self.s[at] - near))]) if near is not None else int(rng.choice(at))
        m = (k + w / 2) * CELL
        self.free[:, np.abs(self.s - m) < width / 2 + pad] = False
        return m

    def ground(self, s):
        return float(np.interp(s, self.s, self.g))


def dress(p):
    """Adds the small things to one finished building."""
    if p.id in UNTOUCHED:
        return
    rng = np.random.default_rng(zlib.crc32(p.id.encode()))
    d = p.d
    hose, dock = False, False
    for f, free in sorted(plain_walls(p), key=lambda q: -q[0].L):
        w = _Wall(p, f, free)
        if _faces_street(p, f):
            s = None if hose else w.take(rng, 0.5, 0.6, 1.3, near=f.L * 0.35)
            if s is not None:
                HOSE.press(d, f, s, w.ground(s) + 0.95)
                hose = True
            continue
        if not dock and f.L > 14:
            s = w.take(rng, 3.4, 0.1, 3.5)
            if s is not None:
                ROLLER.press(d, f, s, w.ground(s))
                dock = True
        doors = []
        for _ in range(int(round(f.L / 16))):
            s = w.take(rng, 1.3, 0.1, 3.0, apart=doors)
            if s is not None:
                doors.append(s)
                LEAF.press(d, f, s, w.ground(s), color=DOORS[rng.integers(len(DOORS))])
                FRAME.press(d, f, s, w.ground(s))
        for _ in range(int(round(f.L / 22))):
            n = int(rng.integers(2, 5))
            s = w.take(rng, 0.42 * n + 0.2, 0.9, 3.0)
            if s is not None:
                METER.press(d, f, s + (np.arange(n) - (n - 1) / 2) * 0.42, w.ground(s) + 1.45)
        for _ in range(int(round(f.L / 11))):
            s = w.take(rng, 1.0, 2.6, 3.7)
            if s is not None:
                VENT.press(d, f, s, w.ground(s) + 3.1)
