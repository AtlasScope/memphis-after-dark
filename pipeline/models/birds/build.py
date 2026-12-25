"""Writes public/data/models/birds.bin: every kind of species.py as a row of corners for one shared mesh.

    python pipeline/models/birds/build.py

File (gzip): magic, length of a JSON header, the header, the index (uint16, delta), then for every pose of every kind the
corners in planes: x, y, z (int16, in 1/32767 of the kind's own reach), the normal (octahedral, 2 int8), the part and the
place along the wing (2 uint8), and for every kind the colour of both sides (6 uint8). Read by src/world/birds/forms.ts.
"""
import json
import struct
import sys
from pathlib import Path

import numpy as np

sys.path[:0] = [str(Path(__file__).resolve().parent), str(Path(__file__).resolve().parents[2])]
import shape as S  # noqa: E402
from common import OUT, gz, publish  # noqa: E402
from species import KINDS, wing_plan  # noqa: E402

MAGIC = 0x4D414442


def flying(kind):
    m = S.Corners()
    line = S.spine(kind.body)
    plan = wing_plan(kind)
    S.tube(m, line)
    for side in (1, -1):
        S.wing(m, plan, side)
    if kind.tail:
        S.tail(m, line, **kind.tail)
    else:
        fin(m, line)
    end = line[-1]
    trail = getattr(kind, "trail", 0)
    r = 0.0045 * kind.span
    for side in (1, -1):
        x, y, z = 0.3 * end[2], end[1] - end[4], end[0]
        if trail:  # long legs stick out behind the tail
            pts = [(x, y, z - 0.1), (x, y, z + trail * 0.35), (x, y - 0.004, z + trail * 0.8), (x, y - 0.006, z + trail)]
            S.leg(m, pts, [r * 1.3, r, r * 0.8, r * 0.7], 0.016, side)
        else:  # tucked into the feathers of the belly
            S.leg(m, [(x, y * 0.5, z - 0.02 * i) for i in range(4)], [1e-4] * 4, 1e-4, side)
    S.eyes(m, line, 4.9, 1.15, 0.0042 * kind.span + 0.0012)
    S.shade(m, 0, 0)
    return m.done()


def resting(kind):
    m = S.Corners()
    line = S.spine(kind.rest)
    S.tube(m, line)
    drop = np.array([line[-1, 1] - line[-3, 1], line[-1, 0] - line[-3, 0]])
    slope = -0.6 * drop[0] / max(drop[1], 1e-6)  # held a little up from the line of the back
    for side in (1, -1):
        S.folded(m, line, side, out=0.0035 * kind.span + 0.0015, slope=max(slope, 0.0) * 0.9, **kind.fold)
    fan = dict(kind.tail, spread=kind.tail["spread"] * 0.25, slope=slope)
    S.tail(m, line, **fan)
    r = 0.0036 * kind.span
    y0 = np.interp(0.02, line[11:, 0], line[11:, 1] - line[11:, 4])
    for side in (1, -1):
        x = 0.42 * line[13, 2]
        pts = [(x, y0 + 0.25 * line[13, 4], 0.03), (x, lerp(0, y0, 0.52), 0.035), (x, y0 * 0.08, 0.004), (x, 0.004, 0.0)]
        S.leg(m, pts, [r * 1.8, r, r * 0.8, r * 0.8], 0.05 * (0.55 + 0.45 * kind.span), side)
    S.eyes(m, line, 4.9, 1.15, 0.0042 * kind.span + 0.0012)
    S.shade(m, line[13, 2] * 2.2, (line[-1, 0] - line[11, 0]) * 0.75, 0.5 * (line[-1, 0] + line[11, 0]))
    return m.done()


lerp = lambda a, b, t: a + (b - a) * t


def fin(m, line):
    """The upright tail of a fish, forked."""
    z, y = line[-1, :2]
    r = np.linspace(-1, 1, S.RAYS)
    rows = []
    for t, (h, back) in zip((0.0, 0.55, 1.0), ((0.022, -0.02), (0.075, 0.05), (0.13, 0.1))):
        rows.append(np.stack([0.002 * (1 - t) * np.ones_like(r), y + r * h, z + back + 0.045 * t * (np.abs(r) ** 1.5 - 0.5)], 1))
    k, j = np.meshgrid(np.arange(2), np.arange(S.RAYS - 1), indexing="ij")
    a = (k * S.RAYS + j).ravel()
    m.add(np.concatenate(rows), S.TAIL, np.repeat([0.0, 0.55, 1.0], S.RAYS), np.concatenate([np.stack([a, a + S.RAYS, a + 1], 1), np.stack([a + 1, a + S.RAYS, a + S.RAYS + 1], 1)]))


