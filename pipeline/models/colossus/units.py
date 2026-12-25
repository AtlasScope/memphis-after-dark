"""One good model for each machine that stands on these sites many times, and a plain one for the distance.

    python -m colossus.units        (from pipeline/models)

Models face north (-Z) at heading 0: what sites.json calls `along` is -z, `across` is x. The origin is on the ground.
Sizes are measured where sites.json says so; doors, louvres, fins and pipes are drawn from photographs of the same kinds
of machine and are not surveyed.
"""
import numpy as np

from .kit import (BLACK, C, CABINET, COIL, DARK, GALV, LOUVRE, PANEL, RIBBED, STEEL, TINTED, chiller_shell, cowl, ladder, pipe, quad, wheels)
from common import OUT
from mesh_format import CORRUGATED, PAINT, RUBBER, MeshBuilder, save_bundle

FANS = {}  # model -> [(x, y, z, radius, turns per second, blades)] for the rotors drawn by src/world/Colossus.ts
EXHAUST = {}  # model -> [(x, y, z, diameter, degrees C, metres per second)] for the shimmer

SKIRT = lambda y0, k=0.5, h=1.2: (lambda p: np.clip(k + (1 - k) * (p[:, 1] - y0) / h, 0, 1))


def bx(b, along, across, h, base=0.0, **kw):
    """Box given the way sites.json gives parts."""
    a0, a1 = along
    x0, x1 = across
    skip = kw.pop("skip", ("-y",))
    return b.box(((x0 + x1) / 2, (base + h) / 2, -(a0 + a1) / 2), (x1 - x0, h - base, a1 - a0), skip=skip, **kw)


# Batteries -----------------------------------------------------------------------

def cabinet(b, x0, x1, z0, z1, h=2.8, doors=(-1, 1), vents=None, count=6, fine=True):
    """One battery cabinet, long side along z. doors: which long sides show doors; vents: x of the dark roof vents.

    Doors, grilles and handles are drawn by the CABINET material, so that the plain version looks the same from afar."""
    white, foot = C["battery_white"], 0.18
    b.box(((x0 + x1) / 2, (h + foot) / 2, (z0 + z1) / 2), (x1 - x0, h - foot, z1 - z0), skip=("-y", "-x", "+x"), color=white, mat=PAINT, ao=SKIRT(0.1, 0.6))
    n = max(3, int(round((z1 - z0) / 1.1)))
    for s in (-1, 1):
        x = x1 if s > 0 else x0
        a, c = (z1, z0) if s > 0 else (z0, z1)
        kind = dict(mat=CABINET, uv=[(0, 0), (n * 1.1, 0), (n * 1.1, h - foot), (0, h - foot)]) if s in doors else dict(mat=PAINT)
        b.add([(x, foot, a), (x, foot, c), (x, h, c), (x, h, a)], [(s, 0, 0)] * 4, [(0, 1, 2), (0, 2, 3)], color=white, ao=[0.6, 0.6, 1, 1], **kind)
    if vents is not None:
        r = 0.3 if fine else 0.34
        for k in range(count):
            z = z0 + (z1 - z0) * (k + 0.5) / count
            turn = np.linspace(0, 2 * np.pi, 12 if fine else 5)[:-1][::-1] + 0.5
            b.flat([(vents + r * 0.8 * np.cos(t), h + 0.012, z + r * np.sin(t)) for t in turn], [tuple(range(len(turn)))], color=(40, 42, 44), mat=PAINT)
    if not fine:
        return
    # The foot reaches into the ground, for the pads are not quite level
    b.box(((x0 + x1) / 2, -0.15, (z0 + z1) / 2), (x1 - x0 - 0.12, 0.7, z1 - z0 - 0.12), skip=("-y", "+y"), color=DARK)
    for z, s in ((z0, -1), (z1, 1)):
        a, c = ((x1, z), (x0, z)) if s < 0 else ((x0, z), (x1, z))
        a, c = np.array(a, float), np.array(c, float)
        d = (c - a) / np.linalg.norm(c - a)
        quad(b, a + d * 0.18, c - d * 0.18, 0.5, 1.9, out=0.012, color=(206, 210, 210), mat=PAINT)
        quad(b, a + d * 0.3, c - d * 0.3, 2.1, 2.5, out=0.012, color=(120, 126, 128), mat=LOUVRE)


def transformer(b, along, across, h, color, fins=(104, 116, 126), fine=True):
    """Pad-mounted transformer: tank, radiator banks at both sides, cable box in front."""
    a0, a1 = along
    x0, x1 = across
    w = x1 - x0
    if not fine:
        return bx(b, along, across, h, color=color, mat=PAINT, ao=SKIRT(0, 0.6))
    bx(b, (a0 + 0.25, a1 - 0.5), (x0 + w * 0.2, x1 - w * 0.2), h * 0.92, 0.12, color=color, mat=PAINT, ao=SKIRT(0, 0.6))
    bx(b, (a0, a1), (x0, x1), 0.14, color=(150, 148, 142))
    for s in (0, 1):
        q0, q1 = (x0, x0 + w * 0.2) if s == 0 else (x1 - w * 0.2, x1)
        bx(b, (a0 + 0.4, a1 - 0.8), (q0, q1), h * 0.8, 0.4, color=fins, mat=COIL, ao=0.85)
    bx(b, (a1 - 0.55, a1 - 0.05), (x0 + w * 0.12, x1 - w * 0.12), h * 0.78, 0.14, color=color, mat=PAINT)
    for k in range(3):
        x = x0 + w * (0.34 + 0.16 * k)
        b.lathe([(0.09, 0), (0.12, 0.08), (0.07, 0.14), (0.11, 0.22), (0.05, 0.34)], center=(x, h * 0.92, -(a0 + a1) / 2), sides=6, color=(110, 74, 60), mat=PAINT)
    b.box(((x0 + x1) / 2, 1.5, -(a1 - 0.04)), (0.34, 0.24, 0.02), color=(214, 178, 44), mat=PAINT, skip=("+z",))
    return b


def battery_pair(b, fine):
    cabinet(b, -2.0, -0.02, -4.9, 4.9, doors=(-1,), vents=-0.55, fine=fine)
    cabinet(b, 0.02, 2.0, -4.9, 4.9, doors=(1,), vents=0.55, fine=fine)
    transformer(b, (5.6, 8.2), (-1.3, 1.3), 2.4, C["transformer_dark"], fine=fine)
    if fine:
        bx(b, (4.85, 5.7), (-0.35, 0.35), 0.45, 0.1, color=STEEL, mat=GALV)


def battery_dense(b, fine):
    cabinet(b, -2.5, -0.55, -4.65, 4.65, doors=(-1,), vents=-0.95, fine=fine)
    cabinet(b, 0.55, 2.5, -4.65, 4.65, doors=(1,), vents=0.95, fine=fine)
    for s in (1, -1):
        transformer(b, (5.3, 7.9) if s > 0 else (-7.9, -5.3), (-1.65, 1.65), 2.4, C["transformer_dark"], fine=fine)
    if fine:
        bx(b, (-4.4, 4.4), (-0.55, 0.55), 0.6, 0.1, color=DARK)


def battery_module_c2(b, fine):
    cabinet(b, -2.1, -0.45, -4.4, 4.4, doors=(-1,), vents=-1.05, count=8, fine=fine)
    cabinet(b, 0.45, 2.1, -4.4, 4.4, doors=(1,), vents=1.05, count=8, fine=fine)
    transformer(b, (6.4, 9.0), (-1.2, 1.2), 2.4, C["transformer_white"], fine=fine)
    if fine:
        for x in (-1.2, 1.2):
            pipe(b, [(x, 0.35, -4.35), (x, 0.35, -5.3), (x * 0.55, 0.35, -6.5)], 0.09, sides=5, color=DARK)


# Chillers ------------------------------------------------------------------------

