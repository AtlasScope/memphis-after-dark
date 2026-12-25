"""Which kind of tower stands where, how tall it is and exactly in which place, from the points of grid_lidar.py.

grid_match.py says how well every kind explains the points of one support. Where a survey left few points that is not
enough, so its line has a say: supports near each other on one line are mostly of one family, straight pieces hang their
wires, and bends pull them. How often each kind stands in which place is counted from the supports whose points are plain.
Where no survey reaches, the neighbours on the line decide alone.
"""
import numpy as np
from scipy.ndimage import gaussian_filter1d

from grid_match import PULLED, STEP


def steel_at(p):
    """Where along the line the steel stands: it piles up at one place, wires do not."""
    up = p[:, 2] > max(4.0, 0.45 * np.percentile(p[:, 2], 99.5))
    if up.sum() < 12:
        return 0.0
    h = gaussian_filter1d(np.histogram(p[up, 0], bins=104, range=(-13, 13))[0].astype(float), 4)
    x = (np.arange(104) + 0.5) * STEP - 13
    i = int(np.argmax(h * np.exp(-((x / 7.0) ** 2))))
    return float(x[i]) if h[i] > 1.9 * np.median(h[h > 0]) else 0.0


# Kinds that replace each other within one line, and the height of each where nothing was seen
FAMILY = dict(double="lattice", strain="lattice", angle="lattice", anglewide="lattice", waist="waist", umbrella="umbrella", umbrellathree="umbrella", hframe115="frame", hframe161="frame", hframeopen="frame", three115="frame", three161="frame", hframe230="large", single="pole", singlestrut="pole", singleend="pole", post="post", tripost="slim", tee="tee", davit="davit", delta="delta", deltaend="delta", corner="delta")
TYPICAL = dict(double=37.0, strain=38.0, angle=39.0, anglewide=40.0, waist=26.0, umbrella=25.0, umbrellathree=25.0, hframe115=18.0, hframe161=16.5, hframeopen=16.5, three115=17.5, three161=17.5, hframe230=28.5, single=30.0, singlestrut=30.0, singleend=30.0, post=29.0, tripost=22.5, tee=20.0, davit=30.5, delta=37.0, deltaend=36.0, corner=40.0)
# Above these heights the bodies differ
TALL = dict(double=("doubletall", 57.0), strain=("doubletall", 57.0), angle=("doubletall", 57.0), anglewide=("doubletall", 57.0), delta=("deltatall", 58.0), deltaend=("deltatall", 58.0), corner=("deltatall", 58.0))
LATTICE = {"lattice", "waist", "umbrella", "delta"}

NORMAL = 8.0  # evidence from which a support speaks for itself


def candidates(kv):
    """Kinds that make sense for a voltage; every one of them was found around Memphis at that voltage."""
    if kv >= 400:
        return ["delta", "deltaend", "corner"]
    if kv >= 130 or kv == 0:
        return ["double", "strain", "angle", "anglewide", "waist", "umbrella", "single", "singlestrut", "singleend", "post", "tripost", "tee", "davit", "hframe161", "hframeopen", "three161"] + (["hframe230"] if kv >= 200 else [])
    return ["hframe115", "hframe161", "hframeopen", "three115", "umbrella", "umbrellathree", "waist", "double", "strain", "angle", "single", "singlestrut", "singleend", "post", "tripost", "davit"]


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


def tops(seen):
    """Height of the highest points close to the middle of every support, where there are enough of them."""
    out = {}
    for k, s in seen.items():
        p = max(s["lidar"], key=lambda t: len(t[2]))[2] / 20.0 if s["lidar"] else np.zeros((0, 3))
        p = p[(np.abs(p[:, 0]) < 4) & (np.abs(p[:, 1]) < 9) & (p[:, 2] < 115)]
        if len(p) >= 25:
            out[k] = float(np.percentile(p[:, 2], 99.5))
    return out


