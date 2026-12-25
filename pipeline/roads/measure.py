"""Finds the real edges of the pavement in the core: lidar step and brightness, picture greenness.

Every street is sampled in cross sections 3 m apart. A dynamic programme follows the kerb along
the street on each side, so that parked cars, trees and shadows cannot pull it away for long.
"""
import pickle

import numpy as np
from scipy.ndimage import gaussian_filter1d

from .graph import CLASSES
from .source import WORK, Raster

STEP = 3.0  # metres between cross sections
D = 0.25  # metres between samples across
REACH = 17.0
OFF = np.arange(-REACH, REACH + 1e-6, D)


def along(p, step=STEP, ends=True):
    """Stations on a polyline: arc length, points, unit tangents."""
    d = np.diff(p, axis=0)
    L = np.hypot(d[:, 0], d[:, 1])
    s = np.r_[0, np.cumsum(L)]
    n = max(1, int(round(s[-1] / step)))
    t = np.linspace(0, s[-1], n + 1) if ends else (np.arange(n) + 0.5) * s[-1] / n
    q = np.stack([np.interp(t, s, p[:, 0]), np.interp(t, s, p[:, 1])], 1)
    h = np.minimum(1.0, s[-1] / 2)
    a = np.stack([np.interp(np.maximum(t - h, 0), s, p[:, 0]), np.interp(np.maximum(t - h, 0), s, p[:, 1])], 1)
    b = np.stack([np.interp(np.minimum(t + h, s[-1]), s, p[:, 0]), np.interp(np.minimum(t + h, s[-1]), s, p[:, 1])], 1)
    u = b - a
    u /= np.maximum(np.hypot(u[:, 0], u[:, 1]), 1e-9)[:, None]
    return t, q, u


def smooth_rows(v, w, sigma):
    """Weighted Gaussian mean along the street, blind to samples of weight zero."""
    if len(v) == 1:
        return v, w
    m = "nearest"
    n = gaussian_filter1d(np.where(w > 0, v, 0) * w, sigma, axis=0, mode=m)
    d = gaussian_filter1d(w, sigma, axis=0, mode=m)
    return n / np.maximum(d, 1e-6), d


def shift(a, k):
    """Samples k cells further out, edge repeated."""
    i = np.clip(np.arange(a.shape[1]) + k, 0, a.shape[1] - 1)
    return a[:, i]


def follow(score, prior, tight, jump=0.9):
    """Best path through a table of scores (stations x offsets) that moves slowly sideways."""
    n, m = score.shape
    o = np.arange(m) * D
    c = score - tight * ((o[None] - prior[:, None]) / 2.5) ** 2
    reach = 3
    best = np.empty((n, m), np.float32)
    came = np.zeros((n, m), np.int16)
    best[0] = c[0]
    pad = np.full(reach, -1e9, np.float32)
    cost = np.array([jump * (abs(k) * D / 0.5) ** 1.0 for k in range(-reach, reach + 1)], np.float32) * 0.5
    for i in range(1, n):
        b = np.r_[pad, best[i - 1], pad]
        w = np.lib.stride_tricks.sliding_window_view(b, 2 * reach + 1) - cost
        k = w.argmax(1)
        came[i] = k - reach
        best[i] = c[i] + w[np.arange(m), k]
    path = np.empty(n, np.int64)
    path[-1] = best[-1].argmax()
    for i in range(n - 1, 0, -1):
        path[i - 1] = path[i] + came[i][path[i]]
    return path


class Sections:
    """Lidar and picture values across streets."""

    def __init__(self):
        self.z = Raster("lidar/r0_dtm_050.tif")
        self.top = Raster("lidar/r0_dsm_050.tif")
        self.i = Raster("lidar/r0_intensity_050.tif")
        self.rgbn = Raster("imagery/r0_2025_030.tif", band=(1, 2, 3, 4), keep=60)

    def __call__(self, q, u):
        # offsets grow to the right of the way
        x = q[:, None, 0] + u[:, None, 1] * OFF[None]
        y = q[:, None, 1] - u[:, None, 0] * OFF[None]
        z = self.z(x, y)
        h = self.top(x, y) - z
        r, g, b, n = np.moveaxis(self.rgbn(x, y), -1, 0)
        lum = (r + g + b) / 3
        ndvi = (n - r) / (n + r + 1)
        return dict(z=z, h=h, i=self.i(x, y) / 1000, lum=lum, ndvi=ndvi)


def half_width(e):
    w = sum(x["width"] for x in e["lanes"])
    extra = {"residential": 1.6, "unclassified": 1.0, "tertiary": 0.8, "secondary": 0.6, "primary": 0.6}.get(e["cls"], 0.3)
    return w / 2 + (0 if any(x["kind"] == "park" for x in e["lanes"]) else extra)