def chiller_trailer(b, fine):
    """Air-cooled chiller on a flatbed. From the side: a pale fan deck on twelve pale V panels, dark coils in the gaps
    between them, an open frame with the compressors below."""
    frame, coil = (255, 255, 255), (50, 51, 46)
    L, W, y0, bays = 14.0, 2.4, 1.4, 12
    x, z0, pitch = W / 2, -6.5, 13.0 / bays
    y1, y2, y3 = y0 + 1.02, y0 + 2.30, y0 + 2.58  # foot of the V panels, underside and top of the fan deck
    if not fine:
        chiller_shell(b, L, W, y0, y3)
        b.box((0, 1.25, 0), (W, 0.3, L), color=DARK, mat=PAINT, skip=("+y",))
        b.box((0, 0.45, 4.2), (W * 0.94, 0.9, 2.4), color=(30, 30, 31), skip=("+y",))
        return
    # Trailer
    for s in (-0.55, 0.55):
        b.box((s, 1.02, 0), (0.18, 0.42, L), color=(36, 38, 40), mat=PAINT, skip=("+y",))
    b.box((0, 1.3, 0), (W, 0.16, L), color=(60, 58, 54), mat=PAINT)
    for s in (-1, 1):
        for k in range(10):
            z = -L / 2 + 0.7 + k * 1.4
            quad(b, (s * W / 2, z + 0.25 * s), (s * W / 2, z - 0.25 * s), 1.25, 1.33, out=0.01, color=(190, 36, 34) if k % 2 else (236, 236, 236), mat=PAINT)
    for z in (3.6, 4.9):
        wheels(b, z)
        b.box((0, 0.5, z), (2.0, 0.14, 0.14), color=BLACK)
    for s in (-0.7, 0.7):
        b.box((s, 0.5, -4.2), (0.14, 1.0, 0.14), color=(70, 72, 74), mat=PAINT)
        b.box((s, 0.03, -4.2), (0.32, 0.06, 0.32), color=(70, 72, 74), mat=PAINT)
    # Open frame: rails, posts, the shell of the evaporator and three compressors
    for s in (-1, 1):
        b.box((s * (x - 0.09), y0 + 0.1, 0), (0.16, 0.2, L - 0.1), color=frame, mat=TINTED, skip=("-y",))
        b.box((s * (x - 0.06), y1 - 0.06, 0), (0.1, 0.12, L - 0.1), color=frame, mat=TINTED)
        for k in range(7):
            b.box((s * (x - 0.06), y0 + 0.55, z0 + 13.0 / 6 * k), (0.09, 0.72, 0.09), color=frame, mat=TINTED, skip=("+y", "-y"))
    b.tube([(-0.5, y0 + 0.5, -5.6), (-0.5, y0 + 0.5, 5.2)], 0.32, sides=8, color=(58, 60, 60), mat=PAINT)
    for z in (-4.2, -0.6, 3.0):
        b.box((0.45, y0 + 0.5, z), (0.7, 0.66, 1.7), color=(84, 88, 88), mat=PAINT, skip=("-y",))
        b.tube([(0.45, y0 + 0.7, z + 0.9), (0.45, y0 + 0.7, z + 1.5), (0.1, y1 + 0.3, z + 1.7)], 0.09, sides=5, color=(34, 34, 35), mat=PAINT)
    # V panels at both sides, the coils behind them running across from one side to the other
    for k in range(bays):
        z, h = z0 + pitch * (k + 0.5), pitch * 0.47
        for s in (-1, 1):
            b.flat([(s * x * 0.985, y2, z + s * h), (s * x * 0.985, y1, z), (s * x * 0.985, y2, z - s * h)], [(0, 1, 2)], color=frame, mat=TINTED)
        for t in (-1, 1):
            q = [(-x * 0.97, y1, z + t * 0.02), (x * 0.97, y1, z + t * 0.02), (x * 0.97, y2, z + t * h), (-x * 0.97, y2, z + t * h)]
            b.flat(q, [(0, 1, 2, 3) if t > 0 else (3, 2, 1, 0)], color=coil, mat=COIL, ao=0.75)
    b.box((0, (y2 + y3) / 2, 0), (W, y3 - y2, L), color=frame, mat=TINTED)
    for k in range(bays):
        for s in (-1, 1):
            c = (s * 0.59, y3, z0 + pitch * (k + 0.5))
            b.lathe([(0.47, 0), (0.45, 0.12), (0.41, 0.03), (0.01, 0.03)], center=c, sides=8, color=(44, 46, 44), mat=PAINT)
    FANS["chiller_trailer"] = [(s * 0.59, y3 + 0.09, z0 + pitch * (k + 0.5), 0.40, 9.0, 5) for k in range(bays) for s in (-1, 1)]
    # Ends: control cabinet and water connections
    b.box((0, (y0 + y2) / 2, -L / 2 + 0.24), (W * 0.94, y2 - y0, 0.44), color=frame, mat=TINTED, skip=("-y", "+y"))
    for s in (-0.62, 0.1):
        quad(b, (s + 0.52, -L / 2 + 0.02), (s, -L / 2 + 0.02), y0 + 0.4, y0 + 2.0, out=0.015, color=(255, 255, 255), mat=TINTED)
        quad(b, (s + 0.40, -L / 2 + 0.02), (s + 0.12, -L / 2 + 0.02), y0 + 1.3, y0 + 1.6, out=0.03, color=(40, 44, 46), mat=PAINT)
    b.box((0, (y0 + y2) / 2, L / 2 - 0.24), (W * 0.94, y2 - y0, 0.44), color=frame, mat=TINTED, skip=("-y", "+y"))
    for s in (-0.5, 0.5):
        b.tube([(s, y0 + 0.5, L / 2 - 0.1), (s, y0 + 0.5, L / 2 + 0.3)], 0.14, sides=8, color=C["pipe_black"], mat=PAINT)


# Fans ----------------------------------------------------------------------------

def fan_small_dry(b, fine):
    """One cell of the small dry coolers: coil, silver casing and khaki cowl. Legs, pipes and walkways belong to the yard meshes.

    Sizes are read off the photograph of September 2026: ring 4.8 m across, its rim 16.5 m above the ground."""
    y0, y1, y2 = 12.4, 14.3, 16.5
    s, r, h = 2.45, 2.35, y2 - y1
    silver = (164, 169, 173)
    if not fine:
        b.box((0, (y0 + y1) / 2, 0), (2 * s, y1 - y0, 2 * s), skip=("-y",), color=(132, 137, 141), mat=PAINT, ao=0.9)
        b.lathe([(r * 0.96, 0), (r * 0.93, h * 0.55), (r * 1.03, h)], center=(0, y1, 0), sides=9, color=C["cowl_beige"], mat=PAINT)
        b.lathe([(r * 0.93, 0), (0.01, 0)], center=(0, y1 + h * 0.5, 0), sides=9, color=(40, 41, 40), ao=0.5)
        return
    b.box((0, y1 - 0.05, 0), (2 * s, 0.1, 2 * s), color=(134, 142, 150), mat=GALV, skip=("-y",))
    b.box((0, y1 - 0.72, 0), (2 * s - 0.03, 1.25, 2 * s - 0.03), color=silver, mat=GALV, skip=("+y", "-y"))
    b.box((0, y0 + 0.32, 0), (2 * s - 0.14, 0.5, 2 * s - 0.14), color=(46, 49, 48), mat=COIL, ao=0.7, skip=("+y",))
    b.box((0, y0 + 0.06, 0), (2 * s, 0.16, 2 * s), color=C["steel_painted_bluegrey"], mat=PAINT, skip=("+y", "-y"))
    for i in (-1, 1):
        for j in (-1, 1):
            b.box((i * (s - 0.05), y1 - 0.72, j * (s - 0.05)), (0.13, 1.25, 0.13), color=(120, 126, 130), mat=GALV, skip=("+y", "-y"))
    cowl(b, (0, y1, 0), r, h, sides=20, throat=0.90, flare=1.03)
    b.beam((-2.1, y1 + 1.32, 0), (2.1, y1 + 1.32, 0), 0.12, 0.16, color=(70, 72, 72), mat=PAINT)
    FANS["fan_small_dry"] = [(0, y1 + 1.1, 0, 2.02, 2.2, 6)]


