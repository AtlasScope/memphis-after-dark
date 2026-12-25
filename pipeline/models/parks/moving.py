"""What moves at the landing: the floating dock, and the arms of the wind sculpture.

Writes public/data/models/parks.moving.bin and parks.moving.json; src/world/Riverside.ts sets the dock on the river and turns
the arms. The dock's outline is in the table too, for whoever moors a boat at it.
"""
import json

from common import OUT
from mesh_format import save_bundle

from .kit import *
from .landing import GALV, RED, RED_DARK, RED_LIT

# Middle, heading of its long axis (degrees clockwise from north) and size of the dock of 2014, from the aerial picture
DOCK = dict(east=46.7, north=-415.7, heading=48.7, length=124.4, width=8.4, deck=1.3)
SHELTERS = -6.0, 2.5


def fender(b, x, z, side):
    """Steel shield that keeps a towboat off the deck: upright plate, raked back on the inside."""
    s = side
    y0, y1 = 0.2, 2.75
    p = lambda dx, y, dz: (x + s * dx, y, z + dz)
    a = 0.62
    # Lamps at their feet on the deck shine red up the inside, as photographed in 2016; the river side stays dark
    up_ = lambda k: lambda q: lit(RED_LIT, k) * np.clip(1.15 - 0.42 * (q[:, 1] - y0), 0.15, 1)
    glow = lambda k: dict(color=RED_LIT, mat=PAINT, light=up_(k))
    quad(b, [p(0.42, y0, a), p(0.42, y0, -a), p(0.42, y1, -a), p(0.42, y1, a)][:: 1 if s > 0 else -1], **glow(0.04))
    quad(b, [p(0.0, y1 - 1.35, -a), p(0.0, y1 - 1.35, a), p(0.30, y1, a), p(0.30, y1, -a)][:: 1 if s > 0 else -1], **glow(0.55))
    quad(b, [p(0.30, y1, a), p(0.42, y1, a), p(0.42, y1, -a), p(0.30, y1, -a)][:: 1 if s > 0 else -1], both=True, **glow(0.1))
    for dz in (-a, a):
        quad(b, [p(0.42, y0, dz), p(0.42, y1, dz), p(0.30, y1, dz), p(-0.05, y0, dz)], both=True, **glow(0.22))


def winch(b, z):
    """Mooring winch on an outrigger towards the bank."""
    b.box((5.7, 0.95, z), (3.2, 0.35, 3.4), color=RED, mat=PAINT)
    b.tube([(5.9, 1.95, z - 1.2), (5.9, 1.95, z + 1.2)], 0.72, sides=14, color=(120, 44, 46), mat=PAINT)
    for dz in (-1.25, 1.25):
        b.tube([(5.9, 1.95, z + dz - 0.05), (5.9, 1.95, z + dz + 0.05)], 1.0, sides=16, color=RED, mat=PAINT)
    b.box((4.7, 1.75, z), (0.8, 1.2, 1.5), color=RED_DARK, mat=PAINT)


def shelter(b, z):
    """Bench under a dark awning."""
    for dz in (-2.3, 2.3):
        b.beam((2.6, 1.3, z + dz), (2.2, 3.7, z + dz), 0.09, 0.09, color=(34, 34, 38), mat=PAINT)
    top = [(3.2, 3.55, z + 2.6), (3.2, 3.55, z - 2.6), (0.9, 3.95, z - 2.6), (0.9, 3.95, z + 2.6)]
    quad(b, top, both=True, color=(38, 36, 48), mat=MATTE)
    for k in range(4):
        b.beam((2.05 - 0.14 * k, 1.75, z - 2.1), (2.05 - 0.14 * k, 1.75, z + 2.1), 0.11, 0.04, color=(122, 96, 72), mat=WOOD)
    for k in range(3):
        b.beam((2.22 + 0.03 * k, 1.92 + 0.15 * k, z - 2.1), (2.22 + 0.03 * k, 1.92 + 0.15 * k, z + 2.1), 0.04, 0.11, color=(122, 96, 72), mat=WOOD)


