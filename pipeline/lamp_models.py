"""Lamp posts as models, one per kind of lamp in lights.py: public/data/light/posts.bin.

    python pipeline/lamp_models.py

A post stands at the origin and reaches out towards -Z. Heights and arms are those of KINDS, so that the light source sits
where the light map and the sprites expect it. Shapes follow photographs of Memphis streets: grey steel davits along the
arterials, wooden utility poles with a bracket in the neighbourhoods, dark green fluted posts with a hanging bell on Main
Street, a swan neck with a teardrop on Beale Street, acorn globes along Riverside Drive and in Harbor Town.
"""
import argparse
from pathlib import Path

import numpy as np

from common import OUT
from lights import K, KINDS, PUMPS
from mesh_format import ALWAYS, CONCRETE, GLASS, LAMP, LATTICE, MATTE, METAL, PAINT, WITH_LAMPS, WOOD, MeshBuilder, save_bundle

# Glowing glass is only as bright as it takes to look lit: the light that reaches the eye comes from the sprite of the lamp,
# which does not flicker when its glass is thinner than a pixel.
GREEN, BEALE, BLACK, STEEL, BRONZE, TIMBER, RED = (72, 98, 90), (100, 129, 124), (30, 31, 32), (148, 152, 154), (66, 58, 50), (108, 92, 76), (164, 34, 38)


def arc(a, b, lift, n=5):
    """An arm that leaves the post steeply and arrives level: points from a to b."""
    a, b = np.array(a, float), np.array(b, float)
    t = np.linspace(0, 1, n)[:, None]
    p = a + (b - a) * t
    p[:, 1] = a[1] + (b[1] - a[1]) * np.sin(t[:, 0] * np.pi / 2) + lift * np.sin(t[:, 0] * np.pi)
    return p


def head(b, at, length, width, thick, lum, tilt=0.0):
    """Flat LED head whose light window looks down."""
    x, y, z = at
    b.box((x, y + thick / 2 + 0.02, z), (width, thick, length), color=(120, 124, 127), mat=PAINT, skip=("-y",))
    b.flat([(x - width / 2, y + 0.02, z - length / 2), (x + width / 2, y + 0.02, z - length / 2), (x + width / 2, y + 0.02, z + length / 2), (x - width / 2, y + 0.02, z + length / 2)], [(0, 1, 2, 3)], color=(235, 232, 222), mat=LAMP, light=lum, prog=WITH_LAMPS)


def fluted(b, h, r, color, foot=0.75):
    """Cast post with a flared, stepped foot."""
    b.lathe([(r * 3.1, 0), (r * 3.1, 0.1), (r * 2.5, 0.18), (r * 2.2, foot * 0.55), (r * 1.5, foot * 0.8), (r * 1.7, foot * 0.9), (r * 1.25, foot)], sides=10, color=color, mat=PAINT)
    b.lathe([(r * 1.12, foot), (r * 0.8, h - 0.12), (r * 1.4, h - 0.08), (r * 1.4, h)], sides=8, smooth=False, color=color, mat=PAINT)


