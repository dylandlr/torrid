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

Commands and flags above are from the model pages and not run on DylPC; check them once. The cloud container has no GPU and no model server, so every number below comes from Qwen3-VL-2B-Instruct on four CPU cores.

## Accuracy so far

Labelled set: 205 records in `labels.jsonl`, 169 usable by the pixel layer. 142 are synthetic (a real Old Chimes capture plus a known defect, or a clean control), 63 are real Before/After and editor-versus-package pairs. Labels split by id hash into dev and test. **None of these labels are dyl's own accept or reject calls.** The repo holds none per image, so owner labels start from zero in `owner_labels.jsonl`.

**Pixel layer, test split, after hill-climbing thresholds on dev**

| Check | n | Defects caught | Clean passed | Wrong verdicts |
| --- | --- | --- | --- | --- |
| Editor versus package match (camera shift, tint) | 41 | 100% | 100% | 0 |
| Blur, low resolution, crushed or blown exposure | 17 | 100% | 100% | 0 |
| Render defects (patches, floating, noise) | 26 | 33% | 100% | 12 |

By defect over all labels: magenta fallback 8/8, large checker 4/4 (small 0/4), blur, low-res, crush and blow-out 16/16, camera shift and tint 54/54, large void 2/4. Floating pieces and noise patches: 0/16. That gap is why the VLM is needed.

**VLM, Qwen3-VL-2B-Instruct on CPU, 40 labelled frames (25 defects, 15 clean), full frame, one sample**

| Arm | Defects flagged | Missed | Clean frames flagged | Unsure |
| --- | --- | --- | --- | --- |
| Single glance ("any rendering defect?") | 14 | 11 | 0 | 0 |
| Judge (gates + 7 questions + tuned votes) | 16 | 6 | 0 | 3 |

The judge's lead over the glance is smaller than the design suggests, and most of it comes from the pixel gates (blur, low resolution, exposure), not the model. The 2B model alone cannot see floating pieces (0/4 for both arms), small noise or voids. Before the fix, its "blank" question flagged 6 of 8 clean frames, calling hazy sky and open plazas empty. Calibration found that, made the question advisory-only, and let the deterministic blank and void gates decide that concern. **That fix, and the vote thresholds, were tuned on the same 40 frames, so 0 false alarms is in-sample.** On the held-out half (about 20 frames) utility, defined as right minus 3 times wrong over n, went from 0.11 with the shipped defaults to 0.63 after tuning, but the blank-question fix was derived from all 40 frames, so that half is not clean. Treat all of it as a smoke test, not a guarantee.

Not measured: pairwise comparison and frame sequences (both need more model calls than the CPU run allowed), larger models, ensembles, and agreement with dyl.

## Next steps that change the numbers

1. Run `calibrate vlm` with Qwen3-VL-8B or larger on DylPC (free, after the usage limit lifts Mon 22 Dec 12:00 local), then `tune-vlm --write`.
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