def fan_large_dry(b, fine):
    """One cell of the large dry cooler: a flared, ribbed cowl 7.6 m across its rim on a casing of pale sheet and a dark coil."""
    y0, y1, y2 = 11.2, 14.4, 17.9
    s, r, h = 4.42, 3.57, y2 - y1
    fascia = (176, 181, 184)
    if not fine:
        b.box((0, y1 - 0.55, 0), (2 * s, 1.1, 2 * s), skip=("-y",), color=(146, 152, 157), mat=PAINT)
        b.box((0, (y0 + y1 - 1.1) / 2, 0), (2 * s - 0.2, y1 - 1.1 - y0, 2 * s - 0.2), skip=("-y", "+y"), color=(50, 54, 53), mat=PAINT, ao=0.8)
        b.lathe([(r, 0), (r * 0.88, h * 0.52), (r * 1.07, h)], center=(0, y1, 0), sides=12, color=C["cowl_beige"], mat=PAINT)
        b.lathe([(r * 0.88, 0), (0.01, 0)], center=(0, y1 + h * 0.5, 0), sides=12, color=(40, 41, 40), ao=0.5)
        return
    b.box((0, y1 - 0.05, 0), (2 * s, 0.1, 2 * s), color=(134, 142, 150), mat=GALV, skip=("-y",))
    b.box((0, y1 - 0.6, 0), (2 * s - 0.04, 1.02, 2 * s - 0.04), color=fascia, mat=PANEL, skip=("+y", "-y"))
    b.box((0, (y0 + y1 - 1.1) / 2 + 0.1, 0), (2 * s - 0.24, y1 - 1.3 - y0, 2 * s - 0.24), skip=("+y",), color=(50, 54, 53), mat=COIL, ao=0.75)
    b.box((0, y0 + 0.12, 0), (2 * s, 0.24, 2 * s), color=(112, 117, 120), mat=PAINT, skip=("+y", "-y"))
    for i in (-1, 0, 1):
        for j in (-1, 1):
            b.box((i * (s - 0.08), (y0 + y1) / 2 - 0.4, j * (s - 0.07)), (0.16, y1 - y0 - 0.8, 0.14), color=(112, 117, 120), mat=PAINT, skip=("+y", "-y"))
            b.box((j * (s - 0.07), (y0 + y1) / 2 - 0.4, i * (s - 0.08)), (0.14, y1 - y0 - 0.8, 0.16), color=(112, 117, 120), mat=PAINT, skip=("+y", "-y"))
    cowl(b, (0, y1, 0), r, h, sides=30, throat=0.88, flare=1.07, color=(196, 194, 174))
    for t in np.linspace(0, 2 * np.pi, 16, endpoint=False):
        p = [(np.cos(t) * r * k, y1 + v, np.sin(t) * r * k) for k, v in ((1.02, 0), (0.95, h * 0.35), (0.915, h * 0.6), (1.085, h))]
        for a, c in zip(p, p[1:]):
            b.beam(a, c, 0.07, 0.09, up=(-np.sin(t), 0, np.cos(t)), color=(178, 176, 158), mat=PAINT)
    b.beam((-3.1, y1 + 1.95, 0), (3.1, y1 + 1.95, 0), 0.16, 0.22, color=(70, 72, 72), mat=PAINT)
    FANS["fan_large_dry"] = [(0, y1 + 1.7, 0, 3.05, 1.6, 8)]


def fan_small_evap(b, fine):
    """One cell of the evaporative coolers at the first site: tall louvred box, water distribution, low fan stack."""
    s, y1, y2 = 2.0, 5.6, 7.0
    if not fine:
        b.box((0, y1 / 2, 0), (2 * s, y1, 2 * s), skip=("-y",), color=(128, 134, 136), mat=LOUVRE, ao=SKIRT(0, 0.5, 3))
        b.lathe([(1.72, 0), (1.72, y2 - y1)], center=(0, y1, 0), sides=8, color=(150, 156, 156), mat=PAINT)
        b.lathe([(1.72, 0), (0.01, 0)], center=(0, y2 - 0.3, 0), sides=8, color=(40, 41, 40), ao=0.5)
        return
    b.box((0, 4.75, 0), (2 * s, 1.7, 2 * s), color=(168, 174, 176), mat=RIBBED, skip=("-y",))
    b.box((0, 2.35, 0), (2 * s - 0.2, 3.1, 2 * s - 0.2), color=(60, 64, 66), mat=LOUVRE, skip=("+y", "-y"), ao=0.8)
    b.box((0, 0.4, 0), (2 * s, 0.8, 2 * s), color=(128, 134, 136), mat=PAINT, skip=("-y",), ao=0.7)
    for i in (-1, 1):
        for j in (-1, 1):
            b.box((i * (s - 0.08), 2.35, j * (s - 0.08)), (0.18, 3.2, 0.18), color=C["steel_galv"], mat=GALV, skip=("+y", "-y"))
    cowl(b, (0, y1, 0), 1.76, y2 - y1, sides=18, throat=0.93, flare=1.03, color=(170, 174, 172))
    b.tube([(-1.1, y1 + 0.5, 0), (1.1, y1 + 0.5, 0)], 0.09, sides=6, color=(70, 72, 72), mat=PAINT)
    FANS["fan_small_evap"] = [(0, y1 + 0.7, 0, 1.58, 2.4, 6)]


def tower_cell_large(b, fine):
    """One of the seven large cooling-tower cells: white casing, dark louvre band below, ribbed fibreglass cylinder."""
    hx, hz, y1, y2 = 7.25, 7.375, 9.4, 12.0
    white = C["wall_white_metal"]
    if not fine:
        b.box((0, 6.7, 0), (2 * hx, 5.4, 2 * hz), skip=("-y",), color=white, mat=RIBBED)
        b.box((0, 2.0, 0), (2 * hx - 0.4, 4.0, 2 * hz - 0.4), skip=("-y", "+y"), color=(44, 48, 50), mat=LOUVRE, ao=0.7)
        b.lathe([(6.1, 0), (5.6, 1.3), (6.15, y2 - y1)], center=(0, y1, 0), sides=18, color=(206, 208, 200), mat=CORRUGATED)
        b.lathe([(5.6, 0), (0.01, 0)], center=(0, y1 + 1.2, 0), sides=18, color=(44, 45, 44), ao=0.45)
        return
    b.box((0, 6.7, 0), (2 * hx, 5.4, 2 * hz), skip=("-y",), color=white, mat=RIBBED)
    b.box((0, 9.38, 0), (2 * hx + 0.12, 0.2, 2 * hz + 0.12), color=(188, 192, 192), mat=PAINT)
    b.box((0, 2.25, 0), (2 * hx - 0.5, 3.7, 2 * hz - 0.5), skip=("-y", "+y"), color=(44, 48, 50), mat=LOUVRE, ao=0.7)
    b.box((0, 0.0, 0), (2 * hx + 0.3, 1.2, 2 * hz + 0.3), color=(150, 148, 140), skip=("-y",))
    for i in np.linspace(-1, 1, 5):
        for j in (-1, 1):
            b.box((i * (hx - 0.1), 2.3, j * (hz - 0.1)), (0.2, 3.5, 0.2), color=(166, 172, 172), mat=PAINT, skip=("+y", "-y"))
            b.box((j * (hx - 0.1), 2.3, i * (hz - 0.1)), (0.2, 3.5, 0.2), color=(166, 172, 172), mat=PAINT, skip=("+y", "-y"))
    r = 6.0
    cowl(b, (0, y1 + 0.08, 0), r, y2 - y1 - 0.08, sides=40, throat=0.93, flare=1.04, color=(214, 215, 206))
    for t in np.linspace(0, 2 * np.pi, 24, endpoint=False):
        p = [(np.cos(t) * r * k, y1 + h, np.sin(t) * r * k) for k, h in ((1.02, 0.05), (0.98, 1.0), (0.955, 1.6), (1.055, 2.6))]
        for a, c in zip(p, p[1:]):
            b.beam(a, c, 0.10, 0.14, up=(-np.sin(t), 0, np.cos(t)), color=(200, 201, 192), mat=PAINT)
    # Motor outside the cylinder, drive shaft to the gear box under the hub
    b.tube([(6.7, y1 + 0.75, 0), (0.4, y1 + 0.75, 0)], 0.09, sides=6, color=(150, 156, 158), mat=PAINT)
    b.box((6.75, y1 + 0.75, 0), (0.95, 0.8, 0.8), color=(74, 92, 116), mat=PAINT)
    FANS["tower_cell_large"] = [(0, y1 + 1.25, 0, 5.4, 1.25, 7)]


# Turbines ------------------------------------------------------------------------

