# Token budget for Torrid's agent harness

Audit taken 2026-12-22 18:05 UTC, from each Claude session's own usage record
(claude-code-remote `get_session`). Snapshot: `Docs/Agents/token-snapshot-2026-12-22.json`.
Re-rank or diff any time with `python3 Tools/agent/token_ledger.py`.

## What the numbers say

13 Claude sessions, 17-18 Dec (the account hit its weekly limit on 18 Dec ~14:00 UTC and
nothing ran until 22 Dec 18:00 UTC): **$596**, **1,046M cache-read tokens**, 5.4M output tokens.

| Session | Context | Cache read | Output | Cost | Share |
|---|--:|--:|--:|--:|--:|
| Finish the Old Chimes district | 307k | 646M | 4.07M | $321 | 54% |
| Build Project Room (also hosts both hourly sweeps) | 237k | 141M | 0.49M | $119 | 20% |
| Physics pipeline and steam | 329k | 64M | 0.26M | $42 | 7% |
| Main character and heron to AAA | 289k | 49M | 0.12M | $25 | 4% |
| Assess new models | 335k | 56M | 0.19M | $22 | 4% |
| Remove superseded assets | 343k | 21M | 0.06M | $22 | 4% |
| Seven smaller sessions | 131-337k | 70M | 0.22M | $46 | 8% |

Notes:
- Price check: the Project Room's Opus 5 line reproduces to the cent at $5/M input,
  $25/M output, $0.50/M cache read, $6.25/M 5-minute and $10/M 1-hour cache write.
  On that session **cache reads are 61% of cost, 1-hour cache writes 26%, output 10%**.
  So the bill is driven by *how big the context is* times *how many model calls read it*,
  not by what the agents write.
- Every working thread sat at 250-345k tokens of context. Auto-compaction only starts at 384k.
- A thread that did nothing but read history and stand down ("Create the heron models",
  one reply) still reached 201k context and cost $5.09. The fixed preamble (system prompt,
  ~1,000 deferred connector tool names, ~300 skill descriptions, connector instructions,
  project memory) is a large part of that; the rest was the 16 MB history file.
- Workflow/subagent spend may not be inside these per-session figures. Old Chimes ran many
  multi-agent fix and gate rounds, so its real cost is at least $321.
