"""The lettering of aircraft, halls and signs as one small distance field, sharp at any distance and nearly free to draw."""
import base64

import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import distance_transform_edt

from mesh_format import lettering

# Name: (text, font, weight, height of the capitals in texels, letter spacing as a share of it)
TEXTS = {
    "fedex": ("FedEx", "jost", 800, 92, -0.055),
    "express": ("Express", "jost", 500, 44, 0.0),
    "southwest": ("Southwest", "jost", 700, 44, 0.0),
    "american": ("American", "jost", 600, 44, -0.01),
    "delta": ("DELTA", "jost", 600, 44, 0.06),
    "united": ("UNITED", "jost", 600, 44, 0.08),
    "frontier": ("FRONTIER", "jost", 700, 44, 0.02),
    "allegiant": ("allegiant", "jost", 600, 44, 0.0),
    "breeze": ("breeze", "jost", 700, 44, 0.0),
    "kalitta": ("Kalitta Air", "jost", 700, 44, 0.0),
    "ups": ("UPS", "jost", 700, 44, 0.02),
    "force": ("U.S. AIR FORCE", "jost", 600, 36, 0.04),
}
WIDTH, REACH, FINE = 1024, 7, 6
ORDER = list(TEXTS)


def atlas():
    """Returns (bytes image, {name: (left, baseline, width, capitals, split)}); values fall 128 to 0 over REACH texels outside."""
    at, shelf, tall, rects, jobs = 4, 4, 0, {}, []
    for name, (text, font, weight, cap, space) in sorted(TEXTS.items(), key=lambda t: -t[1][3]):
        shapes, width = lettering(text, font, weight, cap, space * cap, 8)
        below = max(0.0, max(-g.bounds[1] for g in shapes))
        above = max(g.bounds[3] for g in shapes)
        w, h = int(np.ceil(width)) + 2 * REACH + 2, int(np.ceil(above + below)) + 2 * REACH + 2
        if at + w > WIDTH:
            at, shelf, tall = 4, shelf + tall, 0
        # A two-colour word changes colour between two letters.
        split = (shapes[2].bounds[2] + shapes[3].bounds[0]) / 2 if name == "fedex" else 1e4
        rects[name] = (at + REACH + 1, shelf + REACH + 1 + np.ceil(above), width, cap, split)
        jobs.append((shapes, rects[name]))
        at, tall = at + w, max(tall, h)
    height = int(np.ceil((shelf + tall) / 32) * 32)
    big = Image.new("L", (WIDTH * FINE, height * FINE), 0)
    pen = ImageDraw.Draw(big)
    for shapes, (x, y, *_) in jobs:
        for g in shapes:
            for p in getattr(g, "geoms", [g]):
                pen.polygon([((x + a) * FINE, (y - b) * FINE) for a, b in p.exterior.coords], fill=255)
                for hole in p.interiors:
                    pen.polygon([((x + a) * FINE, (y - b) * FINE) for a, b in hole.coords], fill=0)
    ink = np.asarray(big) > 127
    d = np.where(ink, distance_transform_edt(ink) - 0.5, 0.5 - distance_transform_edt(~ink)) / FINE
    d = d.reshape(height, FINE, WIDTH, FINE).mean((1, 3))
    return np.clip(np.round(128 + d / REACH * 127), 0, 255).astype(np.uint8), rects


def packed():
    """The field for the head of the model file: differences along each row, which gzip likes, as base64 text."""
    img, rects = atlas()
    step = np.diff(img.astype(np.int16), axis=1, prepend=0).astype(np.uint8)
    return {"size": [WIDTH, img.shape[0]], "reach": REACH, "field": base64.b64encode(step.tobytes()).decode(), "at": [[round(float(v), 2) for v in rects[n]] for n in ORDER], "order": ORDER}


_rects = None


def measure(name):
    global _rects
    if _rects is None:
        _rects = {}
        for n, (text, font, weight, cap, space) in TEXTS.items():
            _rects[n] = lettering(text, font, weight, cap, space * cap, 2)[1] / cap
    return _rects[name]