def stack(b, z, d, h, y0=0.0, sides=28, rings=3, lip=0.18, ports=True, platform=None, color=None, base_box=None):
    """Steel exhaust stack with weld rings, flared lip, sampling ports and an instrument box."""
    color, r = color or (172, 177, 178), d / 2
    b.lathe([(r, y0), (r, h - 0.45), (r + lip, h - 0.06), (r + lip, h)], center=(0, 0, z), sides=sides, color=color, mat=GALV)
    b.lathe([(r + lip, h), (r - 0.04, h)], center=(0, 0, z), sides=sides, color=color, mat=GALV)
    b.lathe([(r - 0.04, h), (r - 0.04, h - 2.2), (0.01, h - 2.2)], center=(0, 0, z), sides=sides, color=(46, 42, 39), ao=0.35)
    for k in range(rings):
        y = y0 + (h - y0) * (k + 1) / (rings + 1)
        b.lathe([(r + 0.0, -0.05), (r + 0.07, -0.05), (r + 0.07, 0.05), (r, 0.05)], center=(0, y, z), sides=sides, color=(150, 155, 157), mat=GALV)
    if ports:
        y = y0 + (h - y0) * 0.72
        for s in (-1, 1):
            b.tube([(s * r * 0.96, y, z), (s * (r + 0.42), y, z)], 0.09, sides=6, color=(120, 122, 122), mat=PAINT)
            b.tube([(s * (r + 0.36), y, z), (s * (r + 0.46), y, z)], 0.17, sides=8, color=(90, 92, 92), mat=PAINT)
        b.box((r * 0.78, y - 0.2, z - r * 0.72), (0.5, 0.62, 0.5), yaw=0.75, color=(168, 148, 110), mat=PAINT)
        b.tube([(r * 0.80, y - 0.5, z - r * 0.74), (r * 0.98, y0 + (h - y0) * 0.45, z - r * 0.42), (r * 0.82, y0 + 1.2, z - r * 0.7)], 0.035, sides=4, caps=False, color=BLACK)
    if platform:
        for py in platform:
            b.lathe([(r + 0.02, 0), (r + 1.0, 0), (r + 1.0, 0.1), (r + 0.02, 0.1)], center=(0, py, z), sides=16, color=STEEL, mat=GALV)
            for y in (0.55, 1.1):
                b.lathe([(r + 0.98, y - 0.03), (r + 0.98, y + 0.03)], center=(0, py, z), sides=16, color=C["stair_yellow"], mat=PAINT)
                b.lathe([(r + 0.95, y + 0.03), (r + 0.95, y - 0.03)], center=(0, py, z), sides=16, color=C["stair_yellow"], mat=PAINT)
            for t in np.linspace(0, 2 * np.pi, 10, endpoint=False):
                p = (np.cos(t) * (r + 0.97), py, z + np.sin(t) * (r + 0.97))
                b.beam(p, (p[0], py + 1.1, p[2]), 0.05, 0.05, up=(1, 0, 0.01), color=C["stair_yellow"], mat=PAINT)
        t = -2.3
        ladder(b, (np.cos(t) * (r + 0.16), -(z + np.sin(t) * (r + 0.16))), (np.cos(t), -np.sin(t)), y0 + 0.2, max(platform) + 0.3)


def casing(b, along, half, h0, h1, y0=0.0, bays=5, color=None):
    """Steel casing with stiffeners outside, its roof sloping from h0 at the first end to h1 at the second."""
    color = color or C["turbine_grey"]
    z0, z1 = -along[0], -along[1]
    v = [(-half, y0, z0), (half, y0, z0), (half, h0, z0), (-half, h0, z0), (-half, y0, z1), (half, y0, z1), (half, h1, z1), (-half, h1, z1)]
    b.flat(v, [(0, 1, 2, 3), (5, 4, 7, 6), (1, 5, 6, 2), (4, 0, 3, 7), (3, 2, 6, 7)], color=color, mat=PAINT, ao=SKIRT(y0, 0.6, 1.5))
    dark = tuple(int(c * 0.86) for c in color)
    for k in range(bays + 1):
        t = k / bays
        z, h = z0 + (z1 - z0) * t, h0 + (h1 - h0) * t
        for s in (-1, 1):
            b.box((s * (half + 0.06), (y0 + h) / 2, z), (0.14, h - y0, 0.13), color=dark, mat=PAINT, skip=("-y",))
        b.box((0, h + 0.05, z), (half * 2 + 0.24, 0.12, 0.13), color=dark, mat=PAINT)
    for y in (y0 + (h0 - y0) * 0.36, y0 + (h0 - y0) * 0.7):
        for s in (-1, 1):
            b.box((s * (half + 0.05), y, (z0 + z1) / 2), (0.1, 0.1, abs(z1 - z0)), color=dark, mat=PAINT)


def hood(b, along, half, y0, y1, color=None, face=1):
    """Air inlet house: louvred weather hoods on one side under a chamfered roof."""
    color = color or C["filter_bluegrey"]
    z0, z1 = -along[0], -along[1]
    c = 0.9
    ym = y0 + (y1 - y0) * 0.52
    v = [(-half, y0, z0), (half, y0, z0), (half, y1 - c, z0), (half - c, y1, z0), (-half + c, y1, z0), (-half, y1 - c, z0)]
    w = [(x, y, z1) for x, y, _ in v]
    n = len(v)
    b.flat(v, [tuple(range(n))], color=color, mat=PANEL)
    b.flat(w, [tuple(range(n))[::-1]], color=color, mat=PANEL)
    p = v + w
    for i in range(1, n):
        j = (i + 1) % n
        b.flat(p, [(i, i + n, j + n, j)], color=color, mat=PAINT if i in (2, 3, 4) else PANEL)
    zf, s = (z1, -1) if face > 0 else (z0, 1)
    for lo, hi in ((y0 + 0.35, ym - 0.1), (ym + 0.15, y1 - c * 0.7)):
        a, d = ((half - 0.25, zf), (-half + 0.25, zf)) if face > 0 else ((-half + 0.25, zf), (half - 0.25, zf))
        quad(b, a, d, lo, hi, out=0.02, color=(52, 58, 64), mat=LOUVRE, ao=0.6)
        q = [(-half + 0.1, hi, zf), (half - 0.1, hi, zf), (half - 0.1, hi - 0.55, zf + s * 0.75), (-half + 0.1, hi - 0.55, zf + s * 0.75)]
        b.flat(q, [(0, 1, 2, 3), (3, 2, 1, 0)], color=tuple(int(k * 0.94) for k in color), mat=PAINT)


def blower(b, x, z, r=0.85, w=1.0, yaw=0.0, color=(142, 146, 146)):
    """Centrifugal fan that blows cooling air into the exhaust: a snail shell on a frame, with its motor."""
    b.tube([(x - w / 2, r + 0.35, z), (x + w / 2, r + 0.35, z)], r, sides=14, color=color, mat=PAINT)
    b.box((x, r + 0.35 + r * 0.55, z - r * 0.62), (w, r * 0.9, r * 1.1), color=color, mat=PAINT)
    b.tube([(x + w / 2, r + 0.35, z), (x + w / 2 + 0.7, r + 0.35, z)], 0.3, sides=8, color=(60, 84, 110), mat=PAINT)
    b.box((x + 0.15, 0.2, z), (w + 1.2, 0.4, r * 1.7), color=DARK, skip=("-y",))


def trailer(b, along, half, h, y0=1.2, color=None, axles=3, ribs=0, end=None):
    """Box on a road trailer: enclosure, chassis, wheels at its far end."""
    color = color or C["tank_white"]
    a0, a1 = along
    bx(b, along, (-half, half), h, y0, color=color, mat=PANEL, skip=())
    bx(b, (a0 + 0.2, a1 - 0.2), (-0.62, 0.62), y0, y0 - 0.45, color=(40, 42, 44), mat=PAINT, skip=("+y",))
    L = a1 - a0
    for k in range(axles):
        wheels(b, -(a0 + L * 0.12 + k * 1.3), half=half * 0.94)
    for s in (-1, 1):
        for k in range(ribs + 1):
            z = -(a0 + 0.3 + (L - 0.6) * k / max(1, ribs))
            b.box((s * (half + 0.02), (y0 + h) / 2, z), (0.05, h - y0 - 0.1, 0.07), color=tuple(int(c * 0.8) for c in color), mat=PAINT)
        for k in range(2):
            z = -(a0 + L * (0.3 + 0.36 * k))
            a, c = ((s * half, z + 0.75), (s * half, z - 0.75)) if s > 0 else ((s * half, z - 0.75), (s * half, z + 0.75))
            quad(b, a, c, y0 + 0.5, h - 0.4, out=0.03, color=(72, 78, 82), mat=LOUVRE, ao=0.7)


def exhaust(name, z, h, d, celsius, speed):
    EXHAUST[name] = [(0.0, h, z, d, celsius, speed)]


