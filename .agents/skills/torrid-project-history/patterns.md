# TORRID Patterns — Methods Established So Far

Script and file names are as reported in the conversation; confirm them in the repo.

## Unreal Import Fidelity (any 3D model)
**When to use**: every model entering Unreal, and whenever something looks worse in game than in Blender.
**How**: reference inspection → Blender preparation → export check → Unreal import with full-precision UVs and tangents → round-trip export and numeric compare → material and texture verification → screen-coverage measurement → animation verification → packaged gameplay capture against the previous build. Use the project skill `unreal-import-fidelity`.
**Trade-offs**: numeric passes prove transfer, not appearance; lighting and shading still need eyes. Preloading costs load time and memory.

## Native Asset Import (static props)
**When to use**: generated or sculpted detail props.
**How**: native static mesh, dedicated material, original colour/normal/metallic/roughness maps, original UVs. Never fold into procedural city batches or sample colour per vertex.
**Trade-offs**: more draw calls and materials; preserves source flaws too.

## Matched-Camera Criticism Loop
**When to use**: all visual changes.
**How**: fix camera positions; capture before; build variants in Blender; capture each in Unreal; write a critique; keep one, retain rejects; repeat in the packaged build; log to the dashboard. Threshold used: mean RGB difference under 4 of 255 between editor and package.
**Trade-offs**: slow per change; moving NPCs can spoil a frame unless the test clock is synchronised.

## Texture Residency Assurance
**When to use**: hero assets viewed up close (hands, faces, merchandise, automata).
**How**: request full mips for equipped or nearby hero materials, retry incomplete requests, resolve on arrival, log resident mip count; wait for complete shader maps before capture; check rendered pixels, not just load reports.
**Trade-offs**: ~213–288 MiB per hero character; 0.6–1.7 s extra setup; first shader compile can take minutes.

## Fal-to-Game Hero Asset
**When to use**: reusable close-up pieces worth paying for.
**How**: 2K concept on fal → image-to-3D (TRELLIS.2 or Rodin) → Blender cleanup, separation of moving parts, material rebuild by region, relief and normals, 4K bake → rig → import fidelity workflow. Keep generation records and originals so variants need no new charge.
**Trade-offs**: single-view references force interpretation of hidden surfaces; billing figures sometimes never return.

## Clockwork Automaton
**When to use**: any machine in Vey.
**How**: give it a municipal job, a dependent resident, a schedule, a sound and a player interaction; build an internal assembly (winding shaft, gear pair with real tooth counts, crank, rod, crosshead, spring, mounts) driven from one shaft position; simulate kinematically in small substeps; add an inspection view with removable casing.
**Trade-offs**: kinematic, not physical; triangle cost needs reduced meshes for swarms.

## NPC Production
**When to use**: named residents and principals.
**How**: identity brief → fal portraits → body prep → landmark facial registration → local geometry refinement → material bake → rig → performance → import → approval in the packaged game at conversation distance.
**Trade-offs**: expensive per character; tiers proposed but unprofiled.

## Wearable Clothing
**When to use**: all principal characters.
**How**: closed base body; separate skinned boots, legwear, coat, belt, scarf or cape; secondary-motion controls; cloth grid for hanging panels solved with thigh collision; test on curbs and at several frame rates.
**Trade-offs**: collision results describe proxies; upper garments still follow the skeleton.

## Player Character Rig
**When to use**: playable characters.
**How**: 64-bone body plus 51-bone first-person rig sharing hand geometry; visible legs; upper-body blending over locomotion; foot IK outdoors; check handedness agrees between views.
**Trade-offs**: expressive interactions exist only on the first-person rig.

## Blender Blending
**When to use**: joining new geometry or materials to existing surfaces (eyelids, hairlines, fabric, weathering).
**How**: sample neighbouring texture into the new piece, transfer normals, taper thickness at the join, layer masks and vertex colour. Accept only if it looks good in motion in Unreal.
**Trade-offs**: can blur edges that should stay crisp; keep seams and mechanical joints sharp.

## Building Generation
**When to use**: new streets and landmark sets.
**How**: write a design brief (storeys, bays, depth, roof family, frontage family, trade, name); generate deterministically into a new edition; validate interior routes; export modules for reuse.
**Trade-offs**: shared rectangular structure and rear stairs show; needs hand-made landmarks and irregular parcels.

## Water-Logic Worldbuilding
**When to use**: any new place, object, machine or quest.
**How**: ask what water scarcity does to it; let ornament encode history; give a practical reason plus one unexplained note.
**Trade-offs**: none noted; it is the owner's stated definition of creativity.

## Agent Swarm with Integrator
**When to use**: passes with separable parts (architecture / interiors / streets; anatomy / cloth / motion; eyes / face / skin).
**How**: three parallel agents on disjoint areas; one integrator handles paid generation, engine integration, review and tests.
**Trade-offs**: integration and verification remain serial.

## Sound Replacement
**When to use**: any effect or ambience.
**How**: inventory, group, generate on ElevenLabs, master, install, record Unreal's mixer and correlate with source, listen and revise, layer variations locally, keep originals, verify speech and music unchanged.
**Trade-offs**: free queue stalls; keep a generation history to avoid paying twice.

## Voice Production
**When to use**: every spoken line.
**How**: Fish Audio only; quote first; log credits against the allowance; convert to game format; drive facial animation from the recording; embed audio in the Blender performance file.
**Trade-offs**: 244 credits left of the authorised 1,000.

## Backup and Release
**When to use**: after each verified pass.
**How**: commit and push source to `dylandlr/torrid`; upload binaries as a GitHub Release with SHA-256; test the restore tool against the public download; keep secrets, saves, billing records and packaged builds local.
**Trade-offs**: repo is public; releases are capped at 2 GiB per file.

## Disk-Constrained Packaging
**When to use**: free space under ~10 GiB.
**How**: ask before clearing test frames or retiring packages; check for saves and linked folders; hard-link unchanged cooked archives; fall back to the editor launcher.
**Trade-offs**: no standalone package for that pass.

## Honest Pass Report
**When to use**: end of every pass.
**How**: what changed, how to see it, verification table, spend, what was not verified, what is still below AAA, next priorities.
**Trade-offs**: none; the owner relies on it.
