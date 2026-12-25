"""Fits the tagged lanes between the measured kerbs and decides which lines are painted."""
import numpy as np

from .graph import CLASSES
from .measure import OFF

# kinds of painted lines, shared with src/workers/roads.decode.ts
SOLID, DASHED, DOUBLE_YELLOW, YELLOW, TURN_LEFT, TURN_RIGHT, WIDE, DOTTED, YELLOW_DASHED = range(1, 10)
PAINTED = {"motorway", "motorway_link", "trunk", "trunk_link", "primary", "primary_link", "secondary", "secondary_link", "tertiary", "tertiary_link"}


def ridge(v, k=3):
    """How much brighter a sample is than both neighbours 0.75 m away: paint, not patches."""
    a, b = np.roll(v, k), np.roll(v, -k)
    r = v - np.maximum(a, b) * 0.65 - np.minimum(a, b) * 0.35
    r[:k] = r[-k:] = 0
    return r


def evidence(m):
    """One line response per offset, about 1 for a clear line."""
    i, l = ridge(m["int"]), ridge(m["lum"])
    mid = np.abs(OFF) < 9
    n = lambda r, floor: r / max(np.median(np.abs(r[mid])) * 4, floor)
    return np.clip(n(i, 1.6), -0.5, 1.5) * 0.6 + np.clip(n(l, 2.2), -0.5, 1.5) * 0.6


def fit(e, m):
    """Offsets of the lane boundaries. m holds the pavement edges Lm, Rm and, if seen, brightness profiles."""
    lanes = e["lanes"]
    cls = e["cls"]
    w0 = np.array([x["width"] for x in lanes])
    L, R = m["Lm"], m["Rm"]
    W = L + R
    drive = np.array([x["kind"] in ("drive", "both") for x in lanes])
    n = int(drive.sum())
    fast = cls in ("motorway", "motorway_link", "trunk_link")
    lo, hi = (3.3, 3.9) if fast else (2.7, 4.3)
    ev = evidence(m) if m is not None and m.get("seen") and n > 1 else None
    spare = W - w0[~drive].sum()
    nominal = min(CLASSES[cls][2], max(lo, (spare - 0.3) / max(n, 1)))
    if n == 1:
        w = np.where(drive, min(max(spare - 0.4, 2.4), 6.0 if lanes[0]["dir"] == 0 and len(lanes) == 1 else 4.8), w0)
        free = W - w.sum()
        b = (-w.sum() / 2 if fast and not m.get("seen") else -L + max(free, 0) / 2) + np.r_[0, np.cumsum(w)]
        return dict(b=b, proof=0.0, width=float(w[drive][0]) if drive.any() else 3.0, W=W)
    if ev is None:
        lw = float(np.clip(nominal, lo, hi))
        w = np.where(drive, lw, w0)
        # beside fast roads the shoulders differ, and the mapped line is the middle of the lanes
        first = -w.sum() / 2 if fast else -L + (W - w.sum()) / 2
        return dict(b=first + np.r_[0, np.cumsum(w)], proof=0.0, width=lw, W=W)
    grid = []
    for lw in np.arange(lo, hi + 0.01, 0.1):
        free = W - np.where(drive, lw, w0).sum()
        if free < -0.9 and lw > lo + 0.05:
            continue
        a = np.arange(0, max(free, 0) + 0.01, 0.15)
        grid.append(np.stack([np.full(len(a), lw), a if free > 0 else a + free / 2, np.full(len(a), free)], 1))
    lw, a, free = np.concatenate(grid).T
    w = np.where(drive[None], lw[:, None], w0[None])
    b = (-L + a)[:, None] + np.concatenate([np.zeros((len(lw), 1)), np.cumsum(w, axis=1)], 1)
    room = np.maximum(free, 0)
    c = -0.5 * ((lw - nominal) / 0.45) ** 2 - 0.10 * np.abs(2 * np.maximum(a, 0) - room) - 0.9 * np.maximum(0, -free)
    for g in (a, room - a):
        # leftover room is either a gutter or a full parking lane, hardly ever something between
        c -= 0.4 * np.clip(np.minimum(g - 1.0, 1.9 - g), 0, None) / 0.45
    p = np.interp(b[:, 1:-1], OFF, ev).mean(1)
    k = int((c + 2.2 * p).argmax())
    return dict(b=b[k], proof=float(p[k]), width=float(lw[k]), W=W)


def boundaries(e, r, painted):
    """Line kind on every boundary between two neighbouring lanes, and along the pavement edges."""
    lanes = e["lanes"]
    fast = e["cls"] in ("motorway", "motorway_link", "trunk", "trunk_link")
    out = []
    first = next((i for i, x in enumerate(lanes) if x["kind"] in ("drive", "both")), 0)
    last = max((i for i, x in enumerate(lanes) if x["kind"] in ("drive", "both")), default=0)
    if fast:
        back = lanes[first]["dir"] < 0
        out.append((first, SOLID if back and e["oneway"] else YELLOW))
        out.append((last + 1, YELLOW if back and e["oneway"] else SOLID))
    for i in range(len(lanes) - 1):
        a, b = lanes[i], lanes[i + 1]
        k = {a["kind"], b["kind"]}
        if "park" in k and "bike" not in k:
            t = SOLID if a.get("tagged") or b.get("tagged") else 0
        elif k & {"bike", "buffer", "park"}:
            t = WIDE
        elif not painted:
            t = 0
        elif "both" in k:
            t = 0 if len(k) == 1 else TURN_LEFT if b["kind"] == "both" else TURN_RIGHT
        elif a["dir"] != b["dir"]:
            t = DOUBLE_YELLOW
        else:
            # lanes that must turn are kept apart by a solid line near the junction, see paint.py
            t = DASHED
        if t:
            out.append((i + 1, t))
    return out