def turbine_smt130_scr(b, fine):
    """16 MW trailer turbine as it stands at the first site: red-ended white trailer, filter house, catalyst, stack."""
    grey = C["turbine_grey"]
    exhaust("turbine_smt130_scr", -14.0, 10.7, 3.1, 480, 25)
    if not fine:
        b.lathe([(1.55, 0), (1.55, 10.2), (1.72, 10.7)], center=(0, 0, -14.0), sides=10, color=(172, 177, 178), mat=PAINT)
        b.lathe([(1.72, 0), (0.01, 0)], center=(0, 10.6, -14.0), sides=10, color=(48, 44, 41), ao=0.5)
        v = [(-2.6, 0, -5), (2.6, 0, -5), (2.6, 4.2, -5), (-2.6, 4.2, -5), (-2.6, 0, -12.6), (2.6, 0, -12.6), (2.6, 5.4, -12.6), (-2.6, 5.4, -12.6)]
        b.flat(v, [(0, 1, 2, 3), (5, 4, 7, 6), (1, 5, 6, 2), (4, 0, 3, 7), (3, 2, 6, 7)], color=grey, mat=PAINT)
        bx(b, (3.4, 6.6), (-2.4, 2.4), 8.3, color=C["filter_bluegrey"], mat=PAINT)
        bx(b, (-14.4, 3.4), (-1.6, 1.6), 4.0, 0.8, color=C["tank_white"], mat=PAINT, skip=())
        bx(b, (-15, -14.4), (-1.6, 1.6), 4.0, 0.8, color=C["accent_red"], mat=PAINT, skip=())
        bx(b, (-14, -7), (2.2, 4.6), 3.0, 0.5, color=C["control_green"], mat=PAINT, skip=())
        return
    stack(b, -14.0, 3.1, 10.7, rings=3, sides=30)
    b.box((0, 2.6, -12.35), (2.6, 4.4, 0.9), color=(150, 155, 157), mat=PAINT, skip=("+z", "-z"))
    for z in (-12.05, -12.4, -12.75):
        b.box((0, 2.6, z), (2.85, 4.65, 0.1), color=(120, 124, 126), mat=PAINT)
    casing(b, (5.0, 12.0), 2.6, 4.2, 5.4, y0=0.35, bays=5)
    bx(b, (4.9, 12.2), (-2.7, 2.7), 0.35, color=DARK)
    hood(b, (3.2, 6.6), 2.4, 4.0, 8.5, face=-1)
    b.box((0, 2.2, -4.0), (3.0, 3.8, 2.4), color=grey, mat=PAINT, skip=("-y",))
    trailer(b, (-14.4, 2.6), 1.6, 4.0, y0=1.25, axles=4, ribs=7)
    bx(b, (-15, -14.4), (-1.62, 1.62), 4.02, 1.2, color=C["accent_red"], mat=PAINT, skip=())
    quad(b, (-1.2, 15.0), (1.2, 15.0), 1.6, 3.7, out=0.02, color=(110, 26, 28), mat=LOUVRE)
    # Exhaust silencer and lube oil cooler on the roof of the trailer
    b.tube([(0, 4.75, 9.0), (0, 4.75, 5.4)], 0.62, sides=12, color=(182, 186, 186), mat=PAINT)
    bx(b, (-4.6, -1.2), (-1.3, 1.3), 4.9, 4.0, color=(150, 156, 158), mat=LOUVRE, skip=("-y",))
    for z in (1.9, 3.8):
        b.lathe([(0.7, 0), (0.7, 0.22), (0.62, 0.22), (0.6, 0.05), (0.01, 0.05)], center=(0, 4.9, z), sides=12, color=(60, 62, 62), mat=PAINT)
        FANS.setdefault("turbine_smt130_scr", []).append((0, 5.05, z, 0.6, 2.6, 5))
    trailer_c = C["control_green"]
    bx(b, (-14, -7), (2.2, 4.6), 3.3, 0.9, color=trailer_c, mat=PANEL, skip=())
    bx(b, (-13.8, -7.2), (2.7, 4.1), 0.9, 0.5, color=BLACK)
    for z in (12.4, 11.2):
        b.tube([(2.45, 0.42, z), (4.35, 0.42, z)], 0.42, sides=8, color=(26, 26, 27), mat=RUBBER)
    quad(b, (4.6, 9.6), (4.6, 8.6), 1.0, 3.0, out=0.02, color=(56, 98, 80), mat=PAINT)
    b.box((3.4, 3.55, 10.5), (1.6, 0.5, 1.4), color=(176, 180, 178), mat=PAINT)
    blower(b, 2.6, -15.2)
    blower(b, -2.2, -4.0, r=0.7, w=0.9)
    pipe(b, [(-2.0, 0.5, 14.0), (-2.0, 0.5, -2.0), (-3.0, 0.5, -3.0), (-3.0, 0.5, -11.0)], 0.12, sides=6, color=C["stair_yellow"])
    pipe(b, [(1.9, 0.35, 13.0), (1.9, 0.35, 2.0), (3.1, 0.35, 1.0), (3.1, 0.35, -9.0)], 0.10, sides=5, color=BLACK)
    for k in range(4):
        b.lathe([(0.12, 0), (0.12, 1.3), (0.05, 1.5)], center=(-3.4 - (k % 2) * 0.3, 0.1, -7.4 - k * 0.3), sides=6, color=(168, 44, 40), mat=PAINT)


def turbine_small(b, fine):
    """One of the smaller sets of the first year, after the aerial photograph of June 2025: a white trailer with its filter on
    the roof and a short stack, and a narrow skid beside it. Make and height are not known."""
    white, grey = C["tank_white"], (186, 189, 187)
    exhaust("turbine_small", -6.3, 7.2, 1.7, 480, 25)
    if not fine:
        bx(b, (-8, 5.0), (-1.4, 1.4), 3.9, 0.9, color=white, mat=PAINT, skip=())
        bx(b, (5.0, 7.6), (-1.1, 1.1), 7.2, color=grey, mat=PAINT)
        bx(b, (-7.4, -4.0), (-1.4, 1.4), 5.3, 3.9, color=C["filter_bluegrey"], mat=PAINT)
        bx(b, (-3.0, 4.0), (-2.7, -1.6), 2.3, color=grey, mat=PAINT)
        return
    trailer(b, (-8, 5.0), 1.4, 3.9, color=white, axles=3, ribs=6)
    # Square stack with an open top and a flange half way
    for s in (-1, 1):
        b.box((s * 0.95, 3.6, -6.3), (0.1, 7.2, 2.0), color=grey, mat=PANEL)
        b.box((0, 3.6, -6.3 + s * 0.95), (1.9, 7.2, 0.1), color=grey, mat=PANEL)
    for y in (4.1, 7.1):
        b.box((0, y, -6.3), (2.2, 0.12, 2.2), skip=("+y", "-y"), color=(140, 146, 148), mat=GALV)
    b.flat([(-0.9, 5.9, -5.4), (0.9, 5.9, -5.4), (0.9, 5.9, -7.2), (-0.9, 5.9, -7.2)], [(0, 1, 2, 3)], color=(44, 40, 38), ao=0.35)
    bx(b, (-7.4, -4.0), (-1.4, 1.4), 5.3, 3.9, color=C["filter_bluegrey"], mat=PAINT, skip=())
    for s in (-1, 1):
        a, c = ((s * 1.4, 7.2), (s * 1.4, 4.2)) if s > 0 else ((s * 1.4, 4.2), (s * 1.4, 7.2))
        quad(b, a, c, 4.1, 5.15, out=0.02, color=(52, 58, 64), mat=LOUVRE, ao=0.6)
    b.tube([(0, 4.15, 1.6), (0, 4.15, -3.6)], 0.34, sides=10, color=(182, 186, 186), mat=PAINT)
    bx(b, (-3.0, 0.4), (-2.7, -1.6), 2.3, 0.2, color=grey, mat=PANEL, skip=())
    bx(b, (1.2, 4.0), (-2.7, -1.6), 1.7, 0.2, color=(206, 208, 204), mat=PANEL, skip=())
    blower(b, -2.2, -5.2, r=0.5, w=0.7)
    pipe(b, [(1.7, 0.3, 7.6), (1.7, 0.3, -5.0)], 0.1, sides=5, color=C["stair_yellow"])