def least(kv):
    """No support of these voltages is lower."""
    return 26 if kv >= 400 else 13


class Lines:
    """What the neighbours on the same lines say about each support."""

    def __init__(self, supports):
        self.ks = list(supports)
        self.at = {k: i for i, k in enumerate(self.ks)}
        way = {}
        for k, s in supports.items():
            for w in s["line"]:
                way.setdefault(w, []).append(self.at[k])
        xy = np.array([(s["e"], s["n"]) for s in supports.values()])
        rows = [[] for _ in self.ks]
        for w, i in way.items():
            i = np.array(i)
            for a in i:
                b = i[i != a]
                rows[a].append((b, np.exp(-np.hypot(*(xy[b] - xy[a]).T) / 1500) + 0.04))
        self.rows = [(np.concatenate([r[0] for r in q]), np.concatenate([r[1] for r in q])) if q else (np.zeros(0, int), np.zeros(0)) for q in rows]

    def sum(self, votes):
        """Votes of the neighbours, near ones more: one row for each support."""
        return np.stack([votes[i].T @ w if len(i) else np.zeros(votes.shape[1]) for i, w in self.rows])


def decide(supports, fits, kv, turn, ends, tops):
    """Kind, height and offset for every support. fits: key -> results of grid_match.match; turn: degrees by which the line
    bends there; ends: whether it ends. Returns key -> dict(kind, height, side, along, flip, pull, strung, seen)."""
    names = list(FAMILY)
    fam = sorted(set(FAMILY.values()))
    of = np.array([fam.index(FAMILY[n]) for n in names])
    lines = Lines(supports)
    n = len(lines.ks)
    gain, may = np.zeros((n, len(names))), np.zeros((n, len(names)), bool)
    best = np.zeros(n)
    bend, volt = np.zeros(n, int), np.zeros(n, int)
    for i, (k, s) in enumerate(supports.items()):
        for q in candidates(kv[k]):
            j = names.index(q)
            may[i, j] = True
            # People who map lines tell towers from poles, though not always rightly
            lattice = FAMILY[q] in LATTICE
            gain[i, j] = -2.0 if s["kind"] == "pole" and lattice else -1.5 if s["kind"] == "tower" and not lattice and FAMILY[q] != "frame" else 0.0
        for b in fits.get(k, []):
            if b["kind"] in names:
                gain[i, names.index(b["kind"])] += b["gain"]
                best[i] = max(best[i], b["gain"])
        bend[i] = 2 if ends[k] or turn[k] > 12 else 1 if turn[k] > 2.5 else 0
        volt[i] = 2 if kv[k] >= 400 else 1 if kv[k] >= 130 or kv[k] == 0 else 0
    gain[~may] = -1e9
    weight = np.clip(best / 25.0, 0, 1)[:, None]

    def shares(g):
        e = np.exp(g - g.max(1, keepdims=True))
        return e / e.sum(1, keepdims=True)

    post = shares(gain)
    for _ in range(6):
        votes = post * weight
        # How often a family is used at a voltage, and each kind of it where a line runs straight, bends and turns
        families = np.zeros((3, len(fam)))
        within = np.zeros((3, 3, len(names)))
        for v in range(3):
            families[v] = [votes[volt == v][:, of == f].sum() for f in range(len(fam))]
            for b in range(3):
                q = votes[(volt == v) & (bend == b)].sum(0) + 0.02
                within[v, b] = q / np.array([q[of == f].sum() for f in range(len(fam))])[of]
        families = (families + 0.3) / (families + 0.3).sum(1, keepdims=True)
        near = lines.sum(votes)
        near_f = np.stack([near[:, of == f].sum(1) for f in range(len(fam))], 1)
        p_f = (near_f + 0.4 * families[volt]) / (near_f.sum(1, keepdims=True) + 0.4)
        # Kinds of one family that a line prefers, as far as they fit the place
        own = within[volt, bend] * (near + 0.3 * near_f[:, of] * within[volt, bend] + 0.05)
        own /= np.stack([own[:, of == f].sum(1) for f in range(len(fam))], 1)[:, of]
        p = np.log(np.maximum(p_f[:, of], 0.004)) + np.log(np.maximum(own, 0.01))
        post = shares(np.where(may, gain + 1.6 * p, -1e9))

    pick = np.array([names[j] for j in post.argmax(1)])
    # Heights and sides that the neighbours of the same family have
    high, side = np.zeros(n), np.zeros(n)
    sure = np.zeros(n, bool)
    out = {}
    for i, k in enumerate(lines.ks):
        b = next((b for b in fits.get(k, []) if b["kind"] == pick[i]), None)
        if b and b["gain"] > NORMAL and b["height"] >= least(kv[k]):
            out[k] = {q: b[q] for q in ("kind", "height", "side", "along", "flip", "pull", "strung")} | dict(seen=True, gain=b["gain"])
            sure[i], high[i], side[i] = True, b["height"], b["flip"]
    for i, k in enumerate(lines.ks):
        if k in out:
            continue
        j, w = lines.rows[i]
        ok = sure[j] & np.array([FAMILY[pick[q]] == FAMILY[pick[i]] for q in j], bool) if len(j) else np.zeros(0, bool)
        h, flip = TYPICAL[pick[i]], 1
        if ok.sum() > 1:
            j, w = j[ok], w[ok]
            order = np.argsort(high[j])
            h = float(high[j][order][np.searchsorted(np.cumsum(w[order]), w.sum() / 2)])
            flip = 1 if (side[j] * w).sum() >= 0 else -1
        # The points did not show a kind, but the highest of them can still tell the height
        seen = k in tops and max(0.72 * h, least(kv[k])) < tops[k] < 1.3 * h
        out[k] = dict(kind=str(pick[i]), height=tops[k] + 0.3 if seen else h, side=0.0, along=0.0, flip=flip, pull=False, strung=[], seen=seen, gain=0.0)
    for k, b in out.items():
        b["pull"] = b["kind"] in PULLED
        if b["kind"] in TALL and b["height"] > TALL[b["kind"]][1]:
            b["kind"] = TALL[b["kind"]][0]
    return out


