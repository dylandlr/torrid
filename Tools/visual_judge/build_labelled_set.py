"""Labelled set for calibrating the judge, built from real Torrid captures in Docs/Spindle.

Two kinds of label, kept separate because they are not equally trustworthy:

 1. synthetic  Ground truth by construction. A clean capture is corrupted with a known defect
               (recipe + seed, regenerated on demand, so no images are committed). Tells us whether the judge
               can SEE a defect of a given type and size. Does not tell us whether dyl would care.
 2. real-pair  Before/After and baseline/Chimes captures from the repo. Label: the later build is preferred
               (it was merged: Old Chimes PR #1). Each pair is also scored reversed (After as image 1), whose
               correct answer is the opposite, so a judge that says 'improved' in both orders is position-biased.
               Weak label: the AAA gate says Old Chimes is not AAA, so 'better than before' is not 'good'.

Owner decisions go in owner_labels.jsonl (same schema, source "owner"); calibrate.py reads it too. None exist yet.

    python -m visual_judge.build_labelled_set   -> labels.jsonl
"""
from __future__ import annotations

import json
import random
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent
SP = REPO / "Docs" / "Spindle"


def clean_sources():
    return sorted(p.relative_to(REPO).as_posix() for p in SP.glob("Bench*Chimes.webp"))


def pair_sources():
    out = []
    for p in sorted(SP.glob("Before*.webp")):
        n = p.stem[len("Before"):]
        if (SP / f"After{n}.webp").exists():
            out.append((p, SP / f"After{n}.webp"))
    for a, b in (("SkyTramBefore", "SkyTramAfter"), ("SkyRowBefore", "SkyRowAfter"), ("SkyStallBefore", "SkyStallAfter"),
                 ("SkyOverheadBefore", "SkyOverheadAfter"), ("MothBefore", "MothAfter")):
        if (SP / f"{a}.webp").exists() and (SP / f"{b}.webp").exists():
            out.append((SP / f"{a}.webp", SP / f"{b}.webp"))
    return [(a.relative_to(REPO).as_posix(), b.relative_to(REPO).as_posix()) for a, b in out]


def editor_package_pairs():
    """BenchXxx.webp (editor) vs BenchXxxChimes.webp (packaged): same build, matched camera (bench meanDelta ~1.8/255)."""
    out = []
    for p in sorted(SP.glob("Bench*.webp")):
        if p.stem.endswith("Chimes") or p.stem.startswith("BenchCompare"):
            continue
        q = SP / f"{p.stem}Chimes.webp"
        if q.exists():
            out.append((p.relative_to(REPO).as_posix(), q.relative_to(REPO).as_posix()))
    return out


# recipe -> (criterion, question that should fire)
DEFECTS = {
    "magenta_patch": ("render_defects", "fallback"),
    "checker_patch": ("render_defects", "fallback"),
    "void_patch": ("render_defects", "blank"),
    "floating_shift": ("render_defects", "floating"),
    "noise_band": ("render_defects", "artifact"),
    "blur": ("resolution_holds", "illegible"),
    "crush_black": ("resolution_holds", "crushed"),
    "blow_out": ("resolution_holds", "crushed"),
    "lowres": ("resolution_holds", "illegible"),
    "shift_camera": ("editor_package_match", None),
    "tint": ("editor_package_match", None),
}
SIZES = {"large": 0.08, "small": 0.012}  # patch area as a fraction of the frame