def turbine_tm2500(b, fine):
    """Two-trailer aeroderivative set, about 30 MW: generator trailer, turbine trailer, square exhaust, inlet filter."""
    grey = (176, 180, 180)
    exhaust("turbine_tm2500", -7.0, 8.0, 3.4, 480, 30)
    if not fine:
        bx(b, (-16.5, -3.5), (-1.6, 1.6), 4.2, 0.9, color=grey, mat=PAINT, skip=())
        bx(b, (-2.5, 12), (-1.6, 1.6), 4.3, 0.9, color=grey, mat=PAINT, skip=())
        bx(b, (5, 9), (-1.6, 1.6), 8.0, 4.3, color=(160, 166, 168), mat=PAINT)
        bx(b, (5.2, 8.8), (-1.4, 1.4), 8.02, 8.01, color=(46, 42, 40))
        bx(b, (12, 16), (-2.6, 2.6), 6.0, 0.9, color=C["filter_bluegrey"], mat=PAINT, skip=())
        return
    trailer(b, (-16.5, -3.5), 1.6, 4.2, color=grey, axles=4, ribs=6)
    trailer(b, (-2.5, 12), 1.6, 4.3, color=grey, axles=4, ribs=6)
    b.box((0, 2.6, 3.0), (1.6, 1.8, 1.3), color=DARK, mat=RIBBED)
    # Exhaust box, open top
    for s in (-1, 1):
        b.box((s * 1.55, 6.15, -7.0), (0.1, 3.7, 4.0), color=(164, 170, 172), mat=GALV)
        b.box((0, 6.15, -7.0 + s * 1.95), (3.1, 3.7, 0.1), color=(164, 170, 172), mat=GALV)
        for z in (-5.6, -7.0, -8.4):
            b.box((s * 1.64, 6.15, z), (0.1, 3.7, 0.12), color=(140, 146, 148), mat=GALV)
    b.box((0, 8.0, -7.0), (3.4, 0.14, 4.2), skip=("+y", "-y"), color=(150, 156, 158), mat=GALV)
    b.flat([(-1.5, 6.6, -5.1), (1.5, 6.6, -5.1), (1.5, 6.6, -8.9), (-1.5, 6.6, -8.9)], [(0, 1, 2, 3)], color=(44, 40, 38), ao=0.35)
    hood(b, (12.2, 16), 2.6, 1.3, 6.0, face=1)
    b.box((0, 0.7, -14.1), (3.6, 1.2, 3.0), color=DARK)
    blower(b, 2.6, -5.0, r=0.6)
    bx(b, (-12, -8), (2.4, 4.4), 3.0, 0.3, color=(206, 208, 204), mat=PANEL)
    pipe(b, [(-2.2, 0.4, 15), (-2.2, 0.4, -10)], 0.1, sides=5, color=C["stair_yellow"])


def turbine_mobilepac(b, fine):
    """Twin-engine type on trailers, about 29 MW."""
    grey = (180, 183, 181)
    exhaust("turbine_mobilepac", -0.25, 7.5, 3.0, 480, 30)
    if not fine:
        bx(b, (-13.5, 7.5), (-1.6, 1.6), 4.3, 0.9, color=grey, mat=PAINT, skip=())
        bx(b, (7.5, 13), (-2.4, 2.4), 6.5, 0.9, color=C["tank_white"], mat=PAINT, skip=())
        bx(b, (-1.5, 2.0), (-1.6, 1.6), 7.5, 4.3, color=(160, 166, 168), mat=PAINT)
        bx(b, (-1.3, 1.8), (-1.4, 1.4), 7.52, 7.51, color=(46, 42, 40))
        return
    trailer(b, (-13.5, -1.7), 1.6, 4.2, color=grey, axles=4, ribs=6)
    trailer(b, (-1.0, 7.5), 1.6, 4.4, color=grey, axles=3, ribs=4)
    for s in (-1, 1):
        b.box((s * 1.55, 5.95, -0.25), (0.1, 3.1, 3.5), color=(164, 170, 172), mat=GALV)
        b.box((0, 5.95, -0.25 + s * 1.7), (3.1, 3.1, 0.1), color=(164, 170, 172), mat=GALV)
    b.box((0, 7.48, -0.25), (3.4, 0.14, 3.7), skip=("+y", "-y"), color=(150, 156, 158), mat=GALV)
    b.flat([(-1.5, 6.2, 1.4), (1.5, 6.2, 1.4), (1.5, 6.2, -1.9), (-1.5, 6.2, -1.9)], [(0, 1, 2, 3)], color=(44, 40, 38), ao=0.35)
    hood(b, (7.7, 13), 2.4, 1.3, 6.5, color=C["tank_white"], face=1)
    b.box((0, 0.7, -10.3), (3.4, 1.2, 4.0), color=DARK)
    blower(b, 2.5, 2.5, r=0.6)
    pipe(b, [(-2.2, 0.4, 13), (-2.2, 0.4, -8)], 0.1, sides=5, color=C["stair_yellow"])


def turbine_tallstack(b, fine):
    """Mobile set with a round 16 m stack; the type is not confirmed."""
    exhaust("turbine_tallstack", -5.0, 16.0, 3.6, 480, 25)
    if not fine:
        b.lathe([(1.8, 0), (1.8, 15.4), (1.95, 16)], center=(0, 0, -5), sides=10, color=(172, 177, 178), mat=PAINT)
        b.lathe([(1.95, 0), (0.01, 0)], center=(0, 15.9, -5), sides=10, color=(48, 44, 41), ao=0.5)
        bx(b, (-11, 10.5), (-2.0, 2.0), 4.4, color=C["turbine_grey"], mat=PAINT)
        return
    stack(b, -5.0, 3.6, 16.0, rings=5, platform=(11.0,))
    casing(b, (-3, 3.0), 2.2, 3.6, 4.5, y0=0.3, bays=4)
    trailer(b, (-11, -3), 1.6, 4.2, color=(184, 187, 185), axles=3, ribs=4)
    casing(b, (7.0, 10.5), 2.2, 4.5, 4.5, y0=0.3, bays=2)
    hood(b, (-10.6, -7.6), 2.1, 4.2, 7.2, face=1)
    blower(b, 3.0, -8.0)


def turbine_pe6000(b, fine):
    """Permanent aeroderivative turbine, about 48 MW: 21 m stack, tall catalyst casing, inlet filter house on legs."""
    exhaust("turbine_pe6000", -22.0, 21.3, 3.05, 344, 23.8)
    grey, blue = (178, 181, 178), C["filter_bluegrey"]
    if not fine:
        b.lathe([(1.52, 0), (1.52, 21.3)], center=(0, 0, -22), sides=10, color=(172, 177, 178), mat=PAINT)
        b.lathe([(1.52, 0), (0.01, 0)], center=(0, 21.2, -22), sides=10, color=(48, 44, 41), ao=0.5)
        bx(b, (10, 19.6), (-4, 4), 11, color=grey, mat=PAINT)
        bx(b, (-6, 7), (-5, 5), 11, 4.8, color=blue, mat=PAINT, skip=())
        bx(b, (-10, 10), (-2.6, 2.6), 5, color=grey, mat=PAINT)
        bx(b, (-20, -13), (-2.5, 2.5), 5, color=C["transformer_dark"], mat=PAINT)
        return
    stack(b, -22.0, 3.05, 21.3, rings=6, platform=(14.6,), lip=0.06)
    casing(b, (11.4, 19.4), 4.0, 11.0, 11.0, y0=0.5, bays=6, color=grey)
    v = [(-4, 0.5, -11.4), (4, 0.5, -11.4), (4, 11, -11.4), (-4, 11, -11.4), (-1.9, 0.8, -7.4), (1.9, 0.8, -7.4), (1.9, 4.8, -7.4), (-1.9, 4.8, -7.4)]
    b.flat(v, [(1, 0, 3, 2), (4, 5, 6, 7), (5, 1, 2, 6), (0, 4, 7, 3), (7, 6, 2, 3)], color=grey, mat=PAINT)
    b.box((0, 4.6, -20.2), (2.6, 7.6, 1.6), color=grey, mat=PAINT)
    bx(b, (-10, 7.4), (-2.4, 2.4), 4.9, 0.4, color=(196, 198, 194), mat=PANEL)
    hood(b, (-6, 7), 5.0, 5.2, 11.0, color=blue, face=1)
    for z in (6, 0, -6.6):
        for x in (-4.8, 4.8):
            b.box((x, 2.6, z), (0.3, 5.2, 0.3), color=STEEL, mat=GALV)
    b.beam((-4.8, 0.4, 6), (-4.8, 5.0, 0), 0.12, 0.12, color=STEEL, mat=GALV)
    b.beam((4.8, 0.4, 6), (4.8, 5.0, 0), 0.12, 0.12, color=STEEL, mat=GALV)
    ladder(b, (5.15, -2.0), (1.0, 0.0), 0.2, 11.0)
    transformer(b, (-20, -13), (-2.5, 2.5), 5.0, C["transformer_dark"])
    b.box((0, 1.6, 11.6), (1.4, 0.7, 3.4), color=(140, 146, 148), mat=PAINT)
    bx(b, (-9, -4), (5.4, 8.0), 3.2, color=(206, 208, 204), mat=PANEL)
    for k in range(3):
        c = (4.2, 5.5, 10.0 - k * 2.4)
        b.box((4.2, 4.2, c[2]), (2.0, 2.4, 2.2), color=(120, 126, 126), mat=COIL)
        b.lathe([(0.85, 0), (0.85, 0.3), (0.75, 0.3), (0.74, 0.05), (0.01, 0.05)], center=(4.2, 5.4, c[2]), sides=12, color=(70, 74, 74), mat=PAINT)
        FANS.setdefault("turbine_pe6000", []).append((4.2, 5.6, c[2], 0.72, 2.2, 5))
    pipe(b, [(-5.6, 0.6, 10), (-5.6, 0.6, -10), (-4.6, 0.6, -12)], 0.16, sides=6, color=C["stair_yellow"])