def build():
    out = []

    def model(name):
        b = MeshBuilder(name)
        out.append(b)
        k = KINDS[K[name.split("_")[0]]]
        return b, k["h"], k["arm"]

    for name, r0, r1, big in (("cobra", 0.085, 0.05, 0.62), ("arterial", 0.115, 0.055, 0.78), ("highway", 0.14, 0.06, 0.85)):
        b, h, a = model(name)
        b.lathe([(r0 * 1.9, 0), (r0 * 1.9, 0.12), (r0, 0.16), (r1, h - 0.75)], sides=8, color=STEEL, mat=METAL)
        b.tube(arc((0, h - 0.8, 0), (0, h + 0.09, -a + big * 0.4), 0.1), 0.032, sides=5, color=STEEL, mat=METAL)
        head(b, (0, h, -a), big, 0.3, 0.09, 0.8)
    # The usual lamp of the neighbourhoods hangs on the pole that carries the wires.
    b, h, a = model("cobra_wood")
    b.lathe([(0.155, 0), (0.115, h + 2.4), (0.0, h + 2.42)], sides=8, color=TIMBER, mat=WOOD)
    b.tube(arc((0, h - 0.35, -0.1), (0, h + 0.09, -a + 0.22), 0.05), 0.026, sides=5, color=STEEL, mat=METAL)
    b.beam((0, h - 0.05, -0.1), (0, h - 0.4, -0.13), 0.09, 0.03, color=STEEL, mat=METAL)
    head(b, (0, h, -a), 0.55, 0.27, 0.09, 0.8)
    # High mast: a tapered tube with a ring of floodlights. The tube goes on 16 m below its foot, because the lamps hang at
    # their measured height and some masts are that much taller than the model.
    for name, count in (("highmast", 8), ("yardmast", 6)):
        b, h, a = model(name)
        b.lathe([(0.36, -16), (0.34, 0), (0.13, h + 0.6), (0, h + 0.65)], sides=10, color=STEEL, mat=METAL)
        ring = [(np.sin(t) * 0.95, h + 0.18, np.cos(t) * 0.95) for t in np.linspace(0, 2 * np.pi, 13)]
        b.tube(ring, 0.05, sides=4, caps=False, color=STEEL, mat=METAL)
        for t in np.linspace(0, 2 * np.pi, count, endpoint=False):
            head(b, (np.sin(t) * 1.15, h, np.cos(t) * 1.15), 0.5, 0.5, 0.16, 1.2)
    # Post tops
    b, h, a = model("posttop")
    b.lathe([(0.11, 0), (0.085, h - 0.3), (0.13, h - 0.28), (0.13, h - 0.22)], sides=8, color=(172, 168, 158), mat=CONCRETE)
    b.lathe([(0.11, h - 0.22), (0.2, h + 0.12)], sides=6, smooth=False, color=(240, 232, 214), mat=LAMP, light=1.0)
    b.lathe([(0.24, h + 0.12), (0.16, h + 0.26), (0.03, h + 0.32), (0.0, h + 0.4)], sides=6, smooth=False, color=BLACK, mat=PAINT)
    b, h, a = model("acorn")
    fluted(b, h - 0.34, 0.075, GREEN)
    b.lathe([(0.1, h - 0.34), (0.17, h - 0.2), (0.205, h - 0.02), (0.18, h + 0.16)], sides=10, color=(246, 240, 226), mat=LAMP, light=0.9)
    b.lathe([(0.2, h + 0.15), (0.17, h + 0.22), (0.07, h + 0.31), (0.03, h + 0.34), (0.045, h + 0.38), (0, h + 0.44)], sides=10, color=GREEN, mat=PAINT)
    # St. Jude: slim red posts with a six-sided red lantern all over the grounds
    b, h, a = model("lantern")
    b.lathe([(0.1, 0), (0.1, 0.3), (0.055, 0.4), (0.045, h - 0.42), (0.1, h - 0.35), (0.155, h - 0.3)], sides=8, color=RED, mat=PAINT)
    b.lathe([(0.145, h - 0.3), (0.185, h + 0.16)], sides=6, smooth=False, color=(246, 236, 220), mat=LAMP, light=0.9)
    for t in np.linspace(0, 2 * np.pi, 6, endpoint=False):
        b.beam((np.cos(t) * 0.15, h - 0.3, np.sin(t) * 0.15), (np.cos(t) * 0.19, h + 0.17, np.sin(t) * 0.19), 0.025, 0.025, color=RED, mat=PAINT)
    b.lathe([(0.24, h + 0.16), (0.21, h + 0.25), (0.12, h + 0.32), (0.11, h + 0.4), (0.03, h + 0.43), (0.0, h + 0.52)], sides=6, smooth=False, color=RED, mat=PAINT)
    # Main Street: shepherd's crook with a hanging bell
    b, h, a = model("pendant")
    fluted(b, h + 0.3, 0.08, GREEN)
    crook = [(0, h + 0.05, -0.02), (0, h + 0.45, -0.1), (0, h + 0.66, -a * 0.45), (0, h + 0.6, -a * 0.85), (0, h + 0.36, -a)]
    b.tube(crook, 0.028, sides=5, color=GREEN, mat=PAINT)
    b.tube([(0, h - 0.25, -0.06), (0, h + 0.1, -a * 0.5), (0, h + 0.6, -a * 0.6)], 0.014, sides=4, color=GREEN, mat=PAINT)
    b.lathe([(0.21, h + 0.02), (0.19, h + 0.1), (0.1, h + 0.2), (0.05, h + 0.36)], center=(0, 0, -a), sides=10, color=GREEN, mat=PAINT)
    b.lathe([(0.0, h - 0.17), (0.1, h - 0.14), (0.16, h - 0.04), (0.17, h + 0.03)], center=(0, 0, -a), sides=10, color=(248, 240, 224), mat=LAMP, light=1.2)
    # Beale Street: a tall fluted post, swan neck and teardrop
    b, h, a = model("teardrop")
    fluted(b, h - 0.5, 0.115, BEALE, 1.05)
    neck = [(0, h - 0.7, -0.05), (0, h + 0.35, -0.12), (0, h + 0.95, -a * 0.4), (0, h + 0.95, -a * 0.75), (0, h + 0.5, -a)]
    b.tube(neck, 0.042, sides=6, color=BEALE, mat=PAINT)
    b.tube([(0, h - 0.9, -0.08), (0, h - 0.1, -a * 0.35), (0, h + 0.9, -a * 0.5)], 0.02, sides=4, color=BEALE, mat=PAINT)
    b.lathe([(0.27, h + 0.12), (0.25, h + 0.22), (0.12, h + 0.36), (0.06, h + 0.52)], center=(0, 0, -a), sides=10, color=BEALE, mat=PAINT)
    b.lathe([(0.0, h - 0.34), (0.09, h - 0.3), (0.2, h - 0.12), (0.24, h + 0.04), (0.23, h + 0.13)], center=(0, 0, -a), sides=10, color=(250, 226, 180), mat=LAMP, light=1.2)
    # Riverside Drive north of Beale Street: a tall green post with a teardrop on either side. Each of the two lamps that
    # stand for it brings the post and one arm.
    b, h, a = model("twin")
    fluted(b, h + 0.35, 0.12, GREEN, 1.1)
    b.lathe([(0.05, h + 0.35), (0.09, h + 0.45), (0.0, h + 0.62)], sides=8, color=GREEN, mat=PAINT)
    b.tube(arc((0, h + 0.02, -0.08), (0, h + 0.52, -a), 0.24, 6), 0.036, sides=6, color=GREEN, mat=PAINT)
    b.tube([(0, h - 0.5, -0.09), (0, h - 0.05, -a * 0.45), (0, h + 0.5, -a * 0.6)], 0.016, sides=4, color=GREEN, mat=PAINT)
    b.lathe([(0.25, h + 0.1), (0.23, h + 0.2), (0.11, h + 0.34), (0.05, h + 0.54)], center=(0, 0, -a), sides=10, color=GREEN, mat=PAINT)
    b.lathe([(0.0, h - 0.32), (0.09, h - 0.28), (0.19, h - 0.11), (0.22, h + 0.03), (0.21, h + 0.11)], center=(0, 0, -a), sides=10, color=(250, 240, 220), mat=LAMP, light=1.2)
    # Car parks: a square bronze post with two boxes
    b, h, a = model("shoebox")
    b.lathe([(0.24, 0), (0.24, 0.65)], sides=10, color=(150, 146, 138), mat=CONCRETE)
    b.lathe([(0.24, 0.65), (0, 0.66)], sides=10, color=(150, 146, 138), mat=CONCRETE)
    b.beam((0, 0.65, 0), (0, h + 0.2, 0), 0.13, 0.13, color=BRONZE, mat=PAINT)
    for s in (-1, 1):
        b.beam((0, h + 0.12, 0), (0, h + 0.12, s * (a - 0.2)), 0.06, 0.09, color=BRONZE, mat=PAINT)
        head(b, (0, h, s * a), 0.55, 0.42, 0.1, 0.9)
    b, h, a = model("wallpack")
    b.box((0, h + 0.1, -0.08), (0.38, 0.26, 0.2), color=BRONZE, mat=PAINT, skip=("-y",))
    b.flat([(-0.17, h - 0.03, -0.18), (0.17, h - 0.03, -0.18), (0.17, h - 0.03, 0.0), (-0.17, h - 0.03, 0.0)], [(0, 1, 2, 3)], color=(240, 240, 236), mat=LAMP, light=0.9)
    b, h, a = model("mast")
    b.lathe([(0.27, -10), (0.25, 0), (0.11, h + 0.4), (0, h + 0.45)], sides=8, color=(178, 180, 180), mat=METAL)
    b.beam((-1.5, h, -0.3), (1.5, h, -0.3), 0.1, 0.1, color=STEEL, mat=METAL)
    for x in (-1.3, -0.45, 0.45, 1.3):
        b.box((x, h + 0.02, -0.62), (0.6, 0.36, 0.34), color=(120, 124, 127), mat=PAINT, skip=("-z",))
        b.flat([(x - 0.27, h - 0.14, -0.8), (x + 0.27, h - 0.14, -0.8), (x + 0.27, h + 0.18, -0.8), (x - 0.27, h + 0.18, -0.8)], [(3, 2, 1, 0)], color=(238, 240, 240), mat=LAMP, light=1.4)
    # Ballpark: a lattice tower with a rack of floodlights. The stadium has the same rack on a mast of the upper stand.
    for name in ("tower", "stadium"):
        b, h, a = model(name)
        w0, w1 = 1.7, 0.95
        if name == "tower":
            low = -3.0  # stands on uneven ground among the seats
            legs = lambda y: [(s * (w0 + (w1 - w0) * y / h), y, t * (w0 + (w1 - w0) * y / h)) for s, t in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
            for i in range(4):
                b.beam(legs(low)[i], legs(h)[i], 0.2, 0.2, color=GREEN, mat=PAINT)
            levels = np.linspace(0, h, 11)
            for j, (y0, y1) in enumerate(zip(levels[:-1], levels[1:])):
                p, q = legs(y0), legs(y1)
                for i in range(4):
                    k = (i + 1) % 4
                    b.beam(p[i] if j % 2 else p[k], q[k] if j % 2 else q[i], 0.08, 0.08, color=GREEN, mat=PAINT)
                    b.beam(q[i], q[k], 0.08, 0.08, color=GREEN, mat=PAINT)
        else:
            for x in (-2.6, 2.6):
                b.lathe([(0.45, 0), (0.3, h + 3.4), (0, h + 3.45)], center=(x, 0, 0), sides=8, color=STEEL, mat=METAL)
        b.box((0, h + 1.2, -0.9), (9.6, 5.2, 0.18), color=(70, 78, 76), mat=LATTICE)
        for i in range(6):
            for j in range(4):
                x, y = -4.1 + i * 1.64, h - 0.7 + j * 1.25
                b.box((x, y, -1.2), (0.85, 0.72, 0.4), color=(150, 154, 152), mat=PAINT, skip=("-z",))
                b.flat([(x - 0.38, y - 0.32, -1.4), (x + 0.38, y - 0.32, -1.4), (x + 0.38, y + 0.32, -1.4), (x - 0.38, y + 0.32, -1.4)], [(3, 2, 1, 0)], color=(245, 246, 244), mat=GLASS)
    # A billboard is stored as two lamps back to back; each brings one face, 14.6 by 4.3 m, and half of the post.
    b, h, a = model("billboard")
    b.lathe([(0.5, 0), (0.5, h - 2.4)], sides=10, color=(96, 98, 100), mat=PAINT)
    b.box((0, h, -a + 0.2), (14.9, 4.6, 0.3), color=(58, 60, 62), mat=PAINT, skip=("+z",))
    b.beam((-7.2, h - 2.6, -a - 0.9), (7.2, h - 2.6, -a - 0.9), 0.5, 0.06, color=(96, 98, 100), mat=METAL)
    b.flat([(-7.3, h - 2.15, -a - 0.02), (7.3, h - 2.15, -a - 0.02), (7.3, h + 2.15, -a - 0.02), (-7.3, h + 2.15, -a - 0.02)], [(3, 2, 1, 0)], color=(206, 210, 208), mat=LAMP, light=0.11, prog=WITH_LAMPS)
    # Walks in the riverfront parks: a slim post with a flat round head; campuses: a globe
    b, h, a = model("path")
    b.lathe([(0.09, 0), (0.09, 0.05), (0.05, 0.06), (0.045, h + 0.1)], sides=6, color=(58, 60, 62), mat=PAINT)
    b.lathe([(0.045, h + 0.02), (0.3, h + 0.05), (0.3, h + 0.1), (0.0, h + 0.14)], sides=12, color=(58, 60, 62), mat=PAINT)
    b.lathe([(0.27, h + 0.045), (0.06, h + 0.02)], sides=12, color=(244, 238, 224), mat=LAMP, light=1.2)
    b, h, a = model("globe")
    b.lathe([(0.12, 0), (0.12, 0.1), (0.05, 0.16), (0.045, h - 0.2), (0.09, h - 0.17)], sides=8, color=BLACK, mat=PAINT)
    t = np.linspace(-1.35, np.pi / 2, 8)
    b.lathe([(0.2 * np.cos(v), h + 0.2 * np.sin(v)) for v in t], sides=10, color=(246, 243, 234), mat=LAMP, light=0.7)
    # White camera box of the police, hung on the post of a street lamp, with two blue lamps on top
    b, h, a = model("skycop")
    b.box((0, h - 0.33, -a), (0.3, 0.42, 0.5), color=(206, 208, 208), mat=PAINT)
    for y in (h - 0.2, h - 0.45):
        b.beam((0, y, -0.04), (0, y, -a + 0.2), 0.05, 0.05, color=(120, 124, 124), mat=METAL)
    b.lathe([(0.0, -0.15), (0.075, -0.11), (0.1, 0.0), (0.1, 0.06)], center=(0, h - 0.6, -a), sides=8, color=(30, 32, 36), mat=GLASS)
    for z in (-a - 0.13, -a + 0.13):
        b.lathe([(0.055, 0), (0.05, 0.09), (0.0, 0.11)], center=(0, h - 0.12, z), sides=6, color=(60, 90, 190), mat=GLASS)
    # Things that stand on certain evenings only. The tree that Main Street lights in November: height assumed.
    b = MeshBuilder("holiday_tree")
    out.append(b)
    b.lathe([(0.16, 0), (0.14, 1.2)], sides=8, color=(74, 58, 44), mat=WOOD)
    skirts = np.linspace(0.7, 8.7, 12)
    for i, y in enumerate(skirts[:-1]):
        r = 0.27 * (9.05 - y)
        b.lathe([(r * 0.55, y - 0.12), (r, y - 0.05), (r * 0.93, y + 0.12), (max(r - 0.62, 0.02), skirts[i + 1] + 0.12)], sides=14, smooth=False, color=(24 + 3 * (i % 2), 44 + 4 * (i % 3), 27), mat=MATTE)
    # The stage at Beale and Second on New Year's Eve (form invented): deck, roof on four towers, two screens, a mast.
    b = MeshBuilder("stage")
    out.append(b)
    dark = (24, 24, 26)
    b.box((0, 0.7, 2.5), (13, 1.4, 9), color=dark, mat=MATTE)
    for x in (-6.6, 6.6):
        for z in (-2.1, 7.1):
            b.box((x, 4.1, z), (0.42, 8.2, 0.42), color=(150, 152, 154), mat=LATTICE)
    b.box((0, 8.0, 2.5), (13.8, 0.5, 9.8), color=(38, 38, 42), mat=MATTE)
    b.beam((-6.6, 7.5, -2.1), (6.6, 7.5, -2.1), 0.42, 0.42, color=(150, 152, 154), mat=LATTICE)
    b.box((0, 4.2, 6.9), (12.6, 5.6, 0.1), color=(18, 18, 22), mat=MATTE)
    for x in (-9.3, 9.3):
        b.box((x, 4.6, -1.4), (4.6, 3.0, 0.3), color=dark, mat=PAINT, skip=("-z",))
        b.flat([(x - 2.2, 3.2, -1.56), (x + 2.2, 3.2, -1.56), (x + 2.2, 6.0, -1.56), (x - 2.2, 6.0, -1.56)], [(3, 2, 1, 0)], color=(196, 120, 220), mat=LAMP, light=0.35, prog=ALWAYS)
        b.box((x, 1.5, -1.3), (0.5, 3.0, 0.5), color=(150, 152, 154), mat=LATTICE)
    b.box((0, 9.6, -0.4), (0.4, 19.2, 0.4), color=(150, 152, 154), mat=LATTICE)
    b, h, a = model("canopy")
    b.box((0, h + 0.05, 0), (0.5, 0.08, 0.5), color=(225, 226, 226), mat=PAINT, skip=("-y",))
    b.flat([(-0.22, h, -0.22), (0.22, h, -0.22), (0.22, h, 0.22), (-0.22, h, 0.22)], [(0, 1, 2, 3)], color=(248, 248, 246), mat=LAMP, light=1.4)
    # Filling stations whose roof is in no map: every light brings its piece of one, with a post and a pump. Neighbours join.
    b, h, a = model("canopy_roof")
    u, v = PUMPS[0] / 2, PUMPS[1] / 2
    b.box((0, h + 0.55, 0), (2 * v, 0.9, 2 * u), color=(216, 216, 212), mat=PAINT, skip=("-y", "+y"))
    b.flat([(-v, h + 1.0, -u), (v, h + 1.0, -u), (v, h + 1.0, u), (-v, h + 1.0, u)], [(3, 2, 1, 0)], color=(116, 116, 112), mat=MATTE)
    b.flat([(-v, h + 0.1, -u), (v, h + 0.1, -u), (v, h + 0.1, u), (-v, h + 0.1, u)], [(0, 1, 2, 3)], color=(236, 238, 238), mat=LAMP, light=0.03)
    b.flat([(-0.22, h, -0.22), (0.22, h, -0.22), (0.22, h, 0.22), (-0.22, h, 0.22)], [(0, 1, 2, 3)], color=(248, 248, 246), mat=LAMP, light=1.4)
    b.box((0, h / 2 - 0.95, 1.9), (0.26, h + 2.1, 0.26), color=(206, 206, 202), mat=PAINT, skip=("-y", "+y"))
    b.box((0, -0.92, 0.4), (1.1, 2.2, 4.2), color=(168, 166, 160), mat=CONCRETE, skip=("-y",))
    b.box((0, 0.93, 0), (0.5, 1.5, 0.95), color=(196, 198, 200), mat=PAINT, skip=("-y",))
    b.box((0, 1.3, 0), (0.54, 0.44, 0.7), color=(30, 32, 38), mat=MATTE)
    return out


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("--out", default=str(OUT / "light"))
    o = a.parse_args()
    models = build()
    for m in models:
        print(f"{m.name:12s} {m.count:5d} corners {sum(len(i) for i in m.i):5d} triangles")
    f = Path(o.out) / "posts.bin"
    save_bundle(f, models)
    print(f.stat().st_size, "bytes")