def apply(recipe: dict, im: Image.Image) -> Image.Image:
    """Deterministic: same recipe -> same pixels."""
    im = im.convert("RGB")
    rng = random.Random(recipe["seed"])
    W, H = im.size
    kind = recipe["defect"]
    frac = SIZES.get(recipe.get("size", "large"), 0.08)
    pw = max(8, int((frac * W * H * 1.6) ** 0.5))
    ph = max(8, int(pw / 1.6))
    x0, y0 = rng.randint(int(W * .1), max(int(W * .1) + 1, W - pw - int(W * .1))), rng.randint(int(H * .25), max(int(H * .25) + 1, H - ph - int(H * .1)))
    box = (x0, y0, x0 + pw, y0 + ph)
    a = np.asarray(im).copy()
    if kind == "magenta_patch":
        a[box[1]:box[3], box[0]:box[2]] = (255, 0, 255)
    elif kind == "checker_patch":
        s = rng.choice([12, 24, 40])
        yy, xx = np.mgrid[0:ph, 0:pw]
        c = (((yy // s) + (xx // s)) % 2)[..., None]
        a[box[1]:box[3], box[0]:box[2]] = np.where(c, 200, 120).astype(np.uint8)
    elif kind == "void_patch":
        a[box[1]:box[3], box[0]:box[2]] = (0, 0, 0)
    elif kind == "floating_shift":
        # lift a patch 6% of frame height up and leave a gap of flat sky-ish fill where it sat
        dy = int(H * 0.06)
        patch = a[box[1]:box[3], box[0]:box[2]].copy()
        fill = a[max(0, box[1] - 4):box[1], box[0]:box[2]].mean(axis=(0, 1)) if box[1] > 4 else np.array([200, 200, 200])
        a[box[1]:box[3], box[0]:box[2]] = fill.astype(np.uint8)
        ny = max(0, box[1] - dy)
        a[ny:ny + ph, box[0]:box[2]] = patch
    elif kind == "noise_band":
        n = np.random.default_rng(recipe["seed"]).normal(0, 38 if recipe.get("size") == "large" else 26, (ph, pw, 1))
        a[box[1]:box[3], box[0]:box[2]] = np.clip(a[box[1]:box[3], box[0]:box[2]].astype(np.float32) + n, 0, 255).astype(np.uint8)
    elif kind == "blur":
        return Image.fromarray(a).filter(ImageFilter.GaussianBlur(7))
    elif kind == "crush_black":
        f = (a.astype(np.float32) / 255.0) ** 3.2
        return Image.fromarray((f * 255).astype(np.uint8))
    elif kind == "blow_out":
        f = np.clip(a.astype(np.float32) / 255.0 * 2.4 + 0.1, 0, 1)
        return Image.fromarray((f * 255).astype(np.uint8))
    elif kind == "shift_camera":
        return Image.fromarray(np.roll(a, (14, 22), axis=(0, 1)))
    elif kind == "tint":
        f = a.astype(np.float32) * np.array([1.0, 0.82, 0.7], dtype=np.float32) + 6
        return Image.fromarray(np.clip(f, 0, 255).astype(np.uint8))
    elif kind == "lowres":
        return Image.fromarray(a).resize((W // 8, H // 8), Image.BILINEAR).resize((W, H), Image.NEAREST)
    return Image.fromarray(a)


def materialize(rec: dict, workdir: Path):
    """Return paths for a label record, writing generated images under workdir."""
    workdir.mkdir(parents=True, exist_ok=True)
    if rec["source"] == "real-pair":
        return REPO / rec["a"], REPO / rec["b"]
    if rec["source"] == "synthetic" and rec["kind"] == "pair":
        out = workdir / (rec["id"] + ".png")
        if not out.exists():
            apply(rec["recipe"], Image.open(REPO / rec["b"])).convert("RGB").save(out)
        return REPO / rec["a"], out
    if rec["source"] == "synthetic":
        out = workdir / (rec["id"] + ".png")
        if not out.exists():
            im = Image.open(REPO / rec["image"])
            if rec.get("recipe"):
                im = apply(rec["recipe"], im)
            im.convert("RGB").save(out)
        return out, None
    p = Path(rec.get("image") or rec["a"])
    return p, (Path(rec["b"]) if rec.get("b") else None)


def build(n_clean=14, seed=7):
    rng = random.Random(seed)
    srcs = clean_sources()
    rows = []
    # the clean controls: every defect type is paired with one clean control from the same source
    chosen = rng.sample(srcs, min(len(srcs), 16))
    k = 0
    for i, src in enumerate(chosen):
        rows.append({"id": f"syn-clean-{i:03d}", "source": "synthetic", "kind": "single", "criterion": "render_defects", "image": src,
                     "recipe": None, "label": "PASS", "defect": None})
        rows.append({"id": f"syn-cleanres-{i:03d}", "source": "synthetic", "kind": "single", "criterion": "resolution_holds", "image": src,
                     "recipe": None, "label": "PASS", "defect": None})
    for name, (crit, q) in DEFECTS.items():
        if crit == "editor_package_match":
            continue  # pair recipes are added below
        sizes = ["large", "small"] if name.endswith("_patch") or name in ("floating_shift", "noise_band") else ["large"]
        for sz in sizes:
            for j in range(4):
                src = chosen[(k * 3 + j) % len(chosen)]
                k += 1
                rows.append({"id": f"syn-{name}-{sz}-{j}", "source": "synthetic", "kind": "single", "criterion": crit, "image": src,
                             "recipe": {"defect": name, "size": sz, "seed": rng.randint(0, 10 ** 6)}, "label": "FAIL",
                             "defect": name, "size": sz, "question": q})
    for i, (a, b) in enumerate(editor_package_pairs()):
        rows.append({"id": f"ep-same-{i:03d}", "source": "real-pair", "kind": "pair", "criterion": "editor_package_match", "a": a, "b": b, "label": "PASS", "defect": None})
        for d in ("shift_camera", "tint"):
            rows.append({"id": f"ep-{d}-{i:03d}", "source": "synthetic", "kind": "pair", "criterion": "editor_package_match", "a": a, "b": b,
                         "recipe": {"defect": d, "size": "large", "seed": 1000 + i}, "label": "FAIL", "defect": d})
    for i, (a, b) in enumerate(pair_sources()):
        rows.append({"id": f"pair-fwd-{i:03d}", "source": "real-pair", "kind": "pair", "criterion": "overall_improvement", "a": a, "b": b, "label": "PASS", "defect": None})
        rows.append({"id": f"pair-rev-{i:03d}", "source": "real-pair", "kind": "pair", "criterion": "overall_improvement", "a": b, "b": a, "label": "FAIL", "defect": "reversed"})
    return rows


if __name__ == "__main__":
    rows = build()
    out = HERE / "labels.jsonl"
    out.write_text("\n".join(json.dumps(r) for r in rows) + "\n")
    from collections import Counter
    print(len(rows), "labels ->", out, dict(Counter((r["source"], r["label"]) for r in rows)))
