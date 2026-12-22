"""Region views. A VLM downsizes a 1920x1080 frame to a few hundred visual tokens, so small
defects (a floating foot, a seam, a fallback patch) vanish in a whole-frame glance. We hand it
native-resolution crops as well."""
from __future__ import annotations

import numpy as np
from PIL import Image

from . import metrics as M


def fit(im: Image.Image, longest: int) -> Image.Image:
    s = longest / max(im.size)
    return im if s >= 1 else im.resize((max(1, round(im.width * s)), max(1, round(im.height * s))), Image.LANCZOS)


def box_px(box, size):
    x0, y0, x1, y1 = box
    return (round(x0 * size[0]), round(y0 * size[1]), round(x1 * size[0]), round(y1 * size[1]))


def crop_norm(im: Image.Image, box, pad: float = 0.0) -> Image.Image:
    x0, y0, x1, y1 = box
    x0, y0, x1, y1 = max(0, x0 - pad), max(0, y0 - pad), min(1, x1 + pad), min(1, y1 + pad)
    return im.crop(box_px((x0, y0, x1, y1), im.size))


def grid_boxes(rows: int, cols: int, overlap: float = 0.15):
    out = []
    for r in range(rows):
        for c in range(cols):
            x0, x1 = c / cols, (c + 1) / cols
            y0, y1 = r / rows, (r + 1) / rows
            ox, oy = overlap / cols, overlap / rows
            out.append((max(0, x0 - ox), max(0, y0 - oy), min(1, x1 + ox), min(1, y1 + oy)))
    return out


def hotspot_boxes(ref: np.ndarray, cand: np.ndarray, k: int = 2, grid=(6, 8)):
    """Boxes (normalised) around the k blocks where a matched pair disagrees most."""
    bd = M.block_diff(ref, cand, grid)
    gh, gw = bd.shape
    idx = np.argsort(bd, axis=None)[::-1][:k]
    boxes = []
    for i in idx:
        r, c = divmod(int(i), gw)
        boxes.append((max(0, (c - 0.5) / gw), max(0, (r - 0.5) / gh), min(1, (c + 1.5) / gw), min(1, (r + 1.5) / gh)))
    return boxes


def views(im: Image.Image, plan: str, longest: int = 1024, extra_boxes=(), ref=None):
    """Return [(name, PIL image, normalised box or None)] for a view plan.

    plan: "full" | "full+quad" | "full+grid" | "full+hotspots". Always starts with the full frame.
    """
    out = [("full", fit(im, longest), None)]
    if plan in ("full+quad", "full+grid"):
        rows, cols = (2, 2) if plan == "full+quad" else (3, 4)
        for n, b in enumerate(grid_boxes(rows, cols)):
            out.append((f"tile{n}", fit(crop_norm(im, b), longest), b))
    if plan == "full+hotspots" and ref is not None:
        cand = np.asarray(im.convert("RGB"), dtype=np.float32) / 255.0
        for n, b in enumerate(hotspot_boxes(ref, cand)):
            out.append((f"hot{n}", fit(crop_norm(im, b), longest), b))
    for n, b in enumerate(extra_boxes):
        out.append((f"box{n}", fit(crop_norm(im, b), longest), tuple(b)))
    return out
