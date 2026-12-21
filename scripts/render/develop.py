"""Turn raw float renders into WebP files: bloom, film curve, card background."""
import json
import re
import sys
from pathlib import Path

import numpy as np
from PIL import Image

OUT = Path(__file__).parent / "images"
CARD = np.array([0x09, 0x0B, 0x0E]) / 255
EXPOSURE = 1.05


def load(path):
    w, h = map(int, re.search(r"-(\d+)x(\d+)\.f32$", path.name).groups())
    return np.fromfile(path, "<f4").reshape(h, w, 4)[::-1].astype(np.float64)


def blur(img, sigma):
    """Gaussian blur in the frequency domain. Padding keeps light from wrapping around."""
    h, w = img.shape[:2]
    pad = int(sigma * 4)
    fy, fx = np.fft.fftfreq(h + pad)[:, None], np.fft.rfftfreq(w + pad)[None]
    gain = np.exp(-2 * (np.pi * sigma) ** 2 * (fx**2 + fy**2))[..., None]
    size = (h + pad, w + pad)
    return np.fft.irfft2(np.fft.rfft2(img, size, axes=(0, 1)) * gain, size, axes=(0, 1))[:h, :w]


def film(x):
    """ACES fit, then sRGB."""
    x = np.maximum(x * EXPOSURE, 0)
    y = np.clip(x * (2.51 * x + 0.03) / (x * (2.43 * x + 0.59) + 0.14), 0, 1)
    return np.where(y < 0.0031308, y * 12.92, 1.055 * np.maximum(y, 1e-9) ** (1 / 2.4) - 0.055)


def develop(raw, scale=2):
    """Composite over the card color. Light that blooms past an edge is added on top."""
    rgb, a = raw[..., :3], raw[..., 3:]
    bright = np.maximum(rgb - 0.9, 0)
    halo = blur(bright, 2.2 * scale) * 0.10 + blur(bright, 7 * scale) * 0.12
    solid = film(rgb / np.maximum(a, 1e-4) + halo)
    glow = film(halo) * (1 - a)
    return np.clip(solid * a + CARD * (1 - a) + glow, 0, 1)


def to8(img):
    noise = np.random.default_rng(1).uniform(-0.5, 0.5, img.shape[:2])[..., None]
    return np.clip(img * 255 + noise * 0.9 + 0.5, 0, 255).astype(np.uint8)


def main(src, names):
    src = Path(src)
    OUT.mkdir(exist_ok=True)
    for meta in sorted(src.glob("*.json")):
        name = meta.stem
        if names and name not in names:
            continue
        info = json.loads(meta.read_text())
        raw = load(next(src.glob(f"{name}-[0-9]*x*.f32")))
        if name.startswith("cube"):
            a = np.clip(raw[..., 3:], 0, 1)
            img = np.dstack([film(raw[..., :3] / np.maximum(a, 1e-4)), a])
            Image.fromarray(np.clip(img * 255 + 0.5, 0, 255).astype(np.uint8)).save(OUT / f"{name}.webp", quality=88, method=6)
            continue
        still = develop(raw)
        scale = raw.shape[1] / info["width"]
        Image.fromarray(to8(still)).save(OUT / f"{name}.webp", quality=84, method=6)
        # Drop the marks of rack lights that something else hides.
        lit = lambda p: raw[int(p[1] * scale), int(p[0] * scale), :3].max() > 0.8
        info["marks"] = {k: p for k, p in info["marks"].items() if not k.startswith("led") or lit(p)}
        for clip in info["clips"]:
            frames = [develop(load(f)) for f in sorted(src.glob(f"{name}.{clip['name']}.*.f32"))]
            x, y, w, h = (round(v * scale) for v in clip["crop"])
            under = still[y : y + h, x : x + w]
            # Keep only what moved. Everything else stays transparent and shows the still picture.
            def moved(frame):
                change = blur(np.abs(frame - under), 2.5).max(axis=2, keepdims=True)
                grown = blur((change > 0.035).astype(float), 3.0)
                return np.clip(grown * 4, 0, 1)
            strip = np.concatenate([np.dstack([to8(f), (moved(f) * 255).astype(np.uint8)]) for f in frames], axis=1)
            Image.fromarray(strip).save(OUT / f"{name}.{clip['name']}.webp", quality=74, alpha_quality=60, method=6)
        (OUT / f"{name}.json").write_text(json.dumps(info, separators=(",", ":")) + "\n", newline="\n")
        print(name, sum(f.stat().st_size for f in OUT.glob(f"{name}.*webp")) // 1024, "KB")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2:])