def kerbs(e, sections, cut0, cut1, sigma=3.0, prior=None, tight=0.35):
    """Offsets of the left and right pavement edge along one street, with evidence for a raised kerb."""
    s, q, u = along(e["p"])
    f = sections(q, u)
    c = len(OFF) // 2
    z, h = f["z"], f["h"]
    clear = np.where(np.isfinite(z), 1.0, 0.0) * np.where(h > 0.6, 0.04, 1.0)
    crown = np.median(np.where(np.isfinite(z), z, 0)[:, np.abs(OFF) < 1.5], axis=1)
    inside = (s > cut0) & (s < s[-1] - cut1)
    if inside.sum() < 3:
        inside = np.abs(s - s[-1] / 2) <= max(3.1, s[-1] * 0.2)
    w = clear * np.where(inside, 1.0, 0.02)[:, None]
    zz, _ = smooth_rows(np.nan_to_num(z - crown[:, None]), w, sigma)
    ii, _ = smooth_rows(f["i"], w, sigma)
    low = np.where(h > 1.6, 0.05, 1.0) * np.where(inside, 1.0, 0.02)[:, None]
    nd, seen = smooth_rows(f["ndvi"], low, sigma)
    lum, _ = smooth_rows(f["lum"], low, sigma)
    base = np.median(ii[:, np.abs(OFF) < 3.5], axis=1)[:, None]
    out = {}
    prior = prior or (half_width(e),) * 2
    for side, sign in (("L", -1), ("R", 1)):
        pick = np.arange(c, len(OFF)) if sign > 0 else np.arange(c, -1, -1)
        a, b, g, l = zz[:, pick], ii[:, pick], nd[:, pick], lum[:, pick]
        rise = shift(a, 3) - a  # 0.75 m further out against here
        fall = a - shift(a, -4)
        kink = np.clip((rise - np.minimum(fall, 0.02) * 0.6) / 0.14, -1, 1.5)
        jump = np.clip((shift(b, 3) - shift(b, -2)) / np.maximum(base * 0.6 + 2.5, 4), -1, 1.3)
        green = np.clip((shift(g, 4) - shift(g, -3)) / 0.16, -0.6, 1.0)
        score = 1.0 * kink + 0.8 * jump + 0.5 * green
        # pavement between here and the crown must look like pavement: penalise bright strips crossed on the way
        o = np.arange(a.shape[1]) * D
        # but never more than a cap, a white crosswalk or a pale patch must not end the street
        over = np.clip((b - base) / np.maximum(base, 4) - 0.55, 0, 1.5) + np.clip((g - (-0.02)) / 0.1, 0, 1.5) * 0.7
        score = score - 0.05 * np.cumsum(over, axis=1)
        score[:, o < 1.1] = -4
        path = follow(score.astype(np.float32), np.full(len(s), prior[0 if sign < 0 else 1]), tight)
        path = np.where(inside, path, np.interp(s, s[inside], path[inside]).round()).astype(int)
        k = np.arange(len(s))
        v = score[k, path]
        out[side] = o[path] + 0.12
        out[side + "q"] = float(np.mean(v[inside]))
        out[side + "step"] = float(np.median((shift(a, 3) - a)[k, path][inside]))
        out[side + "green"] = float(np.median(shift(g, 6)[k, path][inside]))
    out["s"], out["q"], out["u"], out["inside"] = s, q, u, inside
    out["lum"] = np.average(lum[inside], axis=0)
    out["int"] = np.average(ii[inside], axis=0)
    out["nd"] = np.average(nd[inside], axis=0, weights=np.minimum(seen[inside], 1) + 1e-4)
    return out


def straighten(s, o, eps=0.3):
    """Few straight pieces instead of a noisy track: kerbs are built with a string line."""
    if len(s) < 4 or np.ptp(o) < 0.4:
        return np.array([[s[0], np.median(o)], [s[-1], np.median(o)]])
    keep = [0, len(s) - 1]
    while True:
        keep.sort()
        fit = np.interp(s, s[keep], o[keep])
        k = int(np.abs(fit - o).argmax())
        if abs(fit[k] - o[k]) <= eps or len(keep) > 12:
            break
        keep.append(k)
    # least squares over the chosen knots
    a = np.stack([np.interp(s, s[keep], np.eye(len(keep))[i]) for i in range(len(keep))], 1)
    v = np.linalg.lstsq(np.vstack([a, 0.05 * np.eye(len(keep))]), np.r_[o, 0.05 * o[keep]], rcond=None)[0]
    return np.stack([s[keep], v], 1)


