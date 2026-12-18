"""Torrid visual judge: deterministic gates first, then a defect-seeking VLM rubric over region crops,
repeated samples and (optionally) several models, aggregated into PASS / FAIL / UNSURE with evidence.

    python -m visual_judge.judge criteria
    python -m visual_judge.judge check  CAPTURE.png [--ref BASE.png]
    python -m visual_judge.judge judge  CAPTURE.png --criterion render_defects --model openai:qwen3-vl-8b@http://localhost:8080/v1
    python -m visual_judge.judge compare A.png B.png --criterion npc_variety --model ...
    python -m visual_judge.judge sequence f01.png f02.png f03.png --criterion motion_pop --model ...

(run from Tools/ so the package imports; see Docs/VisualJudge.md)

What it does that a single LLM glance does not:
  1. Reproducible pixel gates (blank, magenta fallback, checker fallback, clipping, sharpness, matched-camera
     drift) run first and can veto. A VLM cannot talk its way past them.
  2. Questions are atomic and defect-seeking, with the answer forced into JSON that includes evidence and a box.
  3. Native-resolution tiles and diff hotspots, because VLMs downscale a full frame past the defect.
  4. Repeated samples and an optional model ensemble; agreement is measured, and disagreement is UNSURE,
     not a coin flip.
  5. Pairwise comparison is run in both orders; a verdict that flips with position is discarded.
  6. A claimed defect is re-asked on the crop around its own box. If it does not reproduce it is demoted.
  7. Every raw answer is cached, so thresholds can be re-tuned (calibrate.py) without new model calls.

It is advisory. Obligations of kind human_judgment stay owner decisions; output carries
evidence_class "vlm-advisory" and claims_aaa false.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np
from PIL import Image

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
    __package__ = "visual_judge"

from . import backends as B  # noqa: E402
from . import crops as C  # noqa: E402
from . import metrics as M  # noqa: E402

HERE = Path(__file__).resolve().parent
RUBRICS = json.loads((HERE / "rubrics.json").read_text())
CAL_PATH = HERE / "calibration.json"

DEFAULTS = {
    # deterministic gates: (value, op) tripped when value op threshold
    "gates": {
        "blank_mean_luma_lo": 0.02, "blank_mean_luma_hi": 0.98, "blank_flat_fraction": 0.85,
        "magenta_fraction": 0.01, "checker_fraction": 0.04, "void_fraction": 0.01, "noise_fraction": 0.02,
        "clipped_white": 0.25, "clipped_black": 0.70,
        "sharpness_ratio_min": 0.55, "sharpness_abs_min": 0.0,
        "shift_px_max": 6, "edge_corr_min": 0.45, "mean_abs_delta_pass": 4.0,
    },
    # VLM aggregation
    "vlm": {"fail_rate": 0.5, "pass_rate": 0.2, "min_votes": 1, "verify_demote": True, "early_stop_conf": 0.8},
}


def thresholds(models=None):
    """Shipped defaults, then calibration.json. Gate thresholds are global. Vote thresholds and the advisory-only
    question list are per model (a question that cries wolf for a 2B model may be fine for an 8B one), so they
    apply only when exactly one model is named and calibrated; otherwise the defaults apply."""
    t = json.loads(json.dumps(DEFAULTS))
    if CAL_PATH.exists():
        cal = json.loads(CAL_PATH.read_text())
        t["gates"].update(cal.get("gates", {}))
        if models and len(models) == 1:
            t["vlm"].update(cal.get("vlm_by_model", {}).get(models[0], {}))
    return t


# ------------------------------------------------------------------ deterministic gates

def run_gates(names, rep, pair=None, t=None):
    t = t or thresholds()
    g = t["gates"]
    out = []

    def add(name, tripped, value, thr, hard=True, note=""):
        out.append({"gate": name, "tripped": bool(tripped), "value": value, "threshold": thr, "hard": hard, "note": note})

    for n in names:
        if n == "blank_or_black":
            bad = rep["mean_luma"] < g["blank_mean_luma_lo"] or rep["mean_luma"] > g["blank_mean_luma_hi"] or rep["flat_fraction"] > g["blank_flat_fraction"]
            add(n, bad, {"mean_luma": round(rep["mean_luma"], 4), "flat_fraction": round(rep["flat_fraction"], 3)}, "luma in [%.2f,%.2f], flat<%.2f" % (g["blank_mean_luma_lo"], g["blank_mean_luma_hi"], g["blank_flat_fraction"]))
        elif n == "magenta":
            add(n, rep["magenta_fraction"] > g["magenta_fraction"], round(rep["magenta_fraction"], 4), g["magenta_fraction"], note="missing-texture fallback")
        elif n == "void":
            add(n, rep["void_fraction"] > g["void_fraction"], round(rep["void_fraction"], 4), g["void_fraction"], note="pure-black featureless area")
        elif n == "noise":
            add(n, rep["noise_fraction"] > g["noise_fraction"], round(rep["noise_fraction"], 4), g["noise_fraction"], hard=False, note="high-frequency outlier tiles; screen only")
        elif n == "checker":
            add(n, rep["checker_fraction"] > g["checker_fraction"], round(rep["checker_fraction"], 4), g["checker_fraction"], note="default-grid fallback")
        elif n == "exposure_clip":
            add(n, rep["clipped_white"] > g["clipped_white"] or rep["clipped_black"] > g["clipped_black"],
                {"white": round(rep["clipped_white"], 3), "black": round(rep["clipped_black"], 3)}, {"white": g["clipped_white"], "black": g["clipped_black"]}, hard=False,
                note="night scenes can legitimately be dark; treated as a warning")
        elif n == "sharpness":
            if pair is not None:
                add(n, pair["sharpness_ratio"] < g["sharpness_ratio_min"], round(pair["sharpness_ratio"], 3), g["sharpness_ratio_min"], note="candidate vs reference")
            else:
                add(n, rep["sharpness"] < g["sharpness_abs_min"], round(rep["sharpness"], 3), g["sharpness_abs_min"], hard=False, note="absolute floor learned from daytime Chimes captures only; a warning, not a veto")
        elif n == "camera_match":
            if pair is None:
                add(n, False, None, None, hard=False, note="no reference given; cannot check")
            else:
                dx, dy = pair["shift_px_at_320"]
                bad = max(abs(dx), abs(dy)) > g["shift_px_max"] or pair["edge_correlation"] < g["edge_corr_min"]
                add(n, bad, {"shift_px_at_320": [dx, dy], "edge_corr": round(pair["edge_correlation"], 3)},
                    {"shift_px": g["shift_px_max"], "edge_corr": g["edge_corr_min"]}, hard=False,
                    note="cameras not matched: pixel diffs measure the camera, not the asset")
    return out


# ------------------------------------------------------------------ prompts

SYSTEM = ("You are a strict visual QA inspector for a real-time game that targets painterly, arid steampunk looks. "
          "You judge only what is visible in the image(s) provided. If you cannot see it clearly, say so; do not guess. "
          "Reply with one JSON object and nothing else.")
SCHEMA = ('{"defect": true|false, "confidence": 0.0-1.0, "evidence": "<what you see and where, in one sentence>", '
          '"box": [x0,y0,x1,y1] or null}  (box is normalised 0-1 in the image you were shown, around the defect)')


def prompt_single(q, view_name, ctx):
    text = q["text"].replace("{marker}", ctx.get("marker", ""))
    where = "the whole frame" if view_name == "full" else "a native-resolution crop of the frame"
    return (f"{SYSTEM}\n\nYou are looking at {where}.\nQuestion (answer true only if the defect is clearly visible): {text}\n"
            f"Reply as JSON: {SCHEMA}")


def prompt_verify(q, ctx):
    text = q["text"].replace("{marker}", ctx.get("marker", ""))
    return (f"{SYSTEM}\n\nThis is a tight crop around a suspected defect. Question: {text}\n"
            f"Be sceptical: answer true only if the defect is unambiguous in this crop. Reply as JSON: {SCHEMA}")


def prompt_pair(question, first, second):
    return (f"{SYSTEM}\n\n{question}\nThe images are shown in order: image 1 is {first}, image 2 is {second}.\n"
            'Reply as JSON: {"answer": true|false, "confidence": 0.0-1.0, "evidence": "<one sentence>"}')


# ------------------------------------------------------------------ cached model calls

class Caller:
    def __init__(self, backends, cache_dir=None, max_calls=None, allow_paid=False, budget_usd=None):
        self.backends = backends
        self.cache = Path(cache_dir or os.environ.get("VJ_CACHE", HERE / ".cache"))
        self.cache.mkdir(parents=True, exist_ok=True)
        self.calls = 0
        self.cached = 0
        self.max_calls = max_calls
        self.spent = 0.0
        self.budget = budget_usd

    def ask(self, backend, images, prompt, temperature, seed):
        h = hashlib.sha256()
        h.update(backend.name.encode())
        h.update(prompt.encode())
        h.update(f"{temperature}|{seed}".encode())
        for im in images:
            h.update(im.convert("RGB").tobytes())
            h.update(str(im.size).encode())
        f = self.cache / (h.hexdigest()[:40] + ".json")
        if f.exists():
            self.cached += 1
            return json.loads(f.read_text())
        if self.max_calls is not None and self.calls >= self.max_calls:
            raise RuntimeError("max_calls reached")
        if backend.paid:
            self.spent += B.PAID_USD_PER_IMAGE_CALL.get(backend.name.split(":")[0], 0.01) * len(images)
            if self.budget is not None and self.spent > self.budget:
                raise RuntimeError("budget_usd exceeded")
        raw = backend.ask(images, prompt, temperature, seed)
        self.calls += 1
        rec = {"raw": raw, "json": B.extract_json(raw)}
        f.write_text(json.dumps(rec))
        return rec


def sample_temps(n):
    return [(0.0, 0)] + [(0.7, s) for s in range(1, n)]


# ------------------------------------------------------------------ aggregation (pure; replayable from cache)

def aggregate_votes(votes, t):
    """votes: list of {defect: bool|None, confidence, evidence, box, backend, view}. Returns decision for one question."""
    valid = [v for v in votes if v["defect"] is not None]
    if len(valid) < t["vlm"]["min_votes"]:
        return {"decision": "UNSURE", "reason": f"only {len(valid)} parseable votes", "rate": None, "n": len(valid)}
    by_view = defaultdict(list)
    for v in valid:
        by_view[v["view"]].append(v)
    rates = {k: sum(1 for v in vs if v["defect"]) / len(vs) for k, vs in by_view.items()}
    top_view = max(rates, key=rates.get)
    rate = rates[top_view]
    ev = [v for v in by_view[top_view] if v["defect"]]
    ev.sort(key=lambda v: -(v.get("confidence") or 0))
    models_flagging = sorted({v["backend"] for v in ev})
    all_models = sorted({v["backend"] for v in valid})
    if rate >= t["vlm"]["fail_rate"]:
        d = "FAIL"
    elif rate <= t["vlm"]["pass_rate"]:
        d = "PASS"
    else:
        d = "UNSURE"
    if d == "FAIL" and len(all_models) > 1 and len(models_flagging) < 2:
        d = "UNSURE"  # one model of several alone is not a failure
    return {"decision": d, "rate": round(rate, 3), "worst_view": top_view, "n": len(valid),
            "agreement": round(max(rate, 1 - rate), 3), "models_flagging": models_flagging,
            "evidence": ev[0]["evidence"] if ev else None, "box": ev[0]["box"] if ev else None,
            "per_view_rate": {k: round(v, 3) for k, v in rates.items()}}


def combine(gates, qres, t=None):
    v = (t or {}).get("vlm", {})
    adv = set(v.get("advisory_questions", []))
    cover = v.get("advisory_covered_by", {})
    gate_state = {g["gate"]: g["tripped"] for g in gates}
    out = {}
    for k, q in qres.items():
        if k in adv and q["decision"] == "FAIL":
            cov = [g for g in cover.get(k, []) if g in gate_state]
            if cov and not any(gate_state[g] for g in cov):
                # a deterministic gate that measures the same thing passed: the model's claim is recorded but does not block
                q = {**q, "decision": "PASS", "overridden": f"advisory-only question; deterministic gate(s) {cov} passed"}
            else:
                q = {**q, "decision": "UNSURE", "reason": "question is advisory-only for this model (false-positive rate on clean frames too high)"}
        out[k] = q
    qres = out
    hard = [g for g in gates if g["tripped"] and g["hard"]]
    warn = [g for g in gates if g["tripped"] and not g["hard"]]
    if hard:
        return "FAIL", "deterministic gate: " + ", ".join(g["gate"] for g in hard)
    ds = [q["decision"] for q in qres.values()]
    if "FAIL" in ds:
        return "FAIL", "defect confirmed: " + ", ".join(k for k, q in qres.items() if q["decision"] == "FAIL")
    if ds and all(d == "PASS" for d in ds) and not warn:
        return "PASS", "no defect seen in any question, view or sample; no gate tripped"
    if ds and all(d == "PASS" for d in ds):
        return "UNSURE", "VLM saw nothing but gate warning(s): " + ", ".join(g["gate"] for g in warn)
    if not ds:
        return ("UNSURE" if warn else "PASS"), "deterministic only" + (": warning " + ", ".join(g["gate"] for g in warn) if warn else "")
    return "UNSURE", "samples or models disagree: " + ", ".join(k for k, q in qres.items() if q["decision"] == "UNSURE")


# ------------------------------------------------------------------ judging

def parse_vote(rec, backend, view):
    j = rec.get("json") or {}
    d = j.get("defect")
    if isinstance(d, str):
        d = {"true": True, "false": False}.get(d.strip().lower())
    box = j.get("box")
    if not (isinstance(box, list) and len(box) == 4 and all(isinstance(x, (int, float)) for x in box)):
        box = None
    return {"defect": d if isinstance(d, bool) else None, "confidence": j.get("confidence"), "evidence": j.get("evidence"),
            "box": box, "backend": backend, "view": view}


def judge_single(path, criterion, caller, samples=3, ref_path=None, ctx=None, t=None, plan=None):
    t = t or thresholds([b.name for b in caller.backends] if caller else None)
    crit = RUBRICS["criteria"][criterion]
    if crit["kind"] != "single":
        raise SystemExit(f"{criterion} is a {crit['kind']} criterion; use the matching subcommand")
    ctx = ctx or {}
    arr = M.load(path)
    rep = M.single_image_report(arr)
    pair = M.pair_report(M.load(ref_path), arr) if ref_path else None
    gates = run_gates(crit["gates"], rep, pair, t)
    im = Image.open(path).convert("RGB")
    ref_arr = M.load(ref_path) if ref_path else None
    qres, raw_votes = {}, {}
    if caller and caller.backends and not any(g["tripped"] and g["hard"] for g in gates):
        for q in crit["questions"]:
            p = plan or ("full+hotspots" if (ref_arr is not None and q["view"] != "full") else ("full+quad" if q["view"] == "full+grid" else q["view"]))
            vs = C.views(im, p, ref=ref_arr)
            votes = []
            for vname, vimg, vbox in vs:
                for be in caller.backends:
                    for k, (temp, seed) in enumerate(sample_temps(samples)):
                        rec = caller.ask(be, [vimg], prompt_single(q, vname, ctx), temp, seed)
                        v = parse_vote(rec, be.name, vname)
                        v["box_in_full"] = vbox
                        votes.append(v)
                        # sequential test: a confident greedy 'no' on a view needs no further samples
                        if k == 0 and v["defect"] is False and (v["confidence"] or 0) >= t["vlm"]["early_stop_conf"]:
                            break
            raw_votes[q["id"]] = votes
            res = aggregate_votes(votes, t)
            if res["decision"] == "FAIL" and t["vlm"]["verify_demote"] and res.get("box"):
                res = verify_box(res, q, im, vs, caller, ctx, t)
            qres[q["id"]] = res
    verdict, why = combine(gates, qres, t)
    return {"image": str(path), "criterion": criterion, "contract": crit["contract"], "verdict": verdict, "why": why,
            "gates": gates, "questions": qres, "metrics": rep, "pair_metrics": pair,
            "models": [b.name for b in (caller.backends if caller else [])],
            "calls": caller.calls if caller else 0, "cache_hits": caller.cached if caller else 0,
            "evidence_class": "vlm-advisory", "claims_aaa": False, "_votes": raw_votes}


def verify_box(res, q, im, vs, caller, ctx, t):
    """Re-ask on a tight crop around the claimed defect. If it does not reproduce, demote FAIL to UNSURE."""
    view = dict((n, b) for n, _, b in vs).get(res["worst_view"])
    box = res["box"]
    if view:  # box is relative to the crop; map into the full frame
        x0, y0, x1, y1 = view
        box = [x0 + box[0] * (x1 - x0), y0 + box[1] * (y1 - y0), x0 + box[2] * (x1 - x0), y0 + box[3] * (y1 - y0)]
    box = [min(max(v, 0.0), 1.0) for v in box]
    if box[2] - box[0] < 0.02 or box[3] - box[1] < 0.02:
        res["verified"] = "box too small to verify"
        res["decision"] = "UNSURE"
        return res
    crop = C.fit(C.crop_norm(im, box, pad=0.04), 768)
    yes = tot = 0
    for be in caller.backends:
        rec = caller.ask(be, [crop], prompt_verify(q, ctx), 0.0, 0)
        d = (rec.get("json") or {}).get("defect")
        if isinstance(d, bool):
            tot += 1
            yes += d
    res["verified"] = f"{yes}/{tot} models reproduce on the tight crop"
    if tot and yes == 0:
        res["decision"] = "UNSURE"
    return res


def judge_pair(a_path, b_path, criterion, caller, samples=2, t=None):
    t = t or thresholds([b.name for b in caller.backends] if caller else None)
    crit = RUBRICS["criteria"][criterion]
    if crit["kind"] != "pair":
        raise SystemExit(f"{criterion} is a {crit['kind']} criterion")
    A, Bm = M.load(a_path), M.load(b_path)
    pair = M.pair_report(A, Bm)
    gates = run_gates(crit["gates"], M.single_image_report(Bm), pair, t)
    ia, ib = Image.open(a_path).convert("RGB"), Image.open(b_path).convert("RGB")
    answers = {"AB": [], "BA": []}
    if caller and caller.backends:
        for be in caller.backends:
            for temp, seed in sample_temps(samples):
                for order, (x, y, nx, ny) in {"AB": (ia, ib, "A", "B"), "BA": (ib, ia, "B", "A")}.items():
                    # the question names image 1 / image 2; the answer is mapped back to A/B
                    p = prompt_pair(crit["pair_question"].replace("Image A", "Image 1").replace("image A", "image 1")
                                    .replace("Image B", "Image 2").replace("image B", "image 2"),
                                    f"capture {nx}", f"capture {ny}")
                    rec = caller.ask(be, [C.fit(x, 1024), C.fit(y, 1024)], p, temp, seed)
                    a = (rec.get("json") or {}).get("answer")
                    if isinstance(a, bool):
                        answers[order].append((be.name, a))
    ab = [a for _, a in answers["AB"]]
    ba = [a for _, a in answers["BA"]]
    n = len(ab) + len(ba)
    # the question is asked about (image 1 vs image 2), identical in both orders; a position-robust answer agrees in both
    if n < 2 or not ab or not ba:
        v, why = "UNSURE", "no model answers"
    else:
        r_ab, r_ba = sum(ab) / len(ab), sum(ba) / len(ba)
        consistent = (r_ab >= 0.5) == (r_ba >= 0.5)
        if not consistent:
            v, why = "UNSURE", f"answer flips with image order (AB {r_ab:.2f}, BA {r_ba:.2f}): position bias"
        else:
            yes = (r_ab + r_ba) / 2 >= 0.5
            v, why = ("PASS" if yes else "FAIL"), f"consistent across both orders (AB {r_ab:.2f}, BA {r_ba:.2f})"
    hard = [g for g in gates if g["tripped"] and g["hard"]]
    if hard:
        v, why = "FAIL", "deterministic gate: " + ", ".join(g["gate"] for g in hard)
    qres = {}
    for q in crit.get("questions", []):
        pass
    return {"a": str(a_path), "b": str(b_path), "criterion": criterion, "contract": crit["contract"], "verdict": v,
            "why": why, "gates": gates, "pair_metrics": pair, "answers": answers,
            "calls": caller.calls if caller else 0, "cache_hits": caller.cached if caller else 0,
            "evidence_class": "vlm-advisory", "claims_aaa": False}


def judge_sequence(paths, criterion, caller, samples=3, t=None):
    t = t or thresholds([b.name for b in caller.backends] if caller else None)
    crit = RUBRICS["criteria"][criterion]
    arrs = [M.load(p, 960) for p in paths]
    steps = [M.mean_abs_delta(arrs[i], arrs[i + 1]) for i in range(len(arrs) - 1)]
    imgs = [C.fit(Image.open(p).convert("RGB"), 768) for p in paths]
    gates = []
    if steps:
        med = float(np.median(steps))
        jump = [i for i, s in enumerate(steps) if med > 0 and s > 4 * med and s > 8]
        gates.append({"gate": "frame_jump", "tripped": bool(jump), "hard": False, "value": [round(s, 2) for s in steps],
                      "threshold": "step > 4x median and > 8/255", "note": f"candidate pops after frame(s) {jump}" if jump else ""})
    qres = {}
    if caller and caller.backends:
        for q in crit["questions"]:
            votes = []
            for be in caller.backends:
                for temp, seed in sample_temps(samples):
                    p = prompt_single(q, "full", {}).replace("You are looking at the whole frame.",
                                                              f"You are looking at {len(imgs)} consecutive frames in time order.")
                    rec = caller.ask(be, imgs, p, temp, seed)
                    votes.append(parse_vote(rec, be.name, "sequence"))
            qres[q["id"]] = aggregate_votes(votes, t)
    verdict, why = combine(gates, qres, t)
    return {"frames": [str(p) for p in paths], "criterion": criterion, "contract": crit["contract"], "verdict": verdict,
            "why": why, "gates": gates, "questions": qres, "evidence_class": "vlm-advisory", "claims_aaa": False,
            "note": "stills cannot prove motion quality; this catches pops and non-contact only"}


# ------------------------------------------------------------------ CLI

def build_caller(a):
    be = [B.make(s, a.allow_paid) for s in (a.model or [])]
    return Caller(be, a.cache, a.max_calls, a.allow_paid, a.budget_usd)


def strip(r):
    return {k: v for k, v in r.items() if not k.startswith("_")}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("criteria")

    def common(p):
        p.add_argument("--model", action="append", help="backend spec; repeat for an ensemble (see backends.py)")
        p.add_argument("--samples", type=int, default=3)
        p.add_argument("--cache")
        p.add_argument("--max-calls", type=int)
        p.add_argument("--allow-paid", action="store_true")
        p.add_argument("--budget-usd", type=float)
        p.add_argument("--out", help="write the JSON report here")

    p = sub.add_parser("check")
    p.add_argument("image")
    p.add_argument("--ref")
    p = sub.add_parser("judge")
    p.add_argument("image")
    p.add_argument("--criterion", default="render_defects")
    p.add_argument("--ref")
    p.add_argument("--marker")
    p.add_argument("--plan", choices=["full", "full+quad", "full+grid", "full+hotspots"], help="view plan; default full+quad (full+hotspots with --ref); full+grid is the 13-view deep scan")
    common(p)
    p = sub.add_parser("compare")
    p.add_argument("a")
    p.add_argument("b")
    p.add_argument("--criterion", required=True)
    common(p)
    p = sub.add_parser("sequence")
    p.add_argument("frames", nargs="+")
    p.add_argument("--criterion", default="motion_pop")
    common(p)
    a = ap.parse_args(argv)

    if a.cmd == "criteria":
        for k, c in RUBRICS["criteria"].items():
            print(f"{k:20} {c['kind']:8} {','.join(c['contract']):16} {c['title']}")
        print("not visual:", ", ".join(f"{k} ({v})" for k, v in RUBRICS["not_visual"].items()))
        return 0
    if a.cmd == "check":
        arr = M.load(a.image)
        rep = M.single_image_report(arr)
        pair = M.pair_report(M.load(a.ref), arr) if a.ref else None
        out = {"image": a.image, "metrics": rep, "pair_metrics": pair,
               "gates": run_gates(["blank_or_black", "magenta", "checker", "exposure_clip", "sharpness", "camera_match"], rep, pair)}
        out["verdict"] = "FAIL" if any(g["tripped"] and g["hard"] for g in out["gates"]) else ("UNSURE" if any(g["tripped"] for g in out["gates"]) else "PASS")
        out["evidence_class"] = "deterministic-only"
    else:
        caller = build_caller(a)
        if a.cmd == "judge":
            ctx = {"marker": a.marker or ""}
            if RUBRICS["criteria"][a.criterion].get("needs") == "markers" and not a.marker:
                raise SystemExit("this criterion needs --marker 'description of the marker to find'")
            out = strip(judge_single(a.image, a.criterion, caller, a.samples, a.ref, ctx, plan=a.plan))
        elif a.cmd == "compare":
            out = judge_pair(a.a, a.b, a.criterion, caller, max(1, a.samples - 1))
        else:
            out = judge_sequence(a.frames, a.criterion, caller, a.samples)
    txt = json.dumps(out, indent=1, default=lambda o: o.item() if hasattr(o, "item") else str(o))
    if getattr(a, "out", None):
        Path(a.out).write_text(txt)
    print(txt)
    return 0


if __name__ == "__main__":
    sys.exit(main())