- Not visible from here: Codex (its own OpenAI account) and Remote Control sessions on DylPC
  (DylPC's own Claude login). Both hit their own limits on 17-18 Dec.
- Not sinks: `Docs/ProjectRoom/handoff.json` (4 KB), `LIVE.md` (3 KB).

## Ranked sinks and fixes

1. **Long-lived thread sessions** (~70% of spend). Old Chimes ran 11 fix rounds, 6 gate rounds
   and the DylPC orchestration in one session at ~300k context, roughly 2,000 model calls each
   re-reading it. *Fix:* one phase or round per session. When context passes ~150k or a phase
   ends, write a handoff (done / next / branch / commit) to project memory and ask the
   coordinator for a fresh thread. A fresh thread starts near 100-130k, so the same calls cost
   about half. Delegate wide reading to subagents so only conclusions enter the main context.
2. **Project Room sweeps** (ongoing, the only spend that runs with nobody asking). Both
   scheduled tasks (:04 and :34) deliver into the Project Room thread's own persistent session:
   Opus. Measured on the 22 Dec 18:04 sweep: **every model call re-read 371-382k cached tokens
   (~$0.19 a call)**, and it made one call per thread read (read_thread one at a time, about
   every 2 s), then device_bash, gh api, 4 db_get and the writes: roughly 20 calls, so **about
   $3.5-4.5 a sweep and $170-215 a day at 48 sweeps**, before any output. The same session is
   also doing dyl's live work (the Codex channel), so the sweep and that work bloat each other,
   and a model switch mid-session forced a 160k-token cache rewrite (~$1.60) on the spot. *Fix (needs dyl's OK, scheduled tasks are his):*
   (a) run the sweep in a fresh session each time, not the 237k thread; (b) Sonnet or Haiku,
   not Opus; (c) one sweep an hour, since threads already write their own cards the moment
   they change; (d) `Tools/ProjectRoom/sweep_github.py` gets every repo fact in one call and
   says `"unchanged": true` when nothing moved, so status/handoff writes can be skipped;
   (e) read_thread only for threads whose card is older than their last activity, and issue
   independent reads in one batch. A fresh Sonnet sweep (~100k preamble written once, ~10 calls) is about
   $0.30-0.60 if Sonnet keeps its usual ~40% discount to Opus (check current pricing): **~85-90% less, ~$15-30 a day instead of ~$190**,
   and less again if it runs hourly instead of half-hourly.
   **Done 22 Dec (dyl chose one hourly fresh sweep):** the :04 sweep is off; a fresh-session sweep
   runs at :34 for GitHub, thread cards, live/status and live/agents. Fresh runs cannot reach
   DylPC, so the Project Room thread keeps a 1-4 call channel watch at :34 (Codex channel,
   live/handoff, live/events). Fresh runs use the project's model, so they run on Opus unless
   the project default changes; check the first runs with token_ledger.py.
3. **Fixed preamble per session** (~100-130k before any work). Connectors and plugins nobody in
   this project uses (Vercel, NameCheap, AWS, Malwarebytes, Mermaid, NVIDIA BioNeMo/NVFlare,
   DataRobot, finance, code-modernization, AMD, product-management, Datadog/PagerDuty) still put
   their tool names, skills and instructions into every session and every subagent.
   *Fix (dyl's account settings):* turn off what Torrid does not use. Keep GitHub, ElevenLabs,
   Tripo, Hugging Face, Google Drive/Docs, Claude Docs, Artifacts, Meshy, Figma if used.
4. **Large-file reads.** Memory told threads to read the 16 MB ChatGPT summary first (~4M
   tokens; even one page is ~25k tokens that then rides along on every later call). The
   distilled history skill (`.agents/skills/torrid-project-history`, 12 chapters) covers it.
   Seven generated pages carry single lines of 0.3-62 MB, so one grep hit floods the context.
   *Fixed in this PR:* `.ignore` hides them from ripgrep and Claude's Grep; `CLAUDE.md` points
   at the skill instead of the raw file.
5. **Project memory as a log.** `torrid-production-state.md` was 19 KB of round-by-round notes
   that every thread reads at start; it was compacted on 22 Dec and the old log archived
   (`/mnt/project-files/agents/archive/`). The memory *index* (MEMORY.md, ~11 KB and growing) is
   now the log: it is injected into every session and subagent, and half of it is dated
   play-by-play about the 17-18 Dec usage limits. *Fix (needs dyl's go-ahead):* cut the index to
   one-line pointers (~3 KB) and move the play-by-play into topic files.
6. **Loops without budgets** (hill climb, arena, judge, fix rounds). *Fix:* the budgets below.
7. **Unreal/build logs on DylPC.** *Fixed in this PR:* `Tools/agent/logtail.py` folds repeated
   errors and prints counts, first distinct errors with line numbers, and the tail.

## Loop budgets (set before round 1, stop on them)

| Loop | Rounds | Stop early when | Judge / worker model |
|---|--:|---|---|
| Hill climb (asset gen) | 4 rounds, ≤14 generations | best score improves < 2% for 2 rounds | scorer script first, VLM judge second |
| Arena (N candidates) | N ≤ 3 | one candidate wins every rubric line | Sonnet judges, blind |
| Fix round + gate | 1 round per session | gate count unchanged after a round | gate script; refuter only on new PROVED |
| Critique and revise | 2 rounds | critic finds nothing new | Sonnet critic |
| Sweeps, merges, status | n/a | n/a | Sonnet or Haiku |

Hill climbing on this harness itself: take a snapshot, change one rule, take another snapshot
after comparable work, keep the change only if cost per delivered item fell.

## Codex and Gemini

Codex reads its local, gitignored `AGENTS.md` on DylPC, not `CLAUDE.md`. Copy the CLAUDE.md
lines into that AGENTS.md so Codex skips the same files and uses the same budgets. Codex's own
spend has to be checked in its own dashboard; nothing here can see it.