def dock():
    """The barge itself; y counts from the water, -z looks upstream, +x to the bank."""
    b = MeshBuilder("dock")
    L, W, top = DOCK["length"], DOCK["width"], DOCK["deck"]
    h, w = L / 2, W / 2
    hull = dict(color=RED, mat=PAINT)
    for x, s in ((w, 1), (-w, -1)):
        n = 26
        for k in range(n):
            z0, z1 = -h + L * k / n, -h + L * (k + 1) / n
            v = [(x, -1.4, z1), (x, -1.4, z0), (x, 1.12, z0), (x, 1.12, z1)]
            quad(b, v if s > 0 else v[::-1], light=lambda p: lit(RED, 0.02) * np.clip(p[:, 1], 0, 1), color=np.array(RED) * (0.94 + 0.10 * (k % 2)), mat=PAINT, ao=0.9)
            b.box((x + s * 0.05, 0.1, z0), (0.10, 2.0, 0.14), skip=("-y", "+y"), **hull)
        b.box((x, 1.2, 0), (0.34, 0.24, L), **hull)
    for z, s in ((h, 1), (-h, -1)):
        v = [(-w, -1.4, z), (w, -1.4, z), (w, 1.2, z), (-w, 1.2, z)]
        quad(b, v if s > 0 else v[::-1], **hull)
    # Grey planks in the middle, painted steel along the edges; the planking is narrower near the drum
    parts = [(-h + 0.4, 18.0, -2.9, 2.3), (18.0, h - 0.4, -1.6, 1.6)]
    for z0, z1, x0, x1 in parts:
        n = max(1, int((z1 - z0) / 12))
        for k in range(n):
            a, c = z0 + (z1 - z0) * k / n, z0 + (z1 - z0) * (k + 1) / n
            tint = np.array((132, 128, 122)) * (0.94 + 0.05 * (k * 7 % 3))
            quad(b, [(x0, top, c), (x1, top, c), (x1, top, a), (x0, top, a)], uv=[(0, c + h), (x1 - x0, c + h), (x1 - x0, a + h), (0, a + h)], color=tint, mat=WOOD)
    # Painted deck: red light lies in pools below the awnings and at the foot of the lamps, the rest is dark
    zs = np.linspace(h, -h, 64)
    pool = lambda p: lit((112, 52, 52), 0.6) * (0.05 + sum(0.62 * np.exp(-((p[:, 2] - z) / 3.4) ** 2) for z in SHELTERS) + sum(0.20 * np.exp(-((p[:, 2] - z) / 2.2) ** 2) for z in np.arange(9) * 14.0 - h + 12))
    for z0, z1 in zip(zs, zs[1:]):
        quad(b, [(-w, top - 0.03, z0), (w, top - 0.03, z0), (w, top - 0.03, z1), (-w, top - 0.03, z1)], color=(112, 52, 52), mat=PAINT, light=pool)
    for k in range(int(L / 4.0) - 1):
        fender(b, -w, -h + 4.0 + k * 4.0, -1)
    for z in (-33.0, 37.0):
        winch(b, z)
    for z in SHELTERS:
        shelter(b, z)
    # Black rails, open where boats come alongside
    rail = dict(color=(26, 26, 30), mat=PAINT)
    for x, spans in ((w - 0.25, [(-h + 0.6, h - 6.5)]), (-w + 0.45, [(-h + 0.6, -h + 26), (6.0, h - 0.6)])):
        for z0, z1 in spans:
            for y in (0.42, 0.75, 1.07):
                b.beam((x, top + y, z0), (x, top + y, z1), 0.045, 0.045, **rail)
            n = max(1, round((z1 - z0) / 2.4))
            for k in range(n + 1):
                z = z0 + (z1 - z0) * k / n
                b.beam((x, top, z), (x, top + 1.07, z), 0.05, 0.05, up=(1, 0, 0), **rail)
    # Cabin, bollards, lamps on short posts, and the plate that leads over to the ramp
    b.box((-0.9, top + 1.25, h - 5.4), (2.3, 2.5, 2.6), color=(206, 206, 202), mat=CORRUGATED)
    b.box((-0.9, top + 2.56, h - 5.4), (2.6, 0.12, 2.9), color=(150, 150, 148), mat=PAINT)
    for k in range(9):
        z = -h + 7 + k * 14
        for dz in (-0.35, 0.35):
            b.tube([(-w + 0.75, top, z + dz), (-w + 0.75, top + 0.5, z + dz)], [0.13, 0.16], sides=8, color=(40, 38, 40), mat=PAINT)
        b.beam((w - 0.5, top, z + 5), (w - 0.5, top + 3.4, z + 5), 0.07, 0.07, up=(1, 0, 0), color=GALV, mat=METAL)
        b.box((w - 0.75, top + 3.4, z + 5), (0.5, 0.08, 0.16), color=(60, 60, 64), mat=PAINT)
        b.box((w - 0.78, top + 3.35, z + 5), (0.36, 0.02, 0.12), color=(255, 96, 62), mat=LAMP, light=4.0, prog=WITH_LAMPS)
    a, c = np.array([w - 0.4, 0, h - 2.2]), np.array([w + 3.6, 0, h - 1.4])
    s = np.array([-(c - a)[2], 0, (c - a)[0]])
    s = s / np.linalg.norm(s) * 0.85
    up_ = np.array([0, top + 0.05, 0])
    quad(b, [a + s + up_, c + s + up_, c - s + up_, a - s + up_], both=True, color=(120, 118, 114), mat=METAL)
    for o in (s, -s):
        for y in (0.55, 1.05):
            b.beam(tuple(a + o + up_ + [0, y, 0]), tuple(c + o + up_ + [0, y, 0]), 0.045, 0.045, **rail)
        for t in (0, 0.5, 1):
            q = a + (c - a) * t + o + up_
            b.beam(tuple(q), tuple(q + [0, 1.05, 0]), 0.045, 0.045, up=(1, 0, 0), **rail)
    return b