def plumage(kind, part, s):
    """Colour of every corner seen from outside or above, and from inside or below."""
    n = len(part)
    a = np.zeros((n, 3))
    body = np.flatnonzero(part == S.BODY)
    k = np.arange(len(body)) // S.SIDES
    v = np.abs(((np.arange(len(body)) % S.SIDES) / S.SIDES * 2 + 1) % 2 - 1)  # 0 along the back, 1 along the belly
    a[body] = kind.skin(k.astype(float), v)
    b = a.copy()
    w = np.flatnonzero(part == S.WING)
    c = np.tile(S.AIRFOIL, len(w) // 8)
    top = np.tile(S.OVER, len(w) // 8)[:, None]
    over, under = kind.over(s[w], c), kind.under(s[w], c)
    a[w] = np.where(top > 0, over, np.where(top < 0, under, (over + under) / 2))
    b[w] = a[w]
    w = np.flatnonzero(part == S.BLADE)
    side = np.tile([0.35, 0.92], len(w) // 2)
    sb = np.tile(blade_s(kind), 2)
    a[w], b[w] = kind.over(sb, side), kind.under(sb, side)
    w = np.flatnonzero(part == S.TAIL)
    r = np.tile(np.abs(np.linspace(-1, 1, S.RAYS)), 3)
    a[w] = b[w] = kind.fan(s[w] if len(w) else s[w], r)
    a[part == S.LEG] = b[part == S.LEG] = kind.legs
    a[part == S.EYE] = b[part == S.EYE] = kind.eye
    return np.clip(np.round(np.concatenate([a, b], 1)), 0, 255).astype(np.uint8)


def blade_s(kind):
    plan = wing_plan(kind)
    out = []
    for i in range(S.BLADES):
        foot, tip = plan.blade(i)
        out.append(np.repeat(lerp(foot[0], tip[0], np.array([0.0, 0.42, 0.8, 1.0])), 2))
    return np.concatenate(out)


def octahedral(n):
    m = n / np.maximum(np.abs(n).sum(1, keepdims=True), 1e-9)
    low = m[:, 1] < 0
    x = np.where(low, (1 - np.abs(m[:, 2])) * np.where(m[:, 0] >= 0, 1, -1), m[:, 0])
    z = np.where(low, (1 - np.abs(m[:, 0])) * np.where(m[:, 2] >= 0, 1, -1), m[:, 2])
    return np.round(np.stack([x, z], 1) * 127).astype(np.int8)


def check(kind, p, tri, part):
    """Every closed part must face outwards and every fan and feather upwards, or it would be lit from the wrong side."""
    q = p[tri]
    e = np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0])
    of = part[tri[:, 0]]
    for name, i in (("body", S.BODY), ("wing", S.WING)):
        volume = (e[of == i] * q[of == i].mean(1)).sum() / 6
        assert volume > 0, f"{kind.name}: {name} is inside out ({volume:.2g})"


def main():
    index, header, planes = None, [], []
    split = lambda a: planes.append(np.ascontiguousarray(a).view(np.uint8).reshape(len(a), -1).T.tobytes())
    for kind in KINDS:
        poses = [flying(kind)] + ([resting(kind)] if kind.rest else [])
        p, part, s, tri = poses[0]
        check(kind, p, tri, part)
        if index is None:
            index = tri
        reach = float(max(np.abs(x[0]).max() for x in poses))
        for q, _, _, t in poses:
            assert t.shape == index.shape and len(q) == len(p), kind.name
            n = S.normals(q, index, part)
            up = np.isin(part, (S.BLADE, S.TAIL)) & (n[:, 1] < 0)
            if q is p and kind.tail:
                assert up.sum() < 6, f"{kind.name}: {up.sum()} feathers lie upside down"
            for axis in np.round(q / reach * 32767).astype("<i2").T:
                split(axis)
            split(octahedral(n))
        split(plumage(kind, part, s))
        plan = wing_plan(kind)
        colour = plumage(kind, part, s).astype(float)
        mean = lambda m, side: [round(float(v)) for v in colour[m][:, side * 3 : side * 3 + 3].mean(0)]
        body = part == S.BODY
        k = np.where(body, np.arange(len(p)) // S.SIDES, 0)
        v = np.where(body, np.abs(((np.arange(len(p)) % S.SIDES) / S.SIDES * 2 + 1) % 2 - 1), 0)
        arm, hand = part == S.WING, part == S.BLADE
        line = S.spine(kind.body)
        far = dict(
            half=plan.half, at=plan.at, wrist=plan.w, joint=float(plan.lead1 + 0.3 * plan.c1), chord=[plan.c0, plan.c1, plan.c2], lead=[plan.lead0, plan.lead1, plan.tip],
            blunt=float(plan.slots > 0.3), nose=float(line[0, 0]), end=float(line[-1, 0]), wide=float(line[13, 2]), tall=float((line[13, 3] + line[13, 4]) / 2),
            tail=[kind.tail["length"], kind.tail["wide"] / 2 + kind.tail["length"] * float(np.sin(np.radians(kind.tail["spread"])))] if kind.tail else [0.12, 0.004], trail=getattr(kind, "trail", 0),
        )
        far = {a: ([round(x, 4) for x in b] if isinstance(b, list) else round(b, 4)) for a, b in far.items()}
        far["colors"] = [mean(body & (k > 10) & (v < 0.5), 0), mean(body & (k > 10) & (v > 0.5), 0), mean(body & (k > 3) & (k < 8), 0), mean(arm, 0), mean(hand, 0), mean(arm, 0), mean(hand, 1), mean(part == S.TAIL, 0)]
        face = np.zeros(len(p))
        face[arm] = np.tile(S.OVER, 2 * S.SPAN)
        far["colors"][3], far["colors"][5] = mean(face > 0, 0), mean(face < 0, 0)
        header.append(dict(name=kind.name, reach=round(reach, 5), span=kind.span, poses=len(poses), stand=kind.stand, floats=kind.floats, far=far))
    step = np.diff(index.ravel(), prepend=0)
    split((((step << 1) ^ (step >> 63)) & 0xFFFF).astype("<u2"))
    split(part.astype(np.uint8))
    split(np.round(np.clip(s, 0, 1) * 255).astype(np.uint8))
    head = json.dumps(dict(corners=len(p), triangles=len(index), kinds=header), separators=(",", ":")).encode()
    data = gz(struct.pack("<II", MAGIC, len(head)) + head + b"".join(planes))
    path = OUT / "models" / "birds.bin"
    publish(path, data)
    print(f"{path.name}: {len(KINDS)} kinds, {len(p)} corners, {len(index)} triangles, {len(data) / 1000:.1f} KB")


if __name__ == "__main__":
    main()
