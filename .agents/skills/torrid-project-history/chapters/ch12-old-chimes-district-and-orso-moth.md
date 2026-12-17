# Chapter 12: Old Chimes as the First AAA District — Orso Moth (in progress)

## Core Idea
After Westgate the owner asked for one district to be finished to AAA quality before anything spreads citywide. Old Chimes was chosen, starting with one person: the proprietor of the Moth Salt Fish stall. The agent built and imported his body, apron and counter gestures, then hit the ChatGPT usage limit. Nothing from this pass is committed yet.

## Where Westgate Ended
- Westgate was committed as `f3453c3` ("Build the Old Chimes water markets and working taps, add a city atlas and verify texture residency"), dated 2026-12-16 in the repo log.
- Its final checks: 34 Old Chimes stalls, 18 local water stations, 1,972 walkable positions around stalls, counter collisions, four clues without duplicates, tap activation, automata regression, 12 matched market cameras, the original crossing comparison and atlas controls. Not verified: physical controller input, full save and reload of the investigation, sustained frame rate.
- Production notes: `Docs/Spindle.md`. "Spindle" is the internal name for this market work (launcher `Visit Spindle.cmd`, code `Spindle.inl`, `SpindleRun.inl`).

## Owner Direction (the four-part brief)
1. **The merchant.** Give the actual Moth Salt Fish stall a persistent named proprietor: individual face, eyes, hair, believable proportions, separate layered clothes, a salt-stiff apron and repaired cuffs. Rig face, hands and body for weighing, wrapping, serving, acknowledging the player and closing up. Give him a daily routine and a relationship with an ice porter. Let a discrepancy in deliveries connect him to Spindle's missing water. Keep the four-trade investigation, G / controller X docket access, saves and taps working.
2. **The counter and the market.** Dress the counter around real work: varied stock levels, scales, brine stains, salt crust, swept paths, patched shade, a delivery cart, refuse, wear and a purposeful clockwork helper. Build morning deliveries, midday trade and evening cleanup. Extend permanent vendors, distinct inventory layouts and relationships with the pear houses, potters and instrument makers. Improve background NPC faces, silhouettes, proportions, hair and garments at gameplay distance.
3. **The skyline.** Break up repeated towers by function, massing, setbacks, window rhythm and roofline. Keep Old Chimes' red municipal cloth, visible bell mechanisms, pale gauges, buried tram tracks, arid dust and painted steampunk look. Make nearby interiors, alleys and roof views coherent.
4. **The benchmark.** Review matched original / Blender / re-export / Unreal captures with `unreal-import-fidelity`. Test motion, material fallback, collisions, prompts, save and reload, frame time, and day and night. Capture a continuous **five-minute gameplay route** from Tram 02 through the merchant, the delivery route, the other trades, the tap and the skyline, and use it as the benchmark before citywide rollout. Follow `AGENTS.md` for provider routing, allowances and backups. **No new spending authorisation is implied.**

## What Was Built Before the Limit
**Orso Moth**, the fishmonger.
- Built on Brine's full-body rig from the Flax sculpt (`Art/Player/Flax/Brine/Sculpt.blend`), so the 64-bone skeleton, hands and 38 facial controls carry over.
- The face was reshaped with one smooth deformation applied to every shape key together, so expressions, hair roots, lids and teeth stay aligned. The import asserts that all 38 morph targets survive.
- The agent's own caveat: the face starts from Brine's sculpt, so how distinct he looks in the street still had to be checked.
- Clothing: a separate **oilskin apron** (`SK_Oilskin`) cut as wide stiffened sailcloth with bound edges, a recessed pocket with a red repair, braces, and studded repairs on the lower sleeves standing in for the repaired cuffs. The legs, boots, coat, sleeves and gloves were reused from Brine's Rigger garments.
- **Counter gestures** (`A_Counter`): 15 seconds, 451 frames at 30 fps, five 3-second actions sharing one resting posture. The arms use two-link analytic reach toward counter targets, with finger curl per action. The brief lists weighing, wrapping, serving, acknowledging and closing up; the transcript does not label which action is which.

**Tools added** (all uncommitted in the repo):
| File | Purpose |
|---|---|
| `Tools/moth_tailor.py` | Blender: fit the face, cut the apron, attach the garments, bake the gestures, export FBX to `Art/Moth/` with SHA-256 digests in `cuts.json` |
| `Tools/moth_look.py` | Matched Cycles renders of the counter and of the returned FBX files (source face, fitted face, work and serve poses, re-export front and back) into `Saved/Studio/Moth/Blender/` |
| `Tools/import_moth.py`, `Tools/ImportMoth.ps1` | Import onto the Brine skeleton in `Content/Workshop/Moth`, reusing the already compiled skin and clothing materials; checks 38 morphs and the 15-second length; writes `Art/Moth/imported.json` |

**State observed on disk (checked directly in the repo):** `Content/Workshop/Moth` contains `SK_Orso`, `SK_Oilskin` and `A_Counter`. The import log contains `MOTH_OK`, and `imported.json` records digests for all three.

## Not Started When the Session Stopped
Placing Orso at the actual stall in game; his routine; the ice porter; the delivery discrepancy; counter dressing and the clockwork helper; morning, midday and evening phases; other vendors; background NPC upgrades; tower variation; the in-engine fidelity review; and the five-minute benchmark capture. No build, no commit, no push.

## Other Uncommitted Work Found in the Repo
These are not described in the conversation export, so their status is unknown:
- **Audio changes** in about 18 source files (`TideAudio.*`, `Harbour.cpp`, `Market.cpp` and others). The agent noticed audio work in progress in the files it needed and said it would keep it separate from the merchant change.
- **`Tools/Soundstage/`**: an offline spatial-audio review and staging tool (audit, build, verify; a `Quay.json` scene). Its README repeats the ElevenLabs rules: reuse existing generation IDs, never resubmit a charged job, and keep provider records local.
- **`Docs/VeyStory/`**: "The Second Throat", a story and world bible marked as development draft 01. It proposes expansions (city scale, global steam industrialisation, receding seas) on top of the established canon and labels those proposals open for revision.

## Key Takeaways
1. Resume from the merchant: put Orso at the Moth Salt Fish stall, then work outward in the order of the brief. Old Chimes is the benchmark for everything citywide.
2. Run `ImportMoth.ps1` again only if the art changes. The current import passed.
3. Before committing, separate the Moth files from the unrelated audio and story work.
4. The ChatGPT session stopped at its usage limit; its stated reset was 21 December 2026.

## Connects To
- **ch08**: Brine's rig and Flax sculpt are the base for Orso.
- **ch10**: the import fidelity workflow this pass must use.
- **ch11**: Westgate, Old Chimes markets and the Water Dockets.