def main():
    """Tries all kinds on every support that has points and keeps the results in MAD_RAW/power/matches.pkl. Can be stopped
    and run again: only supports that are not in the file are done."""
    import pickle
    import time

    from common import RAW
    from grid_match import match, rooms
    from grid_osm import read, volts
    from models.grid import structures as S

    lines, _, _ = read()
    way = {l["id"]: l for l in lines}
    f = RAW / "power" / "matches.pkl"
    done = pickle.loads(f.read_bytes()) if f.exists() else {}
    kinds, start, n = S.towers(), time.time(), 0
    shapes = rooms([kinds[k] for k in FAMILY])
    seen = {}
    for name in ("towers.pkl", "towers_more.pkl"):
        if (RAW / "power" / name).exists():
            seen |= pickle.loads((RAW / "power" / name).read_bytes())
    for k, s in seen.items():
        # What was found between mapped towers may be another one after the next search
        if (k in done and k[0] != "more") or s["kind"] == "portal":
            continue
        p = max(s["lidar"], key=lambda t: len(t[2]))[2] / 20.0 if s["lidar"] else np.zeros((0, 3))
        p = p[p[:, 2] < 115]
        kv = max(volts(way[w]["tags"]) for w in s["line"])
        done[k] = match(p, steel_at(p), shapes, candidates(kv)) if len(p) >= 20 else []
        n += 1
        if n % 200 == 0:
            f.write_bytes(pickle.dumps(done))
            print(n, round(time.time() - start), "s", flush=True)
    f.write_bytes(pickle.dumps(done))
    print(len(done), "supports,", n, "new")


if __name__ == "__main__":
    main()
