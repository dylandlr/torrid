---
name: visual-judge
description: Verify Torrid renders and in-engine captures with the VLM visual judge instead of eyeballing them. Use before claiming any visual obligation (fallback materials, floating or seams, exposure, resolution, skyline/district look, NPC variety) is met, and when comparing a capture against a previous one.
---

# Visual judge

Tool: `Tools/visual_judge/` (Python, numpy + Pillow; run from `Tools/`). Full design, calibration numbers and costs: `Docs/VisualJudge.md`.

## When to use it
- You produced a render or a packaged capture and are about to say it looks right. Run the judge first.
- You have a matched-camera before/after pair. Run `compare` or `check --ref`.
- A contract obligation of kind human_judgment or a visual empirical one needs evidence (`criteria` lists them with their contract ids).

It is advisory. It never replaces the owner on human_judgment items (the contract caps those at TESTED_ONLY) and its reports always say `claims_aaa: false`. Do not write "AAA" or "accepted" off a judge verdict.

## Commands
```
cd Tools
python -m visual_judge.judge criteria                       # criteria, contract ids, what is not visual
python -m visual_judge.judge check CAPTURE.png [--ref BASE.png]       # pixel gates only, no model, free
python -m visual_judge.judge judge CAPTURE.png --criterion render_defects --model openai:qwen3-vl-8b@http://localhost:8080/v1
python -m visual_judge.judge compare BEFORE.png AFTER.png --criterion overall_improvement --model ...
python -m visual_judge.judge sequence f01.png f02.png f03.png --criterion motion_pop --model ...
```
Always run `check` first. A tripped hard gate (blank, magenta or checker fallback, void) is a FAIL and the model is not called.

## Rules for using the answer
1. Verdicts are PASS, FAIL or UNSURE. UNSURE means samples, views or models disagreed. Treat it as not verified and look at the evidence field and the cropped region, or escalate to dyl. Do not retry until it flips.
2. A PASS means "no defect seen in these views", not "no defect". Small objects need the deep scan: `--plan full+grid`.
3. Give matched cameras. With `--ref` the judge also reports camera drift, and if the camera differs the pixel diff is meaningless.
4. Use at least two different model families for anything you will cite as evidence (`--model` twice). One model flagging alone is demoted to UNSURE.
5. Never use `--model mock` for a verdict. It exists for tests.
6. Paid backends (`anthropic:`, Hugging Face router) need `--allow-paid` and dyl's approval of the estimate in `Docs/VisualJudge.md`. Local servers (llama.cpp, Ollama, vLLM, LM Studio, Lemonade) are free.
7. Save the JSON report with `--out` next to the capture. Quote the `why`, the gates tripped and the evidence, not just the verdict.
8. Add every accept or reject dyl gives you on a capture to `Tools/visual_judge/owner_labels.jsonl` (schema in `build_labelled_set.py`). Those are the only labels that calibrate toward dyl's taste.

## Improving the judge (loop)
`python -m visual_judge.calibrate deterministic` re-tunes pixel gates on the labelled set with a dev/test split and keeps the change only if the test split does not get worse. `calibrate vlm --model ...` scores the full pipeline against a single-glance baseline. `calibrate tune-vlm results/<run>.jsonl --write` re-tunes the vote thresholds from stored votes without new model calls. Never tune on the test split.
