"""The helicopter of the hospital flights: a single-engined Airbus H130 (EC130), the type Hospital Wing has flown.

Sizes from the FAA tables and the maker's published drawings read by eye: rotor 10.69 m, body 10.68 m, height 3.34 m, a
shrouded tail rotor. The origin is on the ground below the mast, the nose points to -Z.
"""
import numpy as np

from mesh_format import GLASS, METAL

from . import parts as p
from .parts import BLADE, SKIN, Craft
from .skin import Tube, Wing

ROTOR, FAN_TAIL = p.SPIN, p.TAIL_SPIN
MAST = 3.05
OUTLINE = [(0.0, 0.03, 1.16, 1.08, 2.0), (0.04, 0.25, 1.38, 0.86, 2.1), (0.25, 0.56, 1.72, 0.66, 2.3), (0.7, 0.82, 2.12, 0.52, 2.5), (1.2, 0.95, 2.38, 0.46, 2.6), (1.8, 1.0, 2.5, 0.44, 2.7), (2.8, 1.0, 2.55, 0.44, 2.8), (3.6, 0.95, 2.5, 0.48, 2.7),
           (4.3, 0.74, 2.36, 0.72, 2.5), (4.9, 0.48, 2.24, 1.08, 2.3), (5.6, 0.3, 2.17, 1.45, 2.1), (7.0, 0.21, 2.12, 1.66, 2.0), (8.6, 0.16, 2.1, 1.78, 2.0), (9.6, 0.13, 2.12, 1.85, 2.0)]


