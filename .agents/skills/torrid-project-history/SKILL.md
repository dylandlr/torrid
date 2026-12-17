---
name: torrid-project-history
description: "Project history and standing direction for TORRID — The Last Rain, the Unreal Engine 5 / Blender / fal single-player RPG set in the city of Vey. Use before planning or doing any Torrid work, when asked what has been built, decided, tried or rejected so far, when choosing providers or spending credits, when importing 3D assets into Unreal, or when you need world, character, district, build or pipeline names."
---

<!-- argument-hint: [topic, build name, character, district, pipeline, or chapter number] -->

# TORRID — Project History So Far
**Source**: one long ChatGPT/Codex working session ("Create a AAA single-player RPG") | **Size**: ~53,000 words of conversation | **Chapters**: 12 | **Generated**: 2026-12-16 | **Updated**: 2026-12-17 (Old Chimes / Orso Moth pass)

## How to Use This Skill

- **Without arguments** — read the standing rules and current state below before touching the project.
- **With a topic** — e.g. `hands`, `cicadas`, `Fish Audio budget`, `Six Islands`; find it in the Topic Index and read that chapter first.
- **With a chapter** — `ch07` loads that phase of the history.
- **Before importing any model** — read [ch10](chapters/ch10-hands-and-import-fidelity-skill.md) and [patterns.md](patterns.md).

**Trust level.** Everything here is what the previous agent *reported* in chat. Numbers, file names and commit hashes were not checked against the repository when this skill was written. Treat it as the owner's account of events and verify against `AGENTS.md`, the repo and the build reports before relying on a specific figure. The conversation carries no dates; order is the only timeline.

---

## Standing Rules (the owner's direction, most binding first)

1. **Goal.** A single-player RPG of triple-A quality in Unreal Engine 5 (reported as 5.9) with Blender and fal. The goal is still open; every report ends with "not AAA yet". Do not declare it reached.
2. **Quality benchmark.** The Kevin Ngo reference video (X post, later two r/singularity links) sets world scale, texture quality, layered architecture and atmosphere. It is recorded in the project's art direction guide.
3. **Provider split — do not mix.**
   | Work | Provider |
   |---|---|
   | Voices, dialogue, lip-sync audio | **Fish Audio only** ("dont forget this again") |
   | Sound effects, Foley, ambience | **ElevenLabs** |
   | Generated images, textures, image-to-3D | **fal** |
   | Modelling, rigging, material blending, animation | **Blender** |
   | Runtime, simulation, validation | **Unreal Engine 5** |
   Never use fal for voice. The rule lives in the project's `AGENTS.md`.
4. **Spend like an art director.** "Really think about what you spend money on. They should come off like hand crafted." Buy reusable, close-up assets; build architecture, mechanisms, signage and animation locally. Quote before paid generation and keep a ledger.
5. **What you see in Blender is what the game must show.** Imports that look worse in Unreal are a defect to fix before making more assets. Use the `unreal-import-fidelity` project skill for every model.
6. **Stay in the world.** Vey is an arid, water-starved, steampunk-retro city: Fallout and Dishonored's mix of advanced technology with retro, "a steampunk version of cyberpunk", painterly look matching the trailer. Light, drought-tolerant vegetation, dust, salt. No generic modern glass towers or empty plazas. Magic is cryptic and tied to nature, like Dishonored's whale bones.
7. **City building.** Dishonored-style districts; New York/Tokyo housing over shopfronts; Tokyo building density; every storefront has a unique name, typography and layout; do not reuse too many prebuilt assets; creative additions must be "grounded by some logic".
8. **Characters.** Clothing is separate geometry worn over a body, never melded into the rig. Proper skeletons, first-person hands and legs, real facial anatomy.
9. **Automata are real machines.** Cicadas are true insect size, fly in swarms, and have simulated internal clockwork. Every automaton has a job, a routine and people who depend on it.
10. **Use Blender blending** for textures and objects when it looks good, judged in motion inside Unreal; keep deliberate seams and mechanical edges crisp.
11. **Use an agent swarm** for parallel work (typically three agents) with one integrator.
12. **Save everything to GitHub** (`dylandlr/torrid`, public) after verification. Binaries go in GitHub Releases, not paid Git LFS.
13. **Never delete what may be needed.** Ask before retiring builds or frames; the owner's last answer was to keep all packages. Player saves are always backed up and checksum-verified.
14. **Honest reporting.** Every pass ends with what is still short of AAA and what was not verified. Keep doing this.