def turbine_pgm130(b, fine):
    """Permanent 16 MW package: long low enclosure, catalyst casing, 15 m stack."""
    exhaust("turbine_pgm130", -20.0, 15.2, 2.74, 493, 21.5)
    grey = (186, 188, 184)
    if not fine:
        b.lathe([(1.37, 0), (1.37, 15.2)], center=(0, 0, -20), sides=10, color=(172, 177, 178), mat=PAINT)
        b.lathe([(1.37, 0), (0.01, 0)], center=(0, 15.1, -20), sides=10, color=(48, 44, 41), ao=0.5)
        bx(b, (7, 18.6), (-2.4, 2.4), 6, color=C["turbine_grey"], mat=PAINT)
        bx(b, (-20, 7), (-1.7, 1.7), 4.2, color=grey, mat=PAINT)
        bx(b, (-6, 1), (-2.2, 2.2), 7.4, 4.2, color=C["filter_bluegrey"], mat=PAINT)
        return
    stack(b, -20.0, 2.74, 15.2, rings=4, platform=(10.6,), lip=0.05)
    casing(b, (7.0, 17.0), 2.4, 5.4, 6.2, y0=0.4, bays=6)
    b.box((0, 3.0, -17.9), (2.2, 4.6, 1.8), color=C["turbine_grey"], mat=PAINT)
    bx(b, (-20, 6.4), (-1.7, 1.7), 4.2, 0.5, color=grey, mat=PANEL)
    bx(b, (-20, 6.6), (-1.9, 1.9), 0.5, color=DARK)
    for s in (-1, 1):
        for z in (14, 9.5, 5, 0.5):
            a, c = ((s * 1.7, z + 0.9), (s * 1.7, z - 0.9)) if s > 0 else ((s * 1.7, z - 0.9), (s * 1.7, z + 0.9))
            quad(b, a, c, 0.9, 3.6, out=0.025, color=(120, 126, 126), mat=LOUVRE, ao=0.8)
    hood(b, (-6, 1), 2.3, 4.6, 8.0, face=1)
    b.tube([(0, 4.9, 15), (0, 4.9, 8.6)], 0.62, sides=12, color=(182, 186, 186), mat=PAINT)
    blower(b, 2.7, -18.0)
    for z in (18.2, 16.2):
        b.lathe([(0.8, 0), (0.8, 0.25), (0.7, 0.25), (0.7, 0.05), (0.01, 0.05)], center=(0, 4.2, z), sides=12, color=(70, 74, 74), mat=PAINT)
        FANS.setdefault("turbine_pgm130", []).append((0, 4.4, z, 0.68, 2.4, 5))
    pipe(b, [(-2.6, 0.5, 19), (-2.6, 0.5, -7), (-3.0, 0.5, -9), (-3.0, 0.5, -16)], 0.12, sides=6, color=C["stair_yellow"])


def turbine_titan350(b, fine):
    """Permanent 38 MW package with the tallest stacks here, 24.4 m."""
    exhaust("turbine_titan350", -15.0, 24.4, 3.35, 467, 22.4)
    grey = (190, 192, 188)
    if not fine:
        b.lathe([(1.67, 0), (1.67, 24.4)], center=(0, 0, -15), sides=10, color=(172, 177, 178), mat=PAINT)
        b.lathe([(1.67, 0), (0.01, 0)], center=(0, 24.3, -15), sides=10, color=(48, 44, 41), ao=0.5)
        bx(b, (3, 13.4), (-3.2, 3.2), 8, color=C["turbine_grey"], mat=PAINT)
        bx(b, (-18, 3), (-2, 2), 5, color=grey, mat=PAINT)
        bx(b, (-9, -2), (-2.8, 2.8), 9, 5, color=C["filter_bluegrey"], mat=PAINT)
        return
    stack(b, -15.0, 3.35, 24.4, rings=7, platform=(13.5, 18.6), lip=0.05)
    casing(b, (4.0, 12.4), 3.2, 7.4, 8.2, y0=0.4, bays=6)
    b.box((0, 3.6, -13.0), (2.6, 5.6, 1.6), color=C["turbine_grey"], mat=PAINT)
    bx(b, (-18, 4.0), (-2, 2), 5, 0.5, color=grey, mat=PANEL)
    bx(b, (-18.2, 4.2), (-2.2, 2.2), 0.5, color=DARK)
    for s in (-1, 1):
        for z in (15, 11, 7, 3, -1):
            a, c = ((s * 2, z + 1), (s * 2, z - 1)) if s > 0 else ((s * 2, z - 1), (s * 2, z + 1))
            quad(b, a, c, 1.0, 4.3, out=0.025, color=(120, 126, 126), mat=LOUVRE, ao=0.8)
    hood(b, (-9, -2), 2.8, 5.4, 9.6, face=1)
    blower(b, 3.2, -13.0)
    for z in (16.6, 14.0):
        b.lathe([(1.0, 0), (1.0, 0.3), (0.88, 0.3), (0.88, 0.05), (0.01, 0.05)], center=(0, 5.0, z), sides=12, color=(70, 74, 74), mat=PAINT)
        FANS.setdefault("turbine_titan350", []).append((0, 5.22, z, 0.85, 2.0, 5))
    pipe(b, [(-3.0, 0.5, 17), (-3.0, 0.5, -3), (-3.8, 0.5, -5), (-3.8, 0.5, -12)], 0.14, sides=6, color=C["stair_yellow"])


# Transformers, spheres -------------------------------------------------------------

def transformer_large(b, fine):
    """Substation power transformer: tank, two radiator banks with fans, conservator, three high bushings."""
    grey = (128, 136, 138)
    if not fine:
        bx(b, (-2.6, 2.6), (-1.5, 1.5), 4.2, color=grey, mat=PAINT)
        for s in (-1, 1):
            bx(b, (-2.4, 2.4), (s * 2.0 - 0.45, s * 2.0 + 0.45), 3.8, 0.6, color=(112, 120, 124), mat=PAINT)
        b.tube([(-1.6, 5.0, 3.2), (1.6, 5.0, 3.2)], 0.45, sides=6, color=grey, mat=PAINT)
        for x in (-0.9, 0, 0.9):
            b.beam((x, 4.2, -0.6), (x * 1.5, 6.4, -1.3), 0.24, 0.24, color=(118, 84, 72), mat=PAINT)
        return
    b.box((0, 0.2, 0), (5.4, 0.4, 9.4), color=(168, 165, 156), skip=("-y",))
    b.box((0, 2.35, 0), (3.0, 3.8, 5.2), color=grey, mat=PAINT, ao=SKIRT(0.4, 0.6))
    b.box((0, 4.3, 0), (3.2, 0.14, 5.4), color=grey, mat=PAINT)
    for s in (-1, 1):
        for k in range(9):
            z = -2.2 + k * 0.55
            b.box((s * 2.05, 2.3, z), (0.9, 3.0, 0.16), color=(116, 124, 128), mat=PAINT)
        b.tube([(s * 2.05, 3.95, -2.4), (s * 2.05, 3.95, 2.4)], 0.13, sides=6, color=grey, mat=PAINT)
        for k in range(3):
            c = (s * 2.54, 2.3, -1.6 + k * 1.6)
            b.tube([c, (c[0] + s * 0.14, c[1], c[2])], 0.55, sides=12, color=(60, 62, 62), mat=PAINT)
        for k in range(7):
            z = -2.2 + k * 0.73
            b.box((s * 1.53, 2.35, z), (0.07, 3.7, 0.08), color=(112, 120, 122), mat=PAINT)
    b.tube([(-1.7, 5.2, 3.3), (1.7, 5.2, 3.3)], 0.5, sides=12, color=grey, mat=PAINT)
    for x in (-1.2, 1.2):
        b.box((x, 4.5, 3.2), (0.14, 1.4, 0.14), color=grey, mat=PAINT)
    for k, x in enumerate((-1.0, 0.0, 1.0)):
        a, e = np.array([x, 4.35, -0.8]), np.array([x * 1.7, 7.0, -1.7])
        n = 9
        pts = [a + (e - a) * t for t in np.linspace(0, 1, 2 * n)]
        b.tube(pts, [0.26 if i % 2 else 0.15 for i in range(2 * n)], sides=8, color=(120, 78, 64), mat=PAINT)
        b.tube([e, e + (e - a) * 0.08], 0.05, sides=5, color=STEEL, mat=GALV)
        q = np.array([x * 1.1, 4.35, 1.5])
        b.tube([q + np.array([0, h, 0]) for h in np.linspace(0, 1.0, 8)], [0.18 if i % 2 else 0.11 for i in range(8)], sides=7, color=(120, 78, 64), mat=PAINT)
    b.box((1.0, 1.7, -2.9), (1.1, 2.0, 0.5), color=(196, 198, 194), mat=PAINT)


