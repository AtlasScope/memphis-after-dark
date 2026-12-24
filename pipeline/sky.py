"""Packs the naked-eye stars and the lunar albedo map for the night sky.

Inputs (public domain, NASA):
  heasarc_bsc5p.tdat.gz   Yale Bright Star Catalogue, 5th ed., as served by NASA HEASARC
  lroc_color_poles_1k.jpg NASA SVS CGI Moon Kit (LRO/LROC)
Output:
  public/data/sky/stars.bin   int16 x, y, z (equatorial, epoch 2026.9), int16 milli-magnitude, then uint8 colour index
  public/data/sky/moon.webp
"""
import gzip, math, sys
from pathlib import Path
import numpy as np
from PIL import Image

src, out = Path(sys.argv[1]), Path(sys.argv[2])
out.mkdir(parents=True, exist_ok=True)

lines = gzip.open(src / 'bsc5p.tdat.gz', 'rt', errors='replace').read().splitlines()
order = next(l for l in lines if l.startswith('line[1]')).split('=')[1].split()
idx = {n: i for i, n in enumerate(order)}
rows = []
for l in lines[lines.index('<DATA>') + 1:]:
    if l.startswith('<END>'):
        break
    f = l.split('|')
    try:
        ra, dec, v = float(f[idx['ra']]), float(f[idx['dec']]), float(f[idx['vmag']])
    except ValueError:
        continue
    bv = float(f[idx['bv_color']]) if f[idx['bv_color']].strip() else 0.6
    if v <= 6.4 and dec > -56:
        rows.append((ra, dec, v, bv))
a = np.array(sorted(rows, key=lambda r: r[2]))

# Precession from J2000 to 2026.9 (rigorous angles, IAU 1976).
T = 0.269
z1, z2, th = [math.radians(s / 3600) for s in (2306.2181 * T + 0.30188 * T * T, 2306.2181 * T + 1.09468 * T * T, 2004.3109 * T - 0.42665 * T * T)]
Rz = lambda t: np.array([[math.cos(t), math.sin(t), 0], [-math.sin(t), math.cos(t), 0], [0, 0, 1]])
Ry = lambda t: np.array([[math.cos(t), 0, -math.sin(t)], [0, 1, 0], [math.sin(t), 0, math.cos(t)]])
P = Rz(-z2) @ Ry(th) @ Rz(-z1)
r, d = np.radians(a[:, 0]), np.radians(a[:, 1])
v = np.stack([np.cos(d) * np.cos(r), np.cos(d) * np.sin(r), np.sin(d)], 1) @ P.T
pos = np.clip(np.round(v * 32767), -32767, 32767).astype('<i2')
mag = np.round(a[:, 2] * 1000).astype('<i2')
bv = np.clip(np.round((a[:, 3] + 0.4) / 2.4 * 255), 0, 255).astype('u1')
(out / 'stars.bin').write_bytes(np.concatenate([pos, mag[:, None]], 1).tobytes() + bv.tobytes())
print(len(a), 'stars,', (out / 'stars.bin').stat().st_size, 'bytes')
Image.open(src / 'moon1k.jpg').convert('L').resize((512, 256), Image.LANCZOS).save(out / 'moon.webp', quality=82)
print('moon', (out / 'moon.webp').stat().st_size, 'bytes')
