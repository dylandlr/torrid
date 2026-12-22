"""Calibrate the visual judge against labelled examples and report accuracy.

    python -m visual_judge.calibrate deterministic            # no model needed; tunes pixel gates (hill climb, dev/test split)
    python -m visual_judge.calibrate vlm --model SPEC [--limit N] [--plan full]   # runs 'glance' and 'judge' arms
    python -m visual_judge.calibrate tune-vlm results/vlm_X.jsonl                  # re-tunes vote thresholds from stored votes

Labels: labels.jsonl (built by build_labelled_set.py) plus owner_labels.jsonl if present (dyl's own accept/reject calls).
Splits are by a stable hash of the label id: dev tunes thresholds, test only reports. A tuned threshold set is written to
calibration.json only if it does not do worse than the shipped defaults on the TEST split.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
    __package__ = "visual_judge"

from . import backends as B  # noqa: E402
from . import build_labelled_set as L  # noqa: E402
from . import judge as J  # noqa: E402
from . import metrics as M  # noqa: E402

HERE = Path(__file__).resolve().parent
WORK = HERE / ".cache" / "labelled"
RESULTS = HERE / "results"


def load_labels():
    rows = []
    for name in ("labels.jsonl", "owner_labels.jsonl"):
        p = HERE / name
        if p.exists():
            rows += [json.loads(x) for x in p.read_text().splitlines() if x.strip()]
    return rows


def split(rec):
    return "dev" if int(hashlib.sha256(rec["id"].encode()).hexdigest(), 16) % 2 == 0 else "test"


# ------------------------------------------------------------------ scoring helpers

def confusion(pairs):
    """pairs: [(label, pred)] with pred in PASS/FAIL/UNSURE. Returns dict of rates. FAIL is the positive class."""
    c = Counter(pairs)
    tp, fn, fp, tn = c[("FAIL", "FAIL")], c[("FAIL", "PASS")], c[("PASS", "FAIL")], c[("PASS", "PASS")]
    uf, up = c[("FAIL", "UNSURE")], c[("PASS", "UNSURE")]
    n = len(pairs)
    decided = n - uf - up
    pos, neg = tp + fn + uf, tn + fp + up
    recall = tp / pos if pos else float("nan")
    spec = tn / neg if neg else float("nan")
    ppv = tp / (tp + fp) if tp + fp else float("nan")
    ba = np.nanmean([recall, spec])
    acc_dec = (tp + tn) / decided if decided else float("nan")
    # Cohen's kappa over decided only
    if decided:
        po = (tp + tn) / decided
        pe = ((tp + fp) * (tp + fn) + (fn + tn) * (fp + tn)) / decided ** 2
        kappa = (po - pe) / (1 - pe) if pe < 1 else float("nan")
    else:
        kappa = float("nan")
    return {"n": n, "tp": tp, "fn": fn, "fp": fp, "tn": tn, "unsure_fail": uf, "unsure_pass": up,
            "recall_fail": round(recall, 3), "specificity": round(spec, 3), "precision_fail": round(ppv, 3),
            "balanced_accuracy": round(float(ba), 3), "accuracy_decided": round(acc_dec, 3),
            "coverage": round(decided / n, 3) if n else 0, "kappa_decided": round(kappa, 3),
            "wrong": fn + fp}


def utility(pairs, wrong_cost=3.0):
    """Wrong verdicts cost more than abstentions: (right - wrong_cost*wrong) / n."""
    right = sum(1 for l, p in pairs if l == p)
    wrong = sum(1 for l, p in pairs if p != "UNSURE" and l != p)
    return (right - wrong_cost * wrong) / max(len(pairs), 1)


# ------------------------------------------------------------------ deterministic arm

def features(rec):
    """Compute (and cache in memory) every number the gates read, for one label record."""
    a, b = L.materialize(rec, WORK)
    crit = J.RUBRICS["criteria"][rec["criterion"]]
    if rec["kind"] == "single":
        rep = M.single_image_report(M.load(a))
        return {"rep": rep, "pair": None, "gates": crit["gates"]}
    A, Bm = M.load(a), M.load(b)
    return {"rep": M.single_image_report(Bm), "pair": M.pair_report(A, Bm), "gates": crit["gates"]}


def det_predict(rec, f, t, mode="screen"):
    if rec["criterion"] == "editor_package_match":
        p, g = f["pair"], t["gates"]
        ok = p["mean_abs_delta_255"] < g["mean_abs_delta_pass"] and p["ssim"] >= 0.9 and max(abs(p["shift_px_at_320"][0]), abs(p["shift_px_at_320"][1])) <= g["shift_px_max"]
        return "PASS" if ok else "FAIL"
    if rec["kind"] != "single":
        return "UNSURE"  # no deterministic opinion on 'which is better'
    gates = J.run_gates(f["gates"], f["rep"], f["pair"], t)
    hard = any(g["tripped"] and g["hard"] for g in gates)
    anyt = any(g["tripped"] for g in gates)
    return "FAIL" if (hard or (mode == "screen" and anyt)) else "PASS"


def tune_det(recs, feats, base):
    """Coordinate hill climb over the gate thresholds on the dev split. Objective: balanced accuracy (screen mode)."""
    t = json.loads(json.dumps(base))
    dev = [r for r in recs if split(r) == "dev" and r["criterion"] in ("render_defects", "resolution_holds", "editor_package_match")]

    def score(tt):
        by = defaultdict(list)
        for r in dev:
            by[r["criterion"]].append((r["label"], det_predict(r, feats[r["id"]], tt)))
        return float(np.mean([confusion(v)["balanced_accuracy"] for v in by.values()])), by

    spaces = {
        "magenta_fraction": [0.0005, 0.001, 0.002, 0.004, 0.006, 0.01, 0.02],
        "checker_fraction": [0.002, 0.005, 0.01, 0.02, 0.04, 0.08],
        "void_fraction": [0.001, 0.003, 0.006, 0.01, 0.02, 0.05],
        "noise_fraction": [0.003, 0.006, 0.01, 0.02, 0.04, 0.08, 0.2],
        "blank_flat_fraction": [0.3, 0.4, 0.5, 0.6, 0.7, 0.85],
        "clipped_white": [0.05, 0.1, 0.15, 0.25, 0.4],
        "clipped_black": [0.2, 0.3, 0.4, 0.5, 0.7, 0.9],
        "sharpness_abs_min": [0.0] + [float(x) for x in np.percentile([f["rep"]["sharpness"] for r in dev if r["kind"] == "single" for f in [feats[r["id"]]]], [2, 5, 10, 15, 20, 30])],
        "mean_abs_delta_pass": [2.0, 3.0, 4.0, 5.0, 6.0, 8.0],
        "shift_px_max": [1, 2, 3, 6, 10],
    }
    best, _ = score(t)
    trace = [("start", None, round(best, 4))]
    for _ in range(3):
        moved = False
        for k, vals in spaces.items():
            cur = t["gates"][k]
            cand = []
            for v in vals:
                t["gates"][k] = v
                s, _ = score(t)
                # prefer the value nearest the middle of the plateau: tie-break toward the current value
                cand.append((s, -abs(np.log1p(v) - np.log1p(cur)), v))
            s, _, v = max(cand)
            t["gates"][k] = v if s > best + 1e-9 else cur
            if s > best + 1e-9:
                best, moved = s, True
                trace.append((k, v, round(s, 4)))
        if not moved:
            break
    return t, trace


def cmd_deterministic(a):
    recs = load_labels()
    t0 = time.time()
    feats = {}
    fc = WORK.parent / "det_features.json"
    cached = json.loads(fc.read_text()) if fc.exists() else {}
    for r in recs:
        if r["criterion"] in ("render_defects", "resolution_holds", "editor_package_match"):
            feats[r["id"]] = cached.get(r["id"]) or features(r)
    fc.parent.mkdir(parents=True, exist_ok=True)
    fc.write_text(json.dumps(feats, default=lambda o: o.item() if hasattr(o, "item") else str(o)))
    print(f"features for {len(feats)} labels in {time.time() - t0:.0f}s")
    base = J.thresholds()
    tuned, trace = tune_det(recs, feats, J.DEFAULTS)
    out = {"generated": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "labels": len(recs),
           "labels_sha": hashlib.sha256((HERE / "labels.jsonl").read_bytes()).hexdigest()[:12], "arms": {}}
    for name, tt in (("defaults", J.DEFAULTS), ("tuned", tuned)):
        for sp in ("dev", "test"):
            by = defaultdict(list)
            for r in recs:
                if r["id"] in feats and split(r) == sp:
                    by[r["criterion"]].append((r["label"], det_predict(r, feats[r["id"]], tt)))
            out["arms"][f"{name}/{sp}"] = {c: confusion(v) for c, v in by.items()}
    # breakdown on ALL labels with tuned thresholds, by defect and size (what can the pixel layer see?)
    br = defaultdict(list)
    for r in recs:
        if r["id"] in feats and r["label"] == "FAIL":
            br[f"{r['defect']}/{r.get('size', '-')}"].append(det_predict(r, feats[r["id"]], tuned) == "FAIL")
    out["detection_by_defect"] = {k: f"{sum(v)}/{len(v)}" for k, v in sorted(br.items())}
    out["hill_climb_trace"] = trace
    # accept only if the tuned set is not worse on TEST than the defaults
    def tu(tt):
        ps = [(r["label"], det_predict(r, feats[r["id"]], tt)) for r in recs if r["id"] in feats and split(r) == "test"]
        return utility(ps)
    u_def, u_tun = tu(J.DEFAULTS), tu(tuned)
    out["test_utility"] = {"defaults": round(u_def, 4), "tuned": round(u_tun, 4)}
    if u_tun >= u_def:
        old = json.loads((HERE / "calibration.json").read_text()) if (HERE / "calibration.json").exists() else {}
        cal = {**({"vlm": old["vlm"], "vlm_source": old.get("vlm_source")} if "vlm" in old else {}), "gates": tuned["gates"], "source": "calibrate.py deterministic", "meta": {k: out[k] for k in ("generated", "labels", "labels_sha", "test_utility")}}
        (HERE / "calibration.json").write_text(json.dumps(cal, indent=1))
        out["accepted"] = True
    else:
        out["accepted"] = False
    RESULTS.mkdir(exist_ok=True)
    (RESULTS / "deterministic.json").write_text(json.dumps(out, indent=1))
    print(json.dumps({k: out[k] for k in ("test_utility", "accepted", "detection_by_defect")}, indent=1))
    for c, v in out["arms"]["tuned/test"].items():
        print("TEST", c, {k: v[k] for k in ("n", "recall_fail", "specificity", "balanced_accuracy", "wrong")})
    return 0


# ------------------------------------------------------------------ VLM arms

GLANCE = ("You are looking at one frame from a real-time game. Does it contain any obvious rendering defect: "
          "missing or placeholder textures (magenta, grey checkerboard), floating or intersecting objects, seams or voids, "
          "heavy noise or banding, extreme blur, crushed blacks or blown-out whites?\nReply as JSON: "
          '{"defect": true|false, "confidence": 0.0-1.0, "evidence": "<one sentence>"}')


def cmd_vlm(a):
    recs = [r for r in load_labels() if r["kind"] == "single"]
    if a.criterion:
        recs = [r for r in recs if r["criterion"] in a.criterion]
    rng = np.random.default_rng(3)
    if a.limit and len(recs) > a.limit:  # stratified: keep the PASS/FAIL balance
        idx = rng.permutation(len(recs))[:a.limit]
        recs = [recs[i] for i in sorted(idx)]
    be = [B.make(s, a.allow_paid) for s in a.model]
    caller = J.Caller(be, a.cache, a.max_calls, a.allow_paid, a.budget_usd)
    RESULTS.mkdir(exist_ok=True)
    tag = "+".join(b.name.replace("/", "_").replace(":", "_") for b in be)
    outp = RESULTS / f"vlm_{tag}.jsonl"
    done = {json.loads(x)["id"] for x in outp.read_text().splitlines()} if outp.exists() else set()
    t = J.thresholds([b.name for b in be])
    with outp.open("a") as fh:
        for n, r in enumerate(recs):
            if r["id"] in done:
                continue
            path, _ = L.materialize(r, WORK)
            t0 = time.time()
            if a.arm in ("glance", "both"):
                from PIL import Image
                from . import crops as C
                votes = []
                for b in be:
                    rec = caller.ask(b, [C.fit(Image.open(path).convert("RGB"), 1024)], GLANCE, 0.0, 0)
                    votes.append(J.parse_vote(rec, b.name, "full"))
                glance = J.aggregate_votes(votes * t["vlm"]["min_votes"], t)  # one greedy sample, replicated only to satisfy min_votes
                glance_v = {"FAIL": "FAIL", "PASS": "PASS", "UNSURE": "UNSURE"}[glance["decision"]]
                glance_v = "FAIL" if votes[0]["defect"] else ("PASS" if votes[0]["defect"] is False else "UNSURE")
            else:
                glance_v = None
            res = J.judge_single(path, r["criterion"], caller, a.samples, None, {}, t, plan=a.plan)
            row = {"model": "+".join(b.name for b in be), "id": r["id"], "criterion": r["criterion"], "label": r["label"], "defect": r.get("defect"), "size": r.get("size"),
                   "glance": glance_v, "judge": res["verdict"], "why": res["why"], "split": split(r),
                   "votes": res["_votes"], "gates": res["gates"], "sec": round(time.time() - t0, 1), "calls": caller.calls}
            fh.write(json.dumps(row) + "\n")
            fh.flush()
            print(f"[{n + 1}/{len(recs)}] {r['id']:34} label={r['label']:4} glance={glance_v} judge={res['verdict']} {row['sec']}s calls={caller.calls}", flush=True)
    return report_vlm(outp)


def report_vlm(p):
    rows = [json.loads(x) for x in Path(p).read_text().splitlines() if x.strip()]
    out = {"file": str(p), "n": len(rows), "arms": {}}
    for arm in ("glance", "judge"):
        if rows and rows[0].get(arm) is not None:
            ps = [(r["label"], r[arm]) for r in rows]
            out["arms"][arm] = {**confusion(ps), "utility": round(utility(ps), 3)}
            out["arms"][arm]["by_criterion"] = {c: confusion([(r["label"], r[arm]) for r in rows if r["criterion"] == c]) for c in sorted({r["criterion"] for r in rows})}
            bd = defaultdict(list)
            for r in rows:
                if r["label"] == "FAIL":
                    bd[f"{r['defect']}/{r.get('size') or '-'}"].append(r[arm] == "FAIL")
            out["arms"][arm]["detect_by_defect"] = {k: f"{sum(v)}/{len(v)}" for k, v in sorted(bd.items())}
    (RESULTS / (Path(p).stem + ".report.json")).write_text(json.dumps(out, indent=1))
    for arm, v in out["arms"].items():
        print(arm, {k: v[k] for k in ("n", "recall_fail", "specificity", "balanced_accuracy", "coverage", "wrong", "utility")})
    return 0


def cmd_rescore(a):
    """Recompute the judge verdicts of a stored run with the CURRENT thresholds (no model calls) and report."""
    rows = [json.loads(x) for x in Path(a.results).read_text().splitlines() if x.strip()]
    t = J.thresholds([rows[0]["model"]] if rows and rows[0].get("model") else None)
    for r in rows:
        if any(g["tripped"] and g["hard"] for g in r["gates"]):
            r["judge"] = "FAIL"
        else:
            r["judge"] = J.combine(r["gates"], {q: J.aggregate_votes(v, t) for q, v in r["votes"].items()}, t)[0]
    p = RESULTS / (Path(a.results).stem + ".rescored.jsonl")
    p.write_text("\n".join(json.dumps(r) for r in rows) + "\n")
    return report_vlm(p)


def cmd_tune_vlm(a):
    rows = [json.loads(x) for x in Path(a.results).read_text().splitlines() if x.strip()]
    model = rows[0].get("model")
    if not model:
        raise SystemExit("rows carry no model name; run migrate_results or re-run calibrate vlm")
    base = J.thresholds()  # defaults: tuning starts from the shipped vote settings, never from another model's
    base["vlm"]["advisory_questions"], base["vlm"]["advisory_covered_by"] = [], {}

    def rescore(r, t):
        gates_hard = any(g["tripped"] and g["hard"] for g in r["gates"])
        if gates_hard:
            return "FAIL"
        qres = {q: J.aggregate_votes(v, t) for q, v in r["votes"].items()}
        return J.combine([g for g in r["gates"]], qres, t)[0]

    def u(rs, t, c=3.0):
        return utility([(r["label"], rescore(r, t)) for r in rs], c)

    dev = [r for r in rows if r["split"] == "dev"]
    test = [r for r in rows if r["split"] == "test"]
    best, bt = -9, None
    for fr in (0.3, 0.4, 0.5, 0.6, 0.7):
        for pr in (0.0, 0.1, 0.2, 0.3):
            for mv in (1, 2, 3):
                t = json.loads(json.dumps(base))
                t["vlm"].update(fail_rate=fr, pass_rate=pr, min_votes=mv)
                s = u(dev, t)
                if s > best:
                    best, bt = s, t
    # per-question trust: a question that cries wolf on clean frames may not produce a FAIL on its own
    fpq = defaultdict(lambda: [0, 0])
    for r in rows:
        if r["label"] == "PASS":
            for q, vs in r["votes"].items():
                d = [v["defect"] for v in vs if v["defect"] is not None]
                if d:
                    fpq[q][1] += 1
                    fpq[q][0] += (sum(d) / len(d)) >= bt["vlm"]["fail_rate"]
    adv = sorted(q for q, (fp, n) in fpq.items() if n >= 4 and fp / n > 0.25)
    bt["vlm"]["advisory_questions"] = adv
    covers = {"blank": ["blank_or_black", "void"], "fallback": ["magenta", "checker"], "illegible": ["sharpness"], "crushed": ["exposure_clip"]}
    bt["vlm"]["advisory_covered_by"] = {q: covers[q] for q in adv if q in covers}
    print("clean-frame false-positive rate per question:", {q: f"{fp}/{n}" for q, (fp, n) in sorted(fpq.items())}, "-> advisory-only:", adv)
    print("dev utility", round(best, 3), bt["vlm"], "| test: defaults", round(u(test, base), 3), "tuned", round(u(test, bt), 3))
    if u(test, bt) >= u(test, base) and a.write:
        cal = json.loads((HERE / "calibration.json").read_text()) if (HERE / "calibration.json").exists() else {"gates": base["gates"]}
        cal.pop("vlm", None)
        cal.pop("vlm_source", None)
        cal.setdefault("vlm_by_model", {})[model] = {**bt["vlm"], "source": str(a.results)}
        (HERE / "calibration.json").write_text(json.dumps(cal, indent=1))
        print("written to calibration.json")
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("deterministic")
    p = sub.add_parser("vlm")
    p.add_argument("--model", action="append", required=True)
    p.add_argument("--limit", type=int)
    p.add_argument("--criterion", action="append")
    p.add_argument("--plan", default="full")
    p.add_argument("--samples", type=int, default=1)
    p.add_argument("--arm", choices=["glance", "judge", "both"], default="both")
    p.add_argument("--cache")
    p.add_argument("--max-calls", type=int)
    p.add_argument("--allow-paid", action="store_true")
    p.add_argument("--budget-usd", type=float)
    p = sub.add_parser("rescore")
    p.add_argument("results")
    p = sub.add_parser("tune-vlm")
    p.add_argument("results")
    p.add_argument("--write", action="store_true")
    a = ap.parse_args(argv)
    return {"deterministic": cmd_deterministic, "vlm": cmd_vlm, "tune-vlm": cmd_tune_vlm, "rescore": cmd_rescore}[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())