def crossing_width(edges, at, e, end):
    """How far the other streets at this end reach along ours."""
    node = e["a"] if end == 0 else e["b"]
    on = (e["next"][end] or (-1,))[0]
    return max((half_width(edges[i]) for i, _ in at[node] if i not in (e["id"], on) and edges[i]["cls"] not in ("driveway", "parking_aisle")), default=-2)


SHARED = {}  # what the worker processes inherit


def job(a):
    """Measures some streets and leaves the result on disk, so that a run can be continued."""
    path, ids = a
    if path.exists():
        return path
    edges, at, prior = SHARED["edges"], SHARED["at"], SHARED["prior"]
    if "sections" not in SHARED:
        SHARED["sections"] = Sections()
    sec = SHARED["sections"]
    out = {}
    for i in ids:
        e = edges[i]
        cut = [crossing_width(edges, at, e, k) + 5 for k in (0, 1)]
        f = kerbs(e, sec, *cut, **({} if prior is None or i not in prior else dict(prior=prior[i][0], tight=prior[i][1])))
        r = dict(length=f["s"][-1], lum=f["lum"].astype(np.float32), int=f["int"].astype(np.float32), nd=f["nd"].astype(np.float32))
        for k in "LR":
            r[k] = straighten(f["s"], f[k])
            r[k + "q"], r[k + "step"], r[k + "green"] = f[k + "q"], f[k + "step"], f[k + "green"]
            r[k + "m"] = float(np.median(f[k][f["inside"]]))
        out[e["key"]] = r
    tmp = path.with_suffix(".tmp")
    tmp.write_bytes(pickle.dumps(out, protocol=4))
    tmp.rename(path)
    return path


def street_priors(edges, first):
    """Typical kerb distance of the same street nearby, for blocks where the kerb cannot be seen."""
    by = {}
    for i, r in first.items():
        e = edges[i]
        by.setdefault((e["tags"].get("name") or f"#{e['way']}", e["cls"], e["oneway"], len(e["lanes"])), []).append(i)
    out = {}
    for ids in by.values():
        c = np.array([edges[i]["p"].mean(0) for i in ids])
        L = np.array([first[i]["length"] for i in ids])
        for a, i in enumerate(ids):
            near = np.exp(-np.hypot(*(c - c[a]).T) / 350)
            w, conf = [], []
            for k in "LR":
                v = np.array([first[j][k + "m"] for j in ids])
                g = np.array([max(first[j][k + "q"] - 0.6, 0.0) for j in ids]) * np.minimum(L, 150) * near
                if g.sum() < 4:
                    w.append(half_width(edges[i])), conf.append(0)
                    continue
                o = np.argsort(v)
                w.append(float(v[o][np.searchsorted(np.cumsum(g[o]), g.sum() / 2)])), conf.append(min(1, g.sum() / 40))
            q = min(first[i]["Lq"], first[i]["Rq"])
            out[i] = (tuple(w), 0.35 + (1.6 if q < 0.8 else 0.5) * min(conf))
    return out


def measure(edges, at, box, procs=2, fresh=False):
    from multiprocessing import Pool

    folder = WORK / "kerbs"
    if fresh and folder.exists():
        for f in folder.iterdir():
            f.unlink()
    folder.mkdir(parents=True, exist_ok=True)
    ids = []
    for e in edges:
        m = e["p"].mean(0)
        L = np.hypot(*np.diff(e["p"], axis=0).T).sum()
        if e["level"] == 0 and L > 14 and e["cls"] != "parking_aisle" and box[0] + 20 < m[0] < box[2] - 20 and box[1] + 20 < m[1] < box[3] - 20:
            ids.append((int(m[0] // 256), int(m[1] // 256), e["id"]))
    ids.sort()
    ids = [i for *_, i in ids]
    which = {e["key"]: e["id"] for e in edges}

    def run(name, ids, prior):
        SHARED.update(edges=edges, at=at, prior=prior)
        SHARED.pop("sections", None)
        jobs = [(folder / f"{name}_{a:05d}.pkl", ids[a:a + 130]) for a in range(0, len(ids), 130)]
        out = {}
        with Pool(procs, maxtasksperchild=12) as pool:
            for k, f in enumerate(pool.imap_unordered(job, jobs)):
                out.update({which[x]: r for x, r in pickle.loads(f.read_bytes()).items()})
                print(f"  kerbs {name} {k + 1}/{len(jobs)}", flush=True)
        return out

    first = run("a", ids, None)
    weak = [i for i in ids if min(first[i]["Lq"], first[i]["Rq"]) < 0.95]
    again = run("b", weak, street_priors(edges, first))
    for i, r in again.items():
        r["firstq"] = (first[i]["Lq"], first[i]["Rq"])
        first[i] = r
    return {edges[i]["key"]: r for i, r in first.items()}
