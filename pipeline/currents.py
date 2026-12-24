"""Surface patterns of a turbulent river, from a small two-dimensional flow simulation.

    python pipeline/currents.py

A periodic pseudo-spectral Navier-Stokes solver stirs a patch of water at large scales and carries a passive
"silt" field with it. The result tiles seamlessly and is written as one texture:
R silt, G smoothness of the surface (upwelling irons ripples out), B and A gentle tilt of the surface.
"""
import numpy as np
from PIL import Image

from common import OUT

N = 512
STEPS = 2600
DT = 0.0016


def main():
    rng = np.random.default_rng(1865)
    k = np.fft.fftfreq(N, 1 / N)
    kx, ky = np.meshgrid(k, k)
    k2 = kx**2 + ky**2
    inv = np.where(k2 > 0, 1 / np.maximum(k2, 1), 0)
    keep = (np.abs(kx) < N / 3) & (np.abs(ky) < N / 3)
    damp = np.exp(-DT * ((np.sqrt(k2) / (N / 3)) ** 8 * 900 + 0.35 * (k2 > 0)))
    band = (k2 > 5**2) & (k2 < 13**2)
    ring = np.exp(-(((np.sqrt(k2) - 9) / 3) ** 2))

    def noise():
        return np.fft.fft2(rng.standard_normal((N, N)))

    w = noise() * ring * 0.35  # vorticity
    silt = noise() * np.exp(-(((np.sqrt(k2) - 4) / 2) ** 2))
    fforce = noise() * band * 0.5
    to = lambda f: np.fft.ifft2(f).real
    for i in range(STEPS):
        u, v = to(1j * ky * w * inv), to(-1j * kx * w * inv)
        speed = max(1e-6, np.sqrt((u**2 + v**2).mean()))
        dt = min(DT, 0.3 / N * 2 * np.pi / (np.abs(u).max() + np.abs(v).max() + 1e-9))
        adv = lambda f: np.fft.fft2(u * to(1j * kx * f) + v * to(1j * ky * f)) * keep
        if i % 40 == 0:
            fforce = noise() * band
        gain = 4.0 / speed if speed < 1.2 else 0.4
        w = (w - dt * adv(w) + dt * fforce * gain * 0.9) * damp
        silt = (silt - dt * adv(silt)) * damp
        if i % 200 == 0:
            silt += noise() * np.exp(-(((np.sqrt(k2) - 4) / 2) ** 2)) * 0.10
    u, v = to(1j * ky * w * inv), to(-1j * kx * w * inv)
    # Pressure from the velocity gradients: low in eddies, high where streams collide and well up.
    ux, uy, vx, vy = (to(1j * a * np.fft.fft2(f)) for f in (u, v) for a in (kx, ky))
    p = to(np.fft.fft2(ux**2 + 2 * uy * vx + vy**2) * inv)
    soft = np.exp(-k2 / (2 * 40**2))
    p = to(np.fft.fft2(p) * soft)
    strain = to(np.fft.fft2(np.sqrt((ux - vy) ** 2 + (vx + uy) ** 2)) * np.exp(-k2 / (2 * 60**2)))

    def rank(a):
        r = np.empty(a.size)
        r[np.argsort(a, axis=None)] = np.linspace(0, 1, a.size)
        return r.reshape(a.shape)

    s = to(silt)
    s = (s - s.mean()) / s.std()
    smooth = rank(p) * 0.65 + (1 - rank(strain)) * 0.35
    px, py = to(1j * kx * np.fft.fft2(p)), to(1j * ky * np.fft.fft2(p))
    g = np.sqrt((px**2 + py**2).mean()) * 3
    img = np.stack([0.5 + s / 6, rank(smooth), 0.5 + px / g / 2, 0.5 + py / g / 2], -1)
    out = OUT / "water"
    out.mkdir(parents=True, exist_ok=True)
    im = Image.fromarray((np.clip(img, 0, 1) * 255 + 0.5).astype(np.uint8), "RGBA")
    im.save(out / "currents.webp", quality=82, exact=True, method=6)
    print("currents", (out / "currents.webp").stat().st_size)
    return img


if __name__ == "__main__":
    main()
