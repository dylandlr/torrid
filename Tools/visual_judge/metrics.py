"""Deterministic image metrics for the visual judge.

Pure numpy + Pillow. Nothing here calls a model. These run first and can veto a VLM
verdict, and they are the only layer whose numbers are reproducible to the bit.

All images are float32 RGB in [0, 1], shape (H, W, 3).
"""
from __future__ import annotations

import numpy as np
from PIL import Image

NORM_WIDTH = 1280  # sharpness and flatness are measured at a fixed width so resolution does not skew them


def load(path, max_width: int | None = None) -> np.ndarray:
    im = Image.open(path).convert("RGB")
    if max_width and im.width > max_width:
        im = im.resize((max_width, round(im.height * max_width / im.width)), Image.LANCZOS)
    return np.asarray(im, dtype=np.float32) / 255.0


def to_pil(a: np.ndarray) -> Image.Image:
    return Image.fromarray((np.clip(a, 0, 1) * 255.0 + 0.5).astype(np.uint8))


def luma(a: np.ndarray) -> np.ndarray:
    return a[..., 0] * 0.2126 + a[..., 1] * 0.7152 + a[..., 2] * 0.0722


def resize_to_width(a: np.ndarray, width: int = NORM_WIDTH) -> np.ndarray:
    if a.shape[1] == width:
        return a
    im = to_pil(a)
    return np.asarray(im.resize((width, max(1, round(a.shape[0] * width / a.shape[1]))), Image.LANCZOS),
                      dtype=np.float32) / 255.0


def box_filter(x: np.ndarray, k: int) -> np.ndarray:
    """Mean over k x k windows ('valid'), via cumulative sums."""
    c = np.cumsum(np.cumsum(np.pad(x, ((1, 0), (1, 0))), axis=0), axis=1)
    s = c[k:, k:] - c[:-k, k:] - c[k:, :-k] + c[:-k, :-k]
    return s / float(k * k)


# ---------------------------------------------------------------- single-image metrics

def sharpness(a: np.ndarray) -> float:
    """Variance of the Laplacian of luma at NORM_WIDTH, x1e4. Higher is sharper."""
    y = luma(resize_to_width(a))
    lap = -4 * y[1:-1, 1:-1] + y[:-2, 1:-1] + y[2:, 1:-1] + y[1:-1, :-2] + y[1:-1, 2:]
    return float(lap.var() * 1e4)


def exposure(a: np.ndarray) -> dict:
    y = luma(a)
    return {
        "mean_luma": float(y.mean()),
        "p01": float(np.percentile(y, 1)),
        "p99": float(np.percentile(y, 99)),
        "clipped_black": float((y < 0.02).mean()),
        "clipped_white": float((y > 0.98).mean()),
        "contrast": float(np.percentile(y, 99) - np.percentile(y, 1)),
    }


