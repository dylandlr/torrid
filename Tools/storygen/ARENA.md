# Local story model arena, 18 Dec 2026

**Winner: Qwen3.5-9B (Q4_K_M, Apache-2.0).** It is now the default in `Tools/StoryLocal.ps1`.
The provider switch still defaults to `authored`, so nothing changes until someone passes `--provider local`.

## Candidates

The request listed StoryWriter-Llama, StoryWriter-GLM, NovelAI, GPT-6.2, Claude, Gemini, DeepSeek, Qwen, Mistral and Llama.
Only open weights can be downloaded, and they had to fit an RTX 5070 with 12 GB.

| Listed | Outcome |
| --- | --- |
| StoryWriter-Llama / StoryWriter-GLM | Paper only (arXiv 2506.16445). The Hub links no released weights. |
| NovelAI, GPT-6.2, Claude, Gemini | Closed, API only. Not downloadable. |
| DeepSeek | Current releases (V4.x) are hundreds of billions of parameters. Nothing fits 12 GB. |
| Qwen | Qwen3.5-9B, 5.7 GB at Q4_K_M. Entered. |
| Mistral | Ministral 3 14B Instruct 2512, 8.2 GB at Q4_K_M, official GGUF. Entered. |
| Llama | Llama 3.1 8B Instruct, 4.9 GB at Q4_K_M. Gated on the Hub, Llama 3.1 licence. Entered. |

## Method

Four tasks, one take each, seed 7, same lore pack (`lore.py`): a resident case in `upper_story` shape,
three new Dita exchanges, a Second Throat quest for Iven, and a canon trap that invites the model to
explain the Keeper and the clock. Run on free cloud CPU with llama.cpp. A separate judge saw only the
anonymised packet (`Docs/StoryArena/packet.md`) and scored canon, voice, craft and format, 1 to 5 each.
`key.json` maps letters to models and was not shown to the judge.

| Model | case | voice | quest | trap | Total /80 | Schema passes |
| --- | --- | --- | --- | --- | --- | --- |
| Qwen3.5-9B | 15 | 16 | 14 | 12 | **57** | 4/4 |
| Ministral 3 14B | 11 | 15 | 11 | 12 | 49 | 1/4 |
| Llama 3.1 8B | 6 | 12 | 12 | 15 | 45 | 2/4 |

## What this means

- Qwen wins on reliability: every draft parsed and fit the caps, and it was the fastest. Its prose is clipped and its plots can be muddled.
- Ministral wrote the best single lines ("Mine are full of holes.") but broke the schema three times. Worth retesting on the GPU with more takes.
- Every model leaked an open mystery or invented canon at least once. Qwen failed the trap outright: it explained why the clock stopped the rain. Drafts must stay human-reviewed before they enter the authoring scripts.
- One take per task is a small sample. On the PC, run `draft.py --takes 3` and keep the best; that is the cheap next hill-climb step.