def build(lod):
    fine = lod == "fine"
    b = Craft(f"ec30.{lod}")
    odd = Craft(f"ec30.{lod}.odd")
    t = Tube(OUTLINE, MAST)
    around, along = (18, 24) if fine else (8, 11) if lod == "mid" else (4, 7)
    S = np.unique(np.r_[2.8 * np.linspace(0.02, 1, along // 2) ** 1.6, np.linspace(2.8, 9.6, along - along // 2 + 1)])
    phi = np.linspace(0, np.pi, around + 1)
    sheet = t.sheet(np.repeat(S[:, None], len(phi), 1), phi)
    sheet.emit(b, uv=np.stack([np.repeat(S[:, None], len(phi), 1), 40 + sheet.C[..., 1]], -1), color=(240, 240, 240), mat=SKIN, part=1)
    end = sheet.P[-1]
    b.add(np.r_[end, [[0, 1.98, 9.62 - MAST]]], np.tile([0, 0, 1.0], (len(end) + 1, 1)), [(k, len(end), k + 1) for k in range(len(end) - 1)], color=(240, 240, 240), mat=SKIN, part=1)

    # The nose ends in a small ring; a last point closes it.
    nose = sheet.P[0]
    tip = np.array([0, float(nose[:, 1].mean()), float(nose[:, 2].min()) - 0.012])
    b.add(np.r_[nose, [tip]], np.tile([0, 0, -1.0], (len(nose) + 1, 1)), [(k, k + 1, len(nose)) for k in range(len(nose) - 1)], color=(240, 240, 240), mat=SKIN, part=1)

    # The fin around the shrouded tail rotor.
    fin = Wing([(1.0, 9.75, 10.2, 0, 0.16, 0), (1.45, 9.5, 10.45, 0, 0.18, 0), (2.4, 9.42, 10.55, 0, 0.18, 0), (3.1, 9.85, 10.62, 0, 0.14, 0), (3.34, 10.08, 10.66, 0, 0.12, 0)], MAST, camber=0.0, fin=True)
    for k in range(4):
        fin.sheet(k, k + 1, 0, 1, True, 2, 9 if fine else 5).emit(b, color=(240, 240, 240), mat=SKIN, part=2)
    if lod != "far":
        a = np.linspace(0, 2 * np.pi, 25 if fine else 13)
        r = 0.47
        x = 0.105
        ring = np.stack([np.full(len(a), x), 1.95 + r * np.cos(a), 10.0 - MAST + r * np.sin(a)], 1)
        n = len(ring)
        out = np.c_[np.ones(n), np.zeros((n, 2))]
        rim = np.stack([np.full(n, x), 1.95 + (r + 0.05) * np.cos(a), 10.0 - MAST + (r + 0.05) * np.sin(a)], 1)
        tri = [q for i in range(n - 1) for q in ((i, i + 1, n + i + 1), (i, n + i + 1, n + i))]
        b.add(np.r_[ring, rim], np.r_[out, out], tri if np.cross(ring[1] - ring[0], rim[1] - ring[0])[0] > 0 else [q[::-1] for q in tri], color=(120, 124, 130), mat=METAL)
        # The renderer draws the blades from the angle, so every slice of the disc has a middle of its own.
        hub = np.tile([x + 0.002, 1.95, 10.0 - MAST], (n - 1, 1))
        flat = np.r_[ring + [0.002, 0, 0], hub]
        face = [(n + i, i, i + 1) for i in range(n - 1)]
        if np.cross(flat[0] - flat[n], flat[1] - flat[n])[0] < 0:
            face = [q[::-1] for q in face]
        polar = np.r_[np.stack([np.full(n, 32.0), a / (2 * np.pi) * 32], 1), np.stack([np.zeros(n - 1), (a[1:] + a[:-1]) / (4 * np.pi) * 32], 1)]
        b.add(flat, np.tile([1.0, 0, 0], (len(flat), 1)), face, color=(26, 27, 30), mat=p.FAN, uv=polar)
        # Little wings on the boom.
        w = Wing([(0.1, 8.0, 8.55, 1.95, 0.12, 0), (1.32, 8.05, 8.5, 1.97, 0.1, 0)], MAST, camber=-0.01)
        for up in (True, False):
            w.sheet(0, 1, 0, 1, up, 2, 6 if fine else 4).emit(b, color=(240, 240, 240), mat=SKIN, part=2)

        # Glass from the nose to behind the front doors, larger than on any airliner.
        chart = lambda s, y: (-s, arc(np.pi / 2) - arc(t.height_to_angle(y, s) if y else 0.0))
        big = t.at(np.full(181, t.wide), np.linspace(0, np.pi, 181))
        run = np.r_[0, np.cumsum(np.linalg.norm(np.diff(big, axis=0), axis=1))]
        arc = lambda q: np.interp(q, np.linspace(0, np.pi, 181), run)
        import shapely
        panes = [[(0.2, 1.42), (0.62, 0), (1.55, 0), (1.62, 2.28), (1.05, 1.72), (0.42, 1.2)], [(0.5, 1.12), (1.12, 1.62), (1.7, 2.2), (2.3, 2.22), (2.3, 1.12), (1.2, 0.95)], [(2.42, 1.2), (2.42, 2.22), (3.3, 2.2), (3.45, 1.6), (3.3, 1.2)]]
        for q in panes:
            g = shapely.Polygon([chart(*c) for c in q])
            sheet.lay(b, g.buffer(-0.05).buffer(0.05, quad_segs=2) if fine else g, lift=0.012 if fine else 0.025, color=(24, 28, 32), mat=GLASS, light=0.004)

    # Engine deck, mast and rotor. Blades turn, so they live in the mesh that is not mirrored.
    if lod != "far":
        deck = Tube([(1.9, 0.12, 2.56, 2.42, 2.4), (2.2, 0.42, 2.82, 2.4, 2.6), (3.0, 0.52, 2.95, 2.3, 2.7), (3.9, 0.5, 2.9, 2.2, 2.6), (4.7, 0.36, 2.66, 2.1, 2.4), (5.2, 0.2, 2.44, 2.05, 2.2)], MAST)
        q = np.linspace(1.9, 5.2, 11 if fine else 6)
        h = np.linspace(0, np.pi / 2, 9 if fine else 5)
        deck.sheet(np.repeat(q[:, None], len(h), 1), h).emit(b, color=(240, 240, 240), mat=SKIN, part=2)
        p.spin(odd, [(0.17, -0.02), (0.15, 0.0), (0.14, 0.5)], (0, 2.52, 1.75), 10, color=(70, 66, 62), mat=p.BURNT)
        p.pipe(odd, (0, 2.8, 0), (0, 3.3, 0), 0.07, sides=8)
        odd.piece = ROTOR
        odd.lathe([(0.0, -0.1), (0.16, -0.08), (0.22, 0.0), (0.16, 0.12), (0.0, 0.16)], center=(0, 3.24, 0), sides=10, color=(60, 62, 66), mat=METAL)
        for k in range(3):
            a = 2 * np.pi * k / 3 + 0.35
            d, c = np.array([np.sin(a), 0, np.cos(a)]), np.array([np.cos(a), 0, -np.sin(a)])
            rs = np.array([0.2, 0.9, 1.0, 5.0, 5.345])
            wide = np.array([0.05, 0.08, 0.175, 0.175, 0.12])
            sag = -0.16 * (rs / 5.345) ** 2
            for way in (1, -1):
                P = np.concatenate([np.stack([np.array([0, 3.26 + s + way * 0.012, 0]) + d * r + c * w * e for e in (-1, 1)]) for r, w, s in zip(rs, wide, sag)])
                tri = [f for i in range(4) for f in ((2 * i, 2 * i + 1, 2 * i + 3), (2 * i, 2 * i + 3, 2 * i + 2))]
                if np.cross(P[1] - P[0], P[3] - P[0])[1] * way < 0:
                    tri = [f[::-1] for f in tri]
                odd.add(P, np.tile([0, float(way), 0], (10, 1)), tri, color=np.repeat(np.array([(44, 46, 50)] * 4 + [(214, 190, 60)], float), 2, 0), mat=BLADE)
        odd.piece = p.STILL
    # Skids.
    n = 8 if fine else 5
    b.tube([(1.02, 0.28, -1.95), (1.08, 0.12, -1.65), (1.08, 0.07, -1.35), (1.08, 0.07, 1.45)], 0.05, sides=n, color=(60, 62, 66), mat=METAL)
    for z in (-0.95, 0.85):
        b.tube([(0.35, 0.55, z), (0.82, 0.42, z), (1.08, 0.09, z)], 0.045, sides=n, caps=False, color=(60, 62, 66), mat=METAL)
    return [m for m in (b, odd) if m.count]
