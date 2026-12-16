"""Estimate the screen footprint of a selected, roughly flat surface patch."""
import math
import numpy as np


def feature_view(points, normals, width, height, horizontal_fov):
    """Perspective, square pixels. Camera space is right (+X), forward (+Y), up (+Z)."""
    p = np.asarray(points, dtype=float)
    n = np.asarray(normals, dtype=float)
    if p.ndim != 2 or p.shape[1] != 3 or len(p) < 3 or n.shape != p.shape:
        raise ValueError("Use at least three paired 3D positions and normals")
    if not (np.isfinite(p).all() and np.isfinite(n).all() and (p[:, 1] > 0).all()):
        raise ValueError("Nonfinite values or patch crossing the camera plane")
    if not (0 < horizontal_fov < 180 and width > 0 and height > 0 and
            math.isfinite(width) and math.isfinite(height)):
        raise ValueError("Invalid field of view or resolution")
    lengths = np.linalg.norm(n, axis=1)
    if min(lengths) < 1e-8:
        raise ValueError("Missing normal")
    direction = np.mean(n / lengths[:, None], axis=0)
    if np.linalg.norm(direction) < 1e-6:
        raise ValueError("Conflicting normals, select a smaller patch")
    eye = -np.mean(p, axis=0)
    facing = np.dot(eye / np.linalg.norm(eye), direction / np.linalg.norm(direction))
    focal = width * 0.5 / math.tan(math.radians(horizontal_fov) / 2)
    xy = p[:, [0, 2]] * [focal, -focal] / p[:, 1:2] + [width / 2, height / 2]
    center = xy.mean(axis=0)
    _, _, axes = np.linalg.svd(xy - center, full_matrices=False)
    spans = np.ptp((xy - center) @ axes.T, axis=0)
    return dict(samples=len(p), facing=round(float(facing), 5),
                center_px=center.round(2).tolist(), spans_px=sorted(spans.round(2).tolist()),
                inside=bool(((xy >= 0) & (xy < [width, height])).all()))