**Open security item:** a fal API key was pasted into the original chat. The agent asked many times for it to be rotated; no rotation was ever confirmed. Raise it.

---

## Current State at End of Conversation

- **In progress (uncommitted):** the Old Chimes AAA district pass. The fishmonger Orso Moth (Moth Salt Fish stall) has his body, oilskin apron and 15-second counter gestures built and imported into `Content/Workshop/Moth`; he is not yet placed in the game. The rest of the four-part brief is not started. The ChatGPT session stopped at its usage limit. See ch12.
- **Latest committed build:** Westgate, commit `f3453c3` (standalone Windows, 4K launchers for Brine and Marl). Previous packages kept: Silk, Loom, Flax, Enamel, Nine Wells, Sluice, Canopy, Mercer, Rill, Inlay, Oriel, Relay, Nacre, Glint, Gesso and the original main game `Torrid.exe`.
- **Two tracks exist.** The original story game (*The Last Rain*, Six Wards, Six Islands) and the newer "Ash Stairs" development city (Greater Vey, 16 tram districts) where all recent quality work lands. They are not yet merged; character choice, wardrobe and several investigations are per-visit only.
- **Playable leads:** Brine (lift mechanic) and Marl (canal surveyor): 64-bone bodies, 38 facial controls, 4K materials, shared first-person hands built from the owner's hand asset.
- **Audio:** 106/106 sound effects replaced via ElevenLabs; 233 speech recordings and 7 music tracks protected.
- **Budgets (reported, unreconciled):** first fal $50 fully spent; second fal $50 has roughly $12–13 of estimated spend recorded, several TRELLIS.2 jobs never returned a charge; Fish Audio 756 of 1,000 authorised credits; ElevenLabs 4,654 credits.
- **Hardware and limits:** RTX 5070, Ryzen 5 9600X, Windows. Free space on C: has repeatedly fallen to a few GiB and blocks packaging.

**Owner's current brief (ch12):** finish Old Chimes first, starting with Orso Moth, then the counter and market life, the skyline, and a five-minute benchmark route from Tram 02, all before any citywide rollout. No new spending is authorised.

**Agent's priorities as of Westgate:** (1) background NPC quality, (2) architectural repetition in distant towers and rooflines, (3) environmental storytelling in markets — permanent vendors, clutter, dust, repair work, carts.

---

## Core Working Models

- **Vertical slice, then widen.** Prove one asset category end to end (prop, automaton, NPC, hand), then roll the pipeline across the city. Do not multiply an unproven approach.
- **Matched-camera criticism loop.** Blender study → Unreal capture → critique → revise → packaged build, always from the same cameras, with rejected variants kept. The live production dashboard records it.
- **Three separate comparisons.** Concept art vs Blender, Blender vs Unreal editor, editor vs packaged game. A low editor-vs-package RGB difference proves build consistency only, not fidelity to the artwork.
- **Where quality is lost** (found so far): vertex-colour conversion instead of native meshes; discarded normal/roughness maps; wrong material substitution; texture streaming holding low mips; deferred shader compilation; fitting that deforms source geometry; grime layers over artist colour; camera pose hiding detail; scene lighting.
- **Water explains everything.** New districts, machines and quests are justified by scarcity: rationing, pressure mains, condensers, dew fans, fraud at the meters, the lost orchard, the old mine.
- **Tiered detail.** Hero assets get 4K maps and full geometry; crowds and distance need LODs and budgets (hero character ≈ 213–288 MiB of textures; review threshold 2.4M triangles per district arrival).

---

## Chapter Index

