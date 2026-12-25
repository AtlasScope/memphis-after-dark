"""Which kind of tower stands where, how tall it is and exactly in which place, from the points of grid_lidar.py.

Two things give a tower away. A few metres from it the wires still hang where its arms hold them: seen along the line each
one is a tight spot. And its own steel fills the outline of its kind. So every kind is tried, moved sideways and up in
steps of 25 cm, and the place where most holds fall on spots and most of the outline on steel wins. The lower part of a
tower is left out, because its length varies.
"""
import numpy as np
from scipy.fft import irfft2, rfft2
from scipy.ndimage import gaussian_filter1d, maximum_filter, uniform_filter

STEP = 0.25
ACROSS, UP = 136, 440  # cells: 17 m to either side, 110 m up
SHIFTS = np.arange(-26, 27)
NX, NY = 288, 540  # room for a pattern to reach over the edge


class Outline:
    """The head of a kind of support as cells to look at: holds of wires and points along its main bars."""

    def __init__(self, kind, flip=1, pull=False):
        self.name, self.flip, self.pull = kind.name, flip, pull
        # Where a line ends or bends the strings lie in the line, so the wires leave at the height of the arms
        h = [(flip * x, kind.height - y + (0.3 if pull else n)) for x, y, _, n, what in kind.holds if what == 0]
        self.holds = np.array(h) / STEP
        pts = []
        for x0, y0, _, _, x1, y1, _, _, _, level, _ in kind.bars:
            if level not in (0, 1) or max(y0, y1) < kind.waist:
                continue
            n = max(2, int(np.hypot(x1 - x0, y1 - y0) / 0.4))
            t = np.linspace(0, 1, n)
            pts.append(np.stack([flip * (x0 + (x1 - x0) * t), kind.height - (y0 + (y1 - y0) * t)], 1))
        pts = np.concatenate(pts)
        steel = np.unique(np.round(pts[pts[:, 1] <= min(kind.height - kind.waist, 20.0)] / STEP).astype(int), axis=0)
        self.depth = int(steel[:, 1].max())
        # Patterns ready for multiplication: how well holds and steel are met, and what share of the steel is explained
        self.f_holds = rfft2(stamp_of(np.round(self.holds).astype(int)) / len(self.holds))
        self.f_steel = rfft2(stamp_of(steel) / len(steel))
        i, j = np.meshgrid((-1, 0, 1), (-1, 0, 1))
        wide = np.unique((steel[:, None] + np.stack([i.ravel(), j.ravel()], 1)[None]).reshape(-1, 2), axis=0)
        self.f_told = rfft2(stamp_of(wide))


def stamp_of(pts):
    """A pattern of cells (sideways, below the top) as an image to convolve with."""
    k = np.zeros((NX, NY), np.float32)
    k[-pts[:, 0] % NX, pts[:, 1] % NY] = 1
    return k


def outlines(kinds):
    out = {}
    for k in kinds:
        sides = (1, -1) if k.name.startswith("single") else (1,)
        out[k.name] = [Outline(k, side, pull) for side in sides for pull in (False, True)]
    return out


def cells(x, h):
    i, j = np.floor(x / STEP).astype(int) + ACROSS // 2, np.floor(h / STEP).astype(int)
    ok = (i >= 0) & (i < ACROSS) & (j >= 0) & (j < UP)
    return i, j, ok


def spots(p, a0, slopes):
    """How many metres of wire run through each cell across the line, 0..1."""
    al = p[:, 0] - a0
    h = p[:, 2] + np.where(al > 0, slopes[1], slopes[0]) * np.abs(al)  # wires fall away from the tower
    i, j, ok = cells(p[:, 1], h)
    ok &= np.abs(al) > 2.5
    seen = np.unique(np.stack([i[ok], j[ok], np.floor(al[ok]).astype(int)], 1), axis=0)
    n = np.zeros((ACROSS, UP), np.float32)
    np.add.at(n, (seen[:, 0], seen[:, 1]), 1)
    # A wire is thin: cells whose surroundings are full of points are trees or roofs
    around = uniform_filter((n > 0).astype(np.float32), 9, mode="constant") * 81
    q = np.pad(n, 1)
    s = n + 0.6 * (q[:-2, 1:-1] + q[2:, 1:-1] + q[1:-1, :-2] + q[1:-1, 2:]) + 0.3 * (q[:-2, :-2] + q[2:, 2:] + q[:-2, 2:] + q[2:, :-2])
    return maximum_filter(np.clip(s / 6.0, 0, 1) * np.clip(1.6 - around / 30.0, 0, 1), 3)