def transformer_padmount(b, fine):
    transformer(b, (-3.75, 3.75), (-2.0, 2.0), 3.2, C["transformer_white"], fine=fine)
    if fine:
        b.tube([(-1.0, 3.7, 1.8), (1.0, 3.7, 1.8)], 0.36, sides=10, color=C["transformer_white"], mat=PAINT)


def radome(b, fine):
    """White sphere over a satellite dish, 4 m across on a ring base; scaled per instance."""
    r = 1.0
    prof = [(np.sin(t) * r, 1.12 - np.cos(t) * r) for t in np.linspace(0.62, np.pi, 14 if fine else 7)]
    prof[-1] = (0.001, 2.12)
    if fine:
        # Smooth shading: the sphere's own normals instead of one per band
        n, k = 28, len(prof)
        a = np.linspace(0, 2 * np.pi, n + 1)
        pos = np.concatenate([np.stack([p * np.cos(a), np.full(n + 1, y), p * np.sin(a)], 1) for p, y in prof])
        nrm = pos - np.array([0, 1.12, 0])
        tri = [t for i in range(k - 1) for j in range(n) for t in ((i * (n + 1) + j, (i + 1) * (n + 1) + j, (i + 1) * (n + 1) + j + 1), (i * (n + 1) + j, (i + 1) * (n + 1) + j + 1, i * (n + 1) + j + 1))]
        b.add(pos, nrm / np.linalg.norm(nrm, axis=1, keepdims=True), tri, color=C["radome_white"], mat=PAINT)
        for t in (1.05, 1.6, 2.2):
            b.lathe([(np.sin(t) * r * 1.004, 1.12 - np.cos(t) * r * 1.004 - 0.004), (np.sin(t) * r * 1.004, 1.12 - np.cos(t) * r * 1.004 + 0.004)], sides=28, color=(196, 198, 196), mat=PAINT)
        b.lathe([(0.70, 0), (0.70, 0.12), (0.62, 0.16), (0.58, 0.32)], sides=20, color=(176, 180, 180), mat=PAINT)
        b.box((0.66, 0.16, 0), (0.1, 0.3, 0.26), color=(120, 126, 128), mat=PAINT)
    else:
        b.lathe(prof, sides=12, color=C["radome_white"], mat=PAINT)
        b.lathe([(0.66, 0), (0.60, 0.33)], sides=8, color=(176, 180, 180), mat=PAINT)


def cylinder_tank(b, fine):
    """Horizontal pressure vessel on saddles, 12 m by 2.8 m."""
    r, L, n = 1.4, 12.0, 20 if fine else 8
    ends = [(r * np.cos(t), np.sin(t) * 0.7) for t in np.linspace(0, np.pi / 2, 5 if fine else 2)]
    pts = [(0, r + 0.6, -L / 2 + 0.7 - e) for _, e in ends[::-1]] + [(0, r + 0.6, L / 2 - 0.7 + e) for _, e in ends]
    rad = [max(k, 0.02) for k, _ in ends[::-1]] + [max(k, 0.02) for k, _ in ends]
    b.tube(pts, rad, sides=n, caps=False, color=C["tank_white"], mat=PAINT)
    for z in (-3.4, 3.4):
        b.box((0, 0.7, z), (2.2, 1.4, 0.4), color=(150, 148, 142), skip=("-y",))
    if fine:
        for z in (-2.0, 0.6):
            b.lathe([(0.28, 0), (0.28, 0.3), (0.36, 0.3), (0.36, 0.38), (0.01, 0.4)], center=(0, 2 * r + 0.55, z), sides=8, color=(200, 202, 198), mat=PAINT)
        pipe(b, [(0.5, 2 * r + 0.7, 2.0), (0.5, 2 * r + 1.2, 2.0), (1.9, 2 * r + 1.2, 2.0), (1.9, 0.4, 2.0), (1.9, 0.4, 5.6)], 0.08, sides=6, color=STEEL)


def water_tank(b, fine):
    """Bolted steel tank, 27 m across and nearly 19 m high, one of four beside the Allen power station."""
    r, h = 13.4, 15.6
    b.lathe([(r, 0), (r, h)], sides=48 if fine else 24, color=(176, 180, 180), mat=PANEL, ao=SKIRT(0.1, 0.6, 2.5))
    b.lathe([(r + 0.2, h - 0.2), (r + 0.2, h + 0.1), (0.6, h + 3.0), (0.02, h + 3.0)], sides=48 if fine else 24, smooth=False, color=(206, 208, 206), mat=PAINT)
    if not fine:
        return
    b.lathe([(0.5, 0), (0.5, 0.6), (0.8, 0.6), (0.8, 0.8), (0.02, 1.1)], center=(0, h + 3.0, 0), sides=10, color=(150, 96, 60), mat=PAINT)
    ladder(b, (r + 0.2, 0), (1, 0), 0, h)
    pipe(b, [(-r - 0.8, 0.4, 0), (-r - 0.8, h - 1.0, 0), (-r + 0.2, h - 1.0, 0)], 0.3, sides=8, color=STEEL)
    b.box((-r - 0.8, 0.3, 0), (1.6, 0.6, 1.6), color=(168, 166, 158), skip=("-y",))
    for y in (5.2, 10.4):
        b.lathe([(r, -0.07), (r + 0.1, -0.07), (r + 0.1, 0.07), (r, 0.07)], center=(0, y, 0), sides=48, color=(150, 154, 154), mat=GALV)


MODELS = {
    "battery_pair": (battery_pair, 200),
    "battery_dense": (battery_dense, 200),
    "battery_module_c2": (battery_module_c2, 190),
    "chiller_trailer": (chiller_trailer, 180),
    "fan_small_dry": (fan_small_dry, 320),
    "fan_large_dry": (fan_large_dry, 420),
    "fan_small_evap": (fan_small_evap, 340),
    "tower_cell_large": (tower_cell_large, 700),
    "turbine_smt130_scr": (turbine_smt130_scr, 420),
    "turbine_small": (turbine_small, 360),
    "turbine_tm2500": (turbine_tm2500, 380),
    "turbine_mobilepac": (turbine_mobilepac, 380),
    "turbine_tallstack": (turbine_tallstack, 500),
    "turbine_pe6000": (turbine_pe6000, 550),
    "turbine_pgm130": (turbine_pgm130, 450),
    "turbine_titan350": (turbine_titan350, 550),
    "transformer_large": (transformer_large, 380),
    "transformer_padmount": (transformer_padmount, 260),
    "radome": (radome, 500),
    "cylinder_tank": (cylinder_tank, 320),
    "water_tank": (water_tank, 420),
}


def build():
    out = []
    for name, (make, _) in MODELS.items():
        for fine in (True, False):
            b = MeshBuilder(name + ("" if fine else ".far"))
            make(b, fine)
            out.append(b)
    return out


if __name__ == "__main__":
    save_bundle(OUT / "models" / "colossus.units.bin", build())