| # | Phase | Key content |
|---|-------|-------------|
| [ch01](chapters/ch01-origin-and-first-vertical-slice.md) | Origin and first vertical slice | Brief, premise, first $50, The Last Rain |
| [ch02](chapters/ch02-ui-voices-and-combat.md) | UI, recast voices, combat | Dark UI, Supertonic recast, rain fix, The Ninth Bell |
| [ch03](chapters/ch03-city-expansion-wards-and-islands.md) | Six Wards and Six Islands | Lore, districts, residents, vehicles, gangs, quests |
| [ch04](chapters/ch04-art-direction-reset-and-ash-stairs.md) | Art direction reset | Theme correction, arid steampunk rules, 262-task plan, Ash Stairs |
| [ch05](chapters/ch05-import-quality-and-city-passes.md) | First import fix and city passes | 12-prop fix, One Litre Short, The Dry Season |
| [ch06](chapters/ch06-automata.md) | Automata | Cicadas, Heron, Gleaner, Owl, Mole, Listener, Carillon, Copper Works |
| [ch07](chapters/ch07-npc-building-and-animation-pipelines.md) | NPC, building, animation pipelines | Sef and Mara, Salt Exchange, wearable clothing, player rig |
| [ch08](chapters/ch08-brine-and-marl-character-fidelity.md) | Brine and Marl | Anatomy, face, eyes, hair, 4K materials, builds Bell → Ochre |
| [ch09](chapters/ch09-dashboard-audio-github-storage.md) | Production infrastructure | Dashboard, ElevenLabs replacement, GitHub, storage |
| [ch10](chapters/ch10-hands-and-import-fidelity-skill.md) | Hands and import fidelity skill | Owner's hand asset, Rill → Gesso, the eight-stage workflow |
| [ch11](chapters/ch11-environment-builds-and-open-work.md) | Late environment builds and open work | Nine Wells → Westgate, markets, open issues |
| [ch12](chapters/ch12-old-chimes-district-and-orso-moth.md) | Old Chimes district pass (in progress) | Four-part brief, Orso Moth, Moth tools, uncommitted repo work |

## Topic Index

- **AGENTS.md / standing instructions** → ch08, ch09
- **Agent swarm** → ch04, ch05, ch08
- **Animation pipeline, gait, foot IK** → ch07, ch08
- **Ash Stairs / Greater Vey / tram districts** → ch04, ch05, ch11
- **Automata (cicada, Heron, Gleaner, Owl, Mole, Listener, Carillon, Crick, Nib, Sedge)** → ch04, ch05, ch06
- **Blender blending** → ch08
- **Brine and Marl** → ch08, ch10
- **Budget and spend (fal, Fish Audio, ElevenLabs)** → ch01, ch04, ch09, cheatsheet
- **Build names** → glossary, ch11
- **Building generator / Salt Exchange** → ch07
- **Clothing (wearable, simulated)** → ch07, ch08
- **Combat (The Ninth Bell)** → ch02
- **Dashboard (live production room)** → ch09
- **Disk space** → ch03, ch08, ch09
- **Faces, eyes, hair, skin** → ch08
- **fal key exposure** → ch01, cheatsheet
- **Gangs (Gilt Crows, Tide Hounds)** → ch03
- **GitHub and releases** → ch09, ch10
- **Hands (first-person)** → ch04, ch10
- **Import fidelity** → ch05, ch10, patterns
- **Lore, premise, endings** → ch01, ch03
- **Markets, Dew Fan, Water Dockets** → ch11, ch12
- **Old Chimes / Moth Salt Fish / Orso Moth** → ch11, ch12
- **NPC pipeline and tiers** → ch07, ch12
- **Quests and investigations** → ch03, ch04, ch05, ch11
- **Reference videos** → ch04, ch05
- **Sound effects (ElevenLabs)** → ch09, ch12 (Soundstage)
- **Story bible draft (VeyStory)** → ch12
- **Texture streaming / mip residency** → ch08, ch10, ch11
- **UI direction** → ch02
- **Vehicles (steam cabs, launches)** → ch03, ch06
- **Voices (Kokoro → Supertonic → Fish Audio)** → ch01, ch02, ch07, ch08

## Supporting Files

- [glossary.md](glossary.md) — people, places, machines, builds and terms
- [patterns.md](patterns.md) — the pipelines and working methods that were established
- [cheatsheet.md](cheatsheet.md) — decision rules, thresholds, budgets, do-not-repeat list

---

## Scope & Limits

Covers the conversation up to the point the ChatGPT session hit its usage limit during the Old Chimes pass (ch12). Repo state was checked directly only for ch12. It does not include anything done in the repository afterwards, the contents of `AGENTS.md`, or the many images and videos the conversation linked (they were not readable). Roughly 270 inline images were referenced and none were seen. Some build-to-release name pairings (for example Glint build with "Tessera" release, Lamplit Row with "Oriel" release) are inferred from order and flagged in the glossary.