def steel_at(p):
    """Where along the line the steel stands: it piles up at one place, wires do not."""
    up = p[:, 2] > max(4.0, 0.45 * np.percentile(p[:, 2], 99.5))
    if up.sum() < 12:
        return 0.0
    h = gaussian_filter1d(np.histogram(p[up, 0], bins=104, range=(-13, 13))[0].astype(float), 4)
    x = (np.arange(104) + 0.5) * STEP - 13
    i = int(np.argmax(h * np.exp(-((x / 7.0) ** 2))))
    return float(x[i]) if h[i] > 1.9 * np.median(h[h > 0]) else 0.0


def fit(p, shapes, slopes, allowed, heights=None):
    """How well each kind explains the points of one support, best first: list of dict(score, kind, height, side, along,
    flip, pull, strung). Height in metres above the ground, side and along in metres from the mapped position, strung says
    for every phase whether a wire was seen there."""
    a0 = steel_at(p)
    wires = spots(p, a0, slopes)
    i, j, ok = cells(p[:, 1], p[:, 2])
    ok &= np.abs(p[:, 0] - a0) < 1.7
    own = np.zeros((ACROSS, UP), np.float32)
    own[i[ok], j[ok]] = 1
    if own.sum() < 6 and wires.sum() < 4:
        return []
    seen = np.flatnonzero(own.any(0) | (wires.max(0) > 0.2))
    lo, hi = (40, UP - 2) if heights is None else (int(heights[0] / STEP), min(int(heights[1] / STEP) + 1, UP - 2))
    tops = np.arange(lo, min(hi, seen.max() + 50))
    if not len(tops):
        return []
    size = (NX, NY)
    f_wires, f_wide, f_own = rfft2(wires, size), rfft2(maximum_filter(own, 3), size), rfft2(own, size)
    ink = np.concatenate([[0], np.cumsum(own.sum(0))])
    # Nothing of a tower is higher than its top. Leaves can be, but not in a tidy line
    near = own[ACROSS // 2 - 44 : ACROSS // 2 + 44].sum(0)
    over = np.concatenate([np.cumsum(near[::-1])[::-1], [0]])[np.minimum(tops + 5, UP)]
    over = np.clip(over / 14.0, 0, 1)
    at = np.ix_((SHIFTS + ACROSS // 2) % NX, tops)
    out = []
    for name in allowed:
        best = None
        for s in shapes[name]:
            w = irfft2(f_wires * s.f_holds, size)[at]
            b = irfft2(f_wide * s.f_steel, size)[at]
            n = ink[np.minimum(tops + 2, UP)] - ink[np.maximum(tops - s.depth - 1, 0)]
            e = irfft2(f_own * s.f_told, size)[at] / np.maximum(n, 8)
            total = w + 1.2 * b + 0.9 * e - 0.7 * over[None] - 0.0025 * np.abs(SHIFTS)[:, None] - 0.06 * s.pull
            x, y = np.unravel_index(np.argmax(total), total.shape)
            if best is None or total[x, y] > best["score"]:
                hx, hy = np.round(s.holds).astype(int).T
                strung = wires[np.clip(hx + SHIFTS[x] + ACROSS // 2, 0, ACROSS - 1), np.clip(tops[y] - hy, 0, UP - 1)]
                best = dict(score=float(total[x, y]), kind=name, height=float(tops[y] * STEP), side=float(SHIFTS[x] * STEP), along=a0, flip=s.flip, pull=s.pull, strung=strung.round(2).tolist(), told=float(e[x, y]))
        out.append(best)
    return sorted(out, key=lambda b: -b["score"])


# ---- one kind for each support, with the whole line in view -------------------------------------------------------

FAMILY = dict(double="lattice", strain="lattice", davit="davit", single="single", hframe115="frame", hframe161="frame", three115="frame", three161="frame", delta="delta", deltaend="delta", flat="flat")
TALL = dict(double=("doubletall", 57.0), strain=("doubletall", 57.0), delta=("deltatall", 58.0), deltaend=("deltatall", 58.0))
TYPICAL = dict(double=37.0, strain=38.0, single=30.0, davit=33.0, hframe115=18.0, hframe161=18.5, three115=17.0, three161=19.0, delta=37.0, deltaend=37.0, flat=24.0)


def candidates(kv, mapped):
    """Kinds that make sense for a voltage. Lattice towers are mapped as towers, never as poles."""
    if kv >= 400:
        return ["delta", "deltaend"]
    if kv >= 130 or kv == 0:
        k = ["double", "strain", "davit", "single", "hframe161", "three161"]
    else:
        k = ["hframe115", "three115", "double", "strain", "single", "davit", "flat"]
    return [n for n in k if n not in ("double", "strain", "flat")] if mapped == "pole" else k


def usual(kv, mapped):
    """What to draw where no survey reaches."""
    if kv >= 400:
        return "deltaend"
    if mapped == "pole":
        return "single" if kv >= 130 else "hframe115"
    return "double" if kv >= 130 or kv == 0 else "hframe115"


def body(p):
    """Share of the levels between 3 metres and well below the wires at which something stands close to the middle. The
    steel of a lattice tower is seen at nearly every level, wires and the crowns beside a line only at a few."""
    top = np.percentile(p[:, 2], 99.5)
    low, high = 3.0, max(6.0, 0.6 * top)
    p, best = p[(p[:, 2] > low) & (p[:, 2] < high)], 0.0
    for a in np.arange(-6, 6.1, 1.5):
        for c in np.arange(-6, 6.1, 1.5):
            m = p[(np.abs(p[:, 0] - a) < 2.5) & (np.abs(p[:, 1] - c) < 2.5)]
            best = max(best, len(np.unique(np.floor(m[:, 2] - low))) / np.ceil(high - low))
    return best


def stands(s, fits):
    """Whether what was found between two mapped towers is a tower: it has a body and looks like one of the kinds, and it is
    not the next tower itself, mapped a little beside its place. Checked against photographs for a dozen of them."""
    p = s["lidar"][0][2] / 20.0
    if len(p) < 100 or min(s["way"], 1 - s["way"]) * s["length"] < 80:
        return False
    b, score = body(p), max((f["score"] for f in fits), default=0)
    return (b >= 0.4 and score >= 1.55) or (b >= 0.85 and score >= 1.3)


def tops(seen):
    """Height of the highest points close to the middle of every support, where there are enough of them."""
    out = {}
    for k, s in seen.items():
        p = max(s["lidar"], key=lambda t: len(t[2]))[2] / 20.0 if s["lidar"] else np.zeros((0, 3))
        p = p[(np.abs(p[:, 0]) < 4) & (np.abs(p[:, 1]) < 9) & (p[:, 2] < 115)]
        if len(p) >= 25:
            out[k] = float(np.percentile(p[:, 2], 99.5))
    return out


def thin(seen):
    """Supports that only the survey of Mississippi reached, which has few points on steel and wires."""
    best = {k: max(s["lidar"], key=lambda t: len(t[2]))[0] for k, s in seen.items() if s["lidar"]}
    return {k for k, survey in best.items() if survey == "ms18"}


def least(kv):
    """No support of these voltages is lower."""
    return 26 if kv >= 400 else 14 if kv >= 130 else 12.5


def sure(b, kv, top, few):
    """Whether a shape explains the points of a support well enough. With few points a bush can look like a low support, and
    the beam of a tall one can be missing, so there the shape has to be a likely one and fit well or agree with the top."""
    if not few:
        return b["score"] > 0.95
    return b["height"] >= least(kv) and (b["score"] > 1.2 or (b["score"] > 0.9 and abs(b["height"] - top) < 3.5))


def decide(supports, fits, kv, turn, tops, few=frozenset()):
    """Kind, height and offset for every support: its own points first, but the line it belongs to has a say, because a
    line hardly ever changes its kind. few: supports with few points. Returns key -> dict(kind, height, side, along, flip,
    pull, strung, seen)."""
    votes, tall = {}, {}
    for k, s in supports.items():
        for b in fits.get(k, []):
            for w in s["line"]:
                v = votes.setdefault(w, {})
                f = FAMILY[b["kind"]]
                v[f] = v.get(f, 0) + max(b["score"] - 1.0, 0) ** 1.5
    out = {}
    for k, s in supports.items():
        v = {}
        for w in s["line"]:
            for f, x in votes.get(w, {}).items():
                v[f] = v.get(f, 0) + x
        m = max(v.values(), default=0)
        b = max(fits.get(k, []), key=lambda b: b["score"] + (0.5 * v.get(FAMILY[b["kind"]], 0) / m if m else 0), default=None)
        if b and sure(b, kv[k], tops.get(k, 0), k in few):
            out[k] = b | dict(seen=True)
            for w in s["line"]:
                tall.setdefault((w, FAMILY[b["kind"]]), []).append(b["height"])
    for k, s in supports.items():
        if k in out:
            continue
        v = {}
        for w in s["line"]:
            for f, x in votes.get(w, {}).items():
                v[f] = v.get(f, 0) + x
        kind = usual(kv[k], s["kind"])
        if v:
            f = max(v, key=v.get)
            kind = next((n for n in candidates(kv[k], s["kind"]) if FAMILY[n] == f), kind)
        # The points did not look like any kind, but the highest of them still tell the height
        b = max((b for b in fits.get(k, []) if FAMILY[b["kind"]] == FAMILY[kind]), key=lambda b: b["score"], default=None)
        if b and k in tops and (k not in few or (b["score"] > 0.8 and b["height"] >= least(kv[k]))) and (abs(b["height"] - tops[k]) < 2.5 or (FAMILY[kind] in ("lattice", "delta") and 24 < tops[k] < b["height"])):
            out[k] = b | dict(height=min(b["height"], tops[k] + 1.0), seen=True)
            continue
        if tops.get(k, 0) > 55 and kv[k] >= 130:
            kind = "strain" if kv[k] < 400 else "deltaend"
            out[k] = dict(kind=kind, height=tops[k] + 0.5, side=0.0, along=0.0, flip=1, pull=True, strung=[], seen=True, score=0.0)
            continue
        h = [x for w in s["line"] for x in tall.get((w, FAMILY[kind]), [])]
        out[k] = dict(kind=kind, height=float(np.median(h)) if len(h) > 2 else TYPICAL[kind], side=0.0, along=0.0, flip=1, pull=False, strung=[], seen=False, score=0.0)
    for k, b in out.items():
        # Where a line turns, its towers are made to take the pull
        if turn[k] > 20:
            b["pull"] = True
            b["kind"] = "strain" if b["kind"] == "double" and not b["seen"] else b["kind"]
        if b["kind"] in ("three115", "three161"):
            b["pull"] = True
        if b["kind"] in ("hframe115", "hframe161") and b["pull"]:
            b["kind"] = "three115" if b["kind"] == "hframe115" else "three161"
        if b["kind"] in TALL and b["height"] > TALL[b["kind"]][1]:
            b["kind"] = TALL[b["kind"]][0]
    return out


def main():
    """Fits every support whose points are there and keeps the results in MAD_RAW/power/fits.pkl; can be run again."""
    import pickle
    import time

    from common import RAW
    from grid_osm import read, volts
    from models.grid import structures as S

    lines, _, _ = read()
    way = {l["id"]: l for l in lines}
    f = RAW / "power" / "fits.pkl"
    done = pickle.loads(f.read_bytes()) if f.exists() else {}
    kinds, start, n = S.towers(), time.time(), 0
    shapes = outlines([kinds[k] for k in FAMILY])
    seen = {}
    for name in ("towers.pkl", "towers_more.pkl"):
        if (RAW / "power" / name).exists():
            seen |= pickle.loads((RAW / "power" / name).read_bytes())
    for k, s in seen.items():
        # What was found between mapped towers may be another one after the next search
        if (done.get(k) and k[0] != "more") or s["kind"] == "portal":
            continue
        p = max(s["lidar"], key=lambda t: len(t[2]))[2] / 20.0 if s["lidar"] else []
        kv = max(volts(way[w]["tags"]) for w in s["line"])
        done[k] = fit(p, shapes, (0.07, 0.07), candidates(kv, s["kind"])) if len(p) >= 20 else []
        n += 1
        if n % 200 == 0:
            f.write_bytes(pickle.dumps(done))
            print(n, round(time.time() - start), "s", flush=True)
    f.write_bytes(pickle.dumps(done))
    print(len(done), "supports,", n, "new")


if __name__ == "__main__":
    main()