def arm(seed, reach):
    """Long balanced arm with a paddle wheel at either end; it turns about its middle."""
    b = MeshBuilder(f"arm{seed}")
    steel = dict(color=(198, 202, 206), mat=METAL)
    pts = [(x * reach, 0.28 * np.sin(x * np.pi * 1.1 + seed), 0.0) for x in np.linspace(-1, 1, 11)]
    b.tube(pts, [0.03 + 0.05 * (1 - abs(x)) for x in np.linspace(-1, 1, 11)], sides=6, **steel)
    b.lathe([(0.0, -0.16), (0.16, -0.12), (0.16, 0.12), (0.0, 0.16)], sides=10, **steel)
    for e in (0, -1):
        c = np.array(pts[e])
        for k in range(5):
            a = k * 2 * np.pi / 5
            d = np.array([np.cos(a), np.sin(a), 0])
            t = np.array([-np.sin(a), np.cos(a), 0])
            z = np.array([0, 0, 0.16])
            m = c + d * 0.62
            quad(b, [c + d * 0.12 - t * 0.03, m - t * 0.2 - z, c + d * 0.86, m + t * 0.2 + z], both=True, **steel)
    return b


def publish():
    from . import decks

    meshes = [dock(), arm(1, 2.3), arm(2, 1.8)]
    save_bundle(OUT / "models" / "parks.moving.bin", meshes)
    y = lambda navd: round(navd - NAVD, 2)
    d = DOCK
    a = np.radians(d["heading"])
    u, r = np.array([np.sin(a), np.cos(a)]), np.array([np.cos(a), -np.sin(a)])
    corner = lambda along_, across: [round(float(v), 1) for v in np.array([d["east"], d["north"]]) + u * along_ * d["length"] / 2 + r * across * d["width"] / 2]
    table = {
        "floating": [{"mesh": "dock", "at": [d["east"], d["north"]], "heading": round(float(a), 4)}],
        # In metres east and north; the deck lies this far above the water
        "dock": {"riverEdge": [corner(-1, -1), corner(1, -1)], "bankEdge": [corner(-1, 1), corner(1, 1)], "deck": d["deck"]},
        "hung": [
            {"mesh": "arm1", "at": [165.9, y(82.1), -404.3], "heading": 0.9, "period": 17},
            {"mesh": "arm2", "at": [165.4, y(79.6), -403.6], "heading": 2.3, "period": 11},
            {"mesh": "arm1", "at": [170.0, y(80.9), -400.0], "heading": 1.7, "period": 23},
            {"mesh": "arm2", "at": [169.3, y(78.4), -400.9], "heading": 0.2, "period": 9},
        ],
        "decks": decks.table(),
    }
    (OUT / "models" / "parks.moving.json").write_text(json.dumps(table, separators=(",", ":")) + "\n")


if __name__ == "__main__":
    publish()
