"""Fog machine, session 2: the fog sprites for the in-game spike (plan: docs/art/decor/fog_machine/plan.md).

Fog sprites are flat, see-through cards that always face the player (vanilla item displays, billboard centre), moved
and grown by the game's display interpolation. A display can't fade its texture by itself, so each puff comes in four
strengths (stage 0 = densest ... 3 = faintest) and a sprite fades by stepping through them. Two shapes (a, b) so a
cloud of them doesn't repeat.

Each texture is a soft blob: a radial falloff with a noisy (fractal) edge, white with a faint grey body so overlapping
puffs read as volume. 64 x 64.

Writes docs/art/decor/fog_machine/s2_spike/fx/fog_puff_<shape><stage>.png; tools/art/build_pack.py packs each as an
item model occultech:fog_puff_<shape><stage> (a flat two-sided quad).
Run from the repository root: python tools/art/decor/fog_s2.py
"""
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "docs/art/decor/fog_machine/s2_spike/fx"
SIZE = 64
STAGES = [120, 86, 56, 28]          # peak alpha per fade stage


def value_noise(size, cells, seed):
    rng = np.random.default_rng(seed)
    grid = rng.random((cells + 1, cells + 1))
    grid[-1, :] = grid[0, :]
    grid[:, -1] = grid[:, 0]
    t = np.linspace(0, cells, size, endpoint=False)
    i = t.astype(int)
    f = t - i
    f = f * f * (3 - 2 * f)
    a = grid[i][:, i]
    b = grid[i][:, i + 1]
    c = grid[i + 1][:, i]
    d = grid[i + 1][:, i + 1]
    fx, fy = f[None, :], f[:, None]
    return (a * (1 - fx) + b * fx) * (1 - fy) + (c * (1 - fx) + d * fx) * fy


def fbm(size, seed):
    return sum(value_noise(size, 2 ** k * 3, seed + k) / 2 ** k for k in range(4)) / 1.875


def puff(seed, squash):
    c = (np.arange(SIZE) + 0.5) / SIZE * 2 - 1
    X, Y = np.meshgrid(c, c)
    r = np.hypot(X, Y / squash)
    n = fbm(SIZE, seed)
    body = np.clip(1 - r / 0.92 + (n - 0.5) * 0.55, 0, 1) ** 1.7
    shade = 226 + 29 * fbm(SIZE, seed + 50)
    return body, shade


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for shape, (seed, squash) in {"a": (7, 0.85), "b": (23, 1.0)}.items():
        body, shade = puff(seed, squash)
        for stage, peak in enumerate(STAGES):
            img = np.zeros((SIZE, SIZE, 4), np.uint8)
            img[..., 0] = img[..., 1] = img[..., 2] = shade.astype(np.uint8)
            img[..., 3] = np.clip(body * peak, 0, 255).astype(np.uint8)
            Image.fromarray(img, "RGBA").save(OUT / f"fog_puff_{shape}{stage}.png")
    sheet = Image.new("RGBA", (8 * 72, 72), (40, 40, 48, 255))
    for i, p in enumerate(sorted(OUT.glob("fog_puff_*.png"))):
        sheet.alpha_composite(Image.open(p), (i * 72 + 4, 4))
    sheet.save(OUT.parent / "puffs_sheet.png")
    print("written", len(list(OUT.glob("fog_puff_*.png"))))


if __name__ == "__main__":
    main()