def flat_fraction(a: np.ndarray, tile: int = 24, thresh: float = 0.004) -> float:
    """Fraction of tiles with almost no luma variation: empty, untextured or smeared surface."""
    y = luma(resize_to_width(a))
    h, w = (y.shape[0] // tile) * tile, (y.shape[1] // tile) * tile
    t = y[:h, :w].reshape(h // tile, tile, w // tile, tile).swapaxes(1, 2)
    return float((t.std(axis=(2, 3)) < thresh).mean())


def magenta_fraction(a: np.ndarray) -> float:
    """Unreal's missing-texture / shader-compiling fallback is saturated magenta-ish."""
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    return float(((r > 0.65) & (b > 0.65) & (g < 0.35) & (np.abs(r - b) < 0.3)).mean())


def checker_fraction(a: np.ndarray, sizes=(4, 8, 12, 16, 24, 32, 40)) -> float:
    """Fraction of 128px tiles that look like a default-grid checkerboard (WorldGridMaterial-style).

    A checker of square size s has strong negative correlation at lag (s, 0), strong
    positive at (s, s), and its luma is two-level. Natural textures rarely have all three.
    """
    y = luma(resize_to_width(a))
    T = 128
    h, w = (y.shape[0] // T) * T, (y.shape[1] // T) * T
    hits, total = 0, 0
    for i in range(0, h, T):
        for j in range(0, w, T):
            t = y[i:i + T, j:j + T]
            total += 1
            if t.std() < 0.03:
                continue
            tc = t - t.mean()
            denom = float((tc * tc).mean()) + 1e-9
            best = False
            for s in sizes:
                cx = float((tc[:, :-s] * tc[:, s:]).mean()) / denom
                cd = float((tc[:-s, :-s] * tc[s:, s:]).mean()) / denom
                if cx < -0.6 and cd > 0.6:
                    best = True
                    break
            hits += best
    return hits / max(total, 1)


def tile_stats(a: np.ndarray, tile: int = 24):
    y = luma(resize_to_width(a))
    h, w = (y.shape[0] // tile) * tile, (y.shape[1] // tile) * tile
    t = y[:h, :w].reshape(h // tile, tile, w // tile, tile).swapaxes(1, 2)
    return y[:h, :w], t


def void_fraction(a: np.ndarray, tile: int = 24) -> float:
    """Fraction of tiles that are pure black and featureless: a hole in the geometry or a failed render target."""
    _, t = tile_stats(a, tile)
    return float(((t.mean(axis=(2, 3)) < 0.015) & (t.std(axis=(2, 3)) < 0.004)).mean())


def noise_fraction(a: np.ndarray, tile: int = 24) -> float:
    """Fraction of tiles whose high-frequency energy is >6x the image median AND high in absolute terms:
    banding/noise/z-fight patches. Busy natural texture is common, so this is a screen, not a verdict."""
    y, _ = tile_stats(a, tile)
    lap = -4 * y[1:-1, 1:-1] + y[:-2, 1:-1] + y[2:, 1:-1] + y[1:-1, :-2] + y[1:-1, 2:]
    h, w = (lap.shape[0] // tile) * tile, (lap.shape[1] // tile) * tile
    e = (lap[:h, :w].reshape(h // tile, tile, w // tile, tile).swapaxes(1, 2) ** 2).mean(axis=(2, 3))
    med = float(np.median(e)) + 1e-6
    return float(((e > 6 * med) & (e > 4e-3)).mean())


def single_image_report(a: np.ndarray) -> dict:
    return {
        "size": [int(a.shape[1]), int(a.shape[0])],
        "sharpness": sharpness(a),
        "flat_fraction": flat_fraction(a),
        "magenta_fraction": magenta_fraction(a),
        "checker_fraction": checker_fraction(a),
        "void_fraction": void_fraction(a),
        "noise_fraction": noise_fraction(a),
        **exposure(a),
    }


# ---------------------------------------------------------------- pair metrics

def _match(a: np.ndarray, b: np.ndarray, width: int = 640):
    a, b = resize_to_width(a, width), resize_to_width(b, width)
    h = min(a.shape[0], b.shape[0])
    return a[:h], b[:h]


def ssim(a: np.ndarray, b: np.ndarray, win: int = 8) -> float:
    a, b = _match(a, b)
    x, y = luma(a), luma(b)
    c1, c2 = 0.01 ** 2, 0.03 ** 2
    mx, my = box_filter(x, win), box_filter(y, win)
    sxx = box_filter(x * x, win) - mx * mx
    syy = box_filter(y * y, win) - my * my
    sxy = box_filter(x * y, win) - mx * my
    s = ((2 * mx * my + c1) * (2 * sxy + c2)) / ((mx * mx + my * my + c1) * (sxx + syy + c2))
    return float(s.mean())


def mean_abs_delta(a: np.ndarray, b: np.ndarray) -> float:
    """Mean RGB difference on the 0-255 scale. The project's editor-vs-package gate is < 4."""
    a, b = _match(a, b)
    return float(np.abs(a - b).mean() * 255.0)


def srgb_to_lab(a: np.ndarray) -> np.ndarray:
    lin = np.where(a <= 0.04045, a / 12.92, ((a + 0.055) / 1.055) ** 2.4)
    m = np.array([[0.4124, 0.3576, 0.1805], [0.2126, 0.7152, 0.0722], [0.0193, 0.1192, 0.9505]], dtype=np.float32)
    xyz = lin @ m.T / np.array([0.95047, 1.0, 1.08883], dtype=np.float32)
    f = np.where(xyz > 0.008856, np.cbrt(xyz), 7.787 * xyz + 16 / 116)
    return np.stack([116 * f[..., 1] - 16, 500 * (f[..., 0] - f[..., 1]), 200 * (f[..., 1] - f[..., 2])], axis=-1)


def delta_e(a: np.ndarray, b: np.ndarray) -> float:
    a, b = _match(a, b)
    return float(np.linalg.norm(srgb_to_lab(a) - srgb_to_lab(b), axis=-1).mean())


def block_diff(a: np.ndarray, b: np.ndarray, grid=(6, 8)) -> np.ndarray:
    """Per-block mean abs diff (0-255) on a grid of (rows, cols): where two captures disagree."""
    a, b = _match(a, b)
    d = np.abs(a - b).mean(axis=2) * 255.0
    gh, gw = grid
    h, w = (d.shape[0] // gh) * gh, (d.shape[1] // gw) * gw
    return d[:h, :w].reshape(gh, h // gh, gw, w // gw).mean(axis=(1, 3))


def edge_map(a: np.ndarray, width: int = 320) -> np.ndarray:
    y = luma(resize_to_width(a, width))
    gx = np.abs(y[:, 2:] - y[:, :-2])[1:-1]
    gy = np.abs(y[2:, :] - y[:-2, :])[:, 1:-1]
    return gx + gy


def shift_estimate(a: np.ndarray, b: np.ndarray, width: int = 320):
    """Global translation (dx, dy) in px of b relative to a at `width`, via phase correlation, plus peak sharpness.

    A matched-camera pair should give (0, 0). A large shift or a weak peak means the cameras did not match,
    and every pixel metric below is then measuring the camera, not the asset.
    """
    ea, eb = edge_map(a, width), edge_map(b, width)
    h = min(ea.shape[0], eb.shape[0])
    ea, eb = ea[:h], eb[:h]
    ea = (ea - ea.mean()) * np.hanning(ea.shape[0])[:, None] * np.hanning(ea.shape[1])[None, :]
    eb = (eb - eb.mean()) * np.hanning(eb.shape[0])[:, None] * np.hanning(eb.shape[1])[None, :]
    F = np.fft.fft2(ea) * np.conj(np.fft.fft2(eb))
    F /= np.abs(F) + 1e-9
    r = np.fft.ifft2(F).real
    iy, ix = np.unravel_index(int(np.argmax(r)), r.shape)
    dy = iy if iy < r.shape[0] // 2 else iy - r.shape[0]
    dx = ix if ix < r.shape[1] // 2 else ix - r.shape[1]
    peak = float(r.max() / (np.abs(r).mean() + 1e-9))
    return int(dx), int(dy), peak


def edge_correlation(a: np.ndarray, b: np.ndarray, width: int = 320) -> float:
    ea, eb = edge_map(a, width), edge_map(b, width)
    h = min(ea.shape[0], eb.shape[0])
    ea, eb = ea[:h].ravel(), eb[:h].ravel()
    ea, eb = ea - ea.mean(), eb - eb.mean()
    return float((ea @ eb) / (np.linalg.norm(ea) * np.linalg.norm(eb) + 1e-9))


def dhash(a: np.ndarray, n: int = 16) -> int:
    im = to_pil(a).convert("L").resize((n + 1, n), Image.LANCZOS)
    p = np.asarray(im, dtype=np.int16)
    bits = (p[:, 1:] > p[:, :-1]).ravel()
    v = 0
    for b in bits:
        v = (v << 1) | int(b)
    return v


def hamming(a: int, b: int) -> int:
    return bin(a ^ b).count("1")


def pair_report(ref: np.ndarray, cand: np.ndarray) -> dict:
    dx, dy, peak = shift_estimate(ref, cand)
    bd = block_diff(ref, cand)
    r, c = np.unravel_index(np.argsort(bd, axis=None)[::-1][:3], bd.shape)
    return {
        "ssim": ssim(ref, cand),
        "mean_abs_delta_255": mean_abs_delta(ref, cand),
        "delta_e": delta_e(ref, cand),
        "edge_correlation": edge_correlation(ref, cand),
        "shift_px_at_320": [dx, dy],
        "shift_peak": peak,
        "dhash_hamming_of_256": hamming(dhash(ref), dhash(cand)),
        "sharpness_ratio": sharpness(cand) / (sharpness(ref) + 1e-9),
        "worst_blocks_rc": [[int(i), int(j)] for i, j in zip(r, c)],
        "block_grid": list(bd.shape),
        "block_diff_max": float(bd.max()),
    }
