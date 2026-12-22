# Visual judge

`Tools/visual_judge/` checks renders and in-engine captures with deterministic pixel gates plus a vision-language model (VLM) rubric. Agents call it before saying a visual looks right. Skill: `.agents/skills/visual-judge/SKILL.md`.

It is advisory. Obligations of kind `human_judgment` in the AAA contract stay with the owner, so every report carries `evidence_class: vlm-advisory` and `claims_aaa: false`.

## Why it beats one glance from a general LLM

| Weakness of a glance | What the judge does instead |
| --- | --- |
| Downscales a 1920x1080 frame past small defects | Native-resolution tiles (`--plan full+quad` or `full+grid`) and tiles around the biggest diff against a reference |
| One holistic "any defects?" question | Atomic, defect-seeking yes/no questions per criterion, JSON answer with evidence and a box |
| Hallucinated defects | A claimed defect is re-asked on a tight crop around its own box; if it does not reproduce it is demoted to UNSURE |
| Overconfident single sample | Greedy sample first, extra samples only where it is not a confident "no"; agreement is measured; disagreement is UNSURE |
| Position bias in A/B | Pairs run in both orders; an answer that flips with order is discarded |
| Cannot measure | Reproducible pixel gates run first and veto: blank or void areas, magenta and checker fallback, clipping, sharpness against the reference, camera drift, mean RGB delta (the project's editor-versus-package gate of 4/255) |
| One model's quirks | Repeat `--model` for an ensemble; one model of several flagging alone is not a FAIL |
| Cannot be tuned | Raw answers are cached, so thresholds are re-tuned from stored votes without new calls |

## Criteria (`python -m visual_judge.judge criteria`)

Thirteen rubrics cover the contract's visual obligations: CH-02, CH-03, CH-05, CH-13, EN-04, EN-11, EN-12, EN-13, EN-14, EN-17, EN-18, FP-03, FP-11, FP-12, FP-16, FP-19, FP-20, plus CH-09 for frame sequences. CH-16, EN-15, AU-07 and FP-17 are not visual and the tool says so. Stills cannot prove motion quality, so the sequence check only catches pops and non-contact.

## Models

Backends (`--model`, repeatable): any OpenAI-compatible server (llama.cpp `llama-server`, Ollama, vLLM, LM Studio, Lemonade, the Hugging Face router), `hf:<repo>` in-process, `anthropic:<model>` (paid), and `mock` (tests only).

Recommended local model: Qwen3-VL (2B, 4B, 8B and larger; GGUF builds exist for llama.cpp and Ollama). On DylPC, with a GPU:

    ollama run qwen3-vl:8b                      # then --model openai:qwen3-vl:8b@http://localhost:11434/v1

Commands and flags above are from the model pages and not run on DylPC; check them once. The cloud container has no GPU, so the first run used Qwen3-VL-2B on four CPU cores. The second ran on DylPC through Ollama with `qwen3-vl:8b-instruct`.

## Accuracy so far

Labelled set: 205 records in `labels.jsonl`, 169 usable by the pixel layer. 142 are synthetic (a real Old Chimes capture plus a known defect, or a clean control), 63 are real Before/After and editor-versus-package pairs. Labels split by id hash into dev and test. **None of these labels are dyl's own accept or reject calls.** The repo holds none per image, so owner labels start from zero in `owner_labels.jsonl`.

**Pixel layer, test split, after hill-climbing thresholds on dev**

| Check | n | Defects caught | Clean passed | Wrong verdicts |
| --- | --- | --- | --- | --- |
| Editor versus package match (camera shift, tint) | 41 | 100% | 100% | 0 |
| Blur, low resolution, crushed or blown exposure | 17 | 100% | 100% | 0 |
| Render defects (patches, floating, noise) | 26 | 33% | 100% | 12 |

By defect over all labels: magenta fallback 8/8, large checker 4/4 (small 0/4), blur, low-res, crush and blow-out 16/16, camera shift and tint 54/54, large void 2/4. Floating pieces and noise patches: 0/16. That gap is why the VLM is needed.

**VLM, single glance versus the full judge, same labelled frames, full-frame view, 1 to 2 samples**

| Model | Frames | Arm | Defects flagged | Wrong verdicts | Unsure | Clean frames flagged |
| --- | --- | --- | --- | --- | --- | --- |
| Qwen3-VL-8B (Ollama, DylPC, run by dyl) | 88 (56 defects, 32 clean) | Glance | 29 of 56 | 27 | 0 | 0 |
| | | Judge | 39 of 56 | 12 | 6 | 1 |
| Qwen3-VL-2B (CPU, cloud) | 40 (25 defects, 15 clean) | Glance | 14 of 25 | 11 | 0 | 0 |
| | | Judge | 16 of 25 | 6 | 3 | 0 |

"Wrong" means a defect passed or a clean frame failed. UNSURE is an abstention, not an error. On the 8B model the judge wrongly passes 12 defects against 27 for the glance. Detection by defect with the 8B model, judge versus glance: magenta and checker patches 16/16 versus 16/16, blur 4/4 versus 3/4, low resolution 4/4 versus 0/4, void patches 7/8 versus 5/8, noise 4/8 versus 4/8, floating pieces 2/8 versus 0/8, crushed shadows 0/4 versus 0/4 (all four UNSURE), blown highlights 2/4 versus 1/4.

What this does and does not show:
- A real part of the lead comes from the pixel gates (blur, low resolution, exposure warnings). The model-only gain is smaller and shows up on void patches.
- Neither model sees floating pieces. That needs a bigger model, the `full+grid` deep scan, or real defect captures to tune against.
- Vote thresholds and the list of advisory-only questions are per model. The 2B model needed its "blank" question demoted (6 of 8 clean frames flagged), so that setting is tuned in-sample on 40 frames. The 8B model flagged 0 of 16 clean frames on that question, and tuning did not beat the defaults on the held-out half (0.42 against 0.47), so it keeps the defaults.
- The frames are synthetic defects on real captures. Crude patches are easier than real defects in one direction and harder in another, so these numbers say whether the pipeline works, not how often it will be right on the game.

Not measured: pairwise comparison and frame sequences with a real model, the `full+quad` and `full+grid` deep scans, ensembles, and agreement with dyl.

## Next steps that change the numbers

1. Run `calibrate vlm --plan full+quad` on DylPC, and `judge compare` on a few before/after pairs, then a second model for the ensemble.
2. Record dyl's accept or reject calls on real captures in `owner_labels.jsonl` as they happen. Only those calibrate toward dyl's taste.
3. Add real defect captures (the known floating and sliding candidates in FP-11 and EN-17) to the set, since synthetic patches are crude.

## Paid-API estimate (no spend yet; needs dyl's OK)

Calls are about 1,100 input tokens (1024 px frame plus prompt) and 80 output tokens. From the Anthropic pricing page, about $0.10 per million input and $0.50 per million output for Haiku 5.5, and about $2 and $10 for Sonnet 5.5. The page text did not parse cleanly, so check it before approving.

| Job | Calls | Haiku 5.5 | Sonnet 5.5 |
| --- | --- | --- | --- |
| One capture, `full+quad`, 5 questions | about 40 | about $0.006 | about $0.12 |
| Calibration run like the one above | about 200 | about $0.03 | about $0.60 |
| 100 captures in a review pass | about 4,000 | about $0.60 | about $12 |

`--allow-paid` and `--budget-usd` are required for any paid backend.
