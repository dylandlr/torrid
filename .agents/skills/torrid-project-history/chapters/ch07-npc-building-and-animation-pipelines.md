# Chapter 7: NPC, Building, Animation and Player-Character Pipelines

## Core Idea
Four reusable pipelines were stood up in quick succession: NPC production, building generation, animation, and the player character. Fish Audio arrived as the voice provider. The owner's critique of Sef's walk forced the rule that clothing is worn, not melded.

## Owner Direction
- "Now create a pipeline for creating high quality NPCs too which meet the triple A quality we want."
- "Now create a building plan and creation pipeline which will create diverse sets and singular buildings, modules and more. Then create a pipeline for triple A quality animations. I'm also adding Fish Audio MCP to our Codex CLI."
- Fish Audio allowance: "you can use 1000 credits to start."
- "Sef walking does not look triple A quality. Fix this in the pipeline and then continue creating more content."
- "The biggest issue is the 3D models need proper rigging and the clothing needs to be separated from the skeleton rig and be worn rather than melded. Use fal to generate anything you need."
- "We need much better 3D modeling and skeleton rigging here. Establish the pipeline like we did for NPCs … including our own character and first person hand animations, legs, etc. Use fal to generate new body rigs if needed."

## 1. NPC Pipeline (first subjects: Sef Linn and Mara)
Stages: identity design → fal reference portraits → body preparation (unrigged GLB, human scale, hands) → facial registration by landmarks → geometry refinement around eyes, brows, nose, mouth → material bake (skin, garment, accessory) → rigging (body, 30 finger segments, face) → performance → Unreal import → **in-game approval at conversation distance under real lighting**.

Result: about 236–240K triangles, 61 bones, 11 facial controls, 4K clothing, 2K face. A local **facial registration workstation** marks pupils, nose, lips, chin, brows and hairline and saves a reusable profile.

Problems caught: Mara's portrait had glasses behind her modelled frames (a bare-face reference was generated); sparse facial geometry; over-reflective hair; Sef missing from the first packaged capture (longer warm-up plus a missing/frozen-face check); two coincident triangles.

**Proposed tiers** (budgets not yet profiled): Principal 180–300K triangles; named resident 80–160K; recurring civilian 35–80K; background 8–35K.

**District character direction.** Fishing port: salt-bleached canvas, sunburn, brass filtration gear. Market: layered linen, merchant seals. Industrial: heat-scarred aprons, mechanical prosthetics. Civic: ceremonial coats, ivory enamel, cooling mechanisms. Red-light: faded theatrical fabric. Gangs: district tattoos, salvaged uniforms. Underground: respirators, inherited mining gear. Wealthy: imported cloth, domestic automata. Religious enclaves: fossil shell, cicada-wing motifs, bone-white ceramics. Aim: infer a resident's circumstances before speaking to them.

## 2. Building Pipeline — The Salt Exchange
A test district where a structured design brief generates building sets, single properties, per-floor meshes and modules. Deterministic, with separate revisions protecting approved models.

| Building | Floors | Programme |
|---|---|---|
| The Split Keel | 3 | Fish auction, smoke room, net loft |
| Rue's Sail Loft | 4 | Pattern cutting, dye room, sailmaking |
| Fenn & Sons | 3 | Tea room, pantry, guest quarters |
| Penny Coil | 5 | Coil repair, salvage, mechanic's rooms |
| Lark House | 4 | Lodging house |
| House of Hours | 3 | Meter hall, water court, archives |

Supports 2–8 storeys, 2–7 bays, four roof families, five upper-frontage families, physical stairs, trade furniture, unique names with 3D type, setbacks and alley spacing. 19 modules across architecture, exterior, infrastructure, commercial and interior. Entry point as reported: `Tools\BuildExchange.ps1 -Stage Build -Edition <name> -Select <set>` or `-Brief Art/Exchange/Brief.json`. 12 layout variations passed; seven invalid configurations were correctly rejected.

Stated weakness: buildings still share a rectangular structure and rear stair; furnishing is preliminary; it is a free-camera review area without full collision testing.

## 3. Animation Pipeline
Layers: locomotion (two-bone leg solving, planted feet), body mechanics, hands, facial acting, dialogue timing, garment weights, engine integration. Nine takes at 60 Hz for Sef and Mara.

After the owner rejected Sef's walk (persistent crouch, flat-footed steps, wrong arm coordination) the gait solver was replaced: heel strike, weight acceptance, foot roll, toe-off, swing; foot placement from boot geometry; hip rotation and opposing shoulders; animation-driven travel speed; baked damped-chain scarf. Median planted-boot drift 0.71 px per frame.

## 4. Wearable Clothing (Sef first)
Covered base body plus five independent pieces: boots, breeches, jacket, belt, scarf (five secondary-motion controls); 66-bone rig. A 2048² cicada-patterned silk was generated on fal (≈ $0.074). Earlier deformation bugs that motivated this: Mara's coat stretched into a triangle between her legs; accessories inherited arm motion; poses carried across actions.

**Standard adopted:** independent bodies, garments, footwear, accessories and secondary-motion controls for principal NPCs, with fitting and in-engine validation per character.

## 5. Player Character Pipeline
First characters: **Canal Rigger** (masked) and a second outfit, **Salt Runner**. Paired skeletons: a 64-bone full body (10 skinned components, 663K triangles) and a 51-bone first-person rig sharing hand geometry. Visible legs when looking down; F6 cycles views; F7 inspects the hand.

Reported tool chain: `BuildPlayer.ps1`, `player_source.py`, `player_hands.py`, `player_body.py`, `player_surface.py`, `import_player.py`, `PlayerRigger.inl`, `publish_player.py`. Flow: concept → 3D reconstruction → anatomical fitting → weighting → garment assembly → simulation → animation → Unreal import → optimisation → verification.

fal was used for a boot, a respirator hood and leather artwork; skeletons and garment patterns were built locally for control. Bugs fixed: hollow waist visible looking down, camera entering storefronts, pale fallback hand material, controller input disturbing recordings.

## Fish Audio
Connected through the Codex CLI MCP configuration. Sef recast with the "Gritty Fixer" voice; three lines, 251 credits. Integration includes free quotes, spending limits, receipts, recovery from interrupted requests and WAV conversion.

## Key Takeaways
1. Approve characters inside the packaged game at conversation distance, never from studio renders.
2. Clothing is separate skinned geometry over a body.
3. Building and character generators exist as scripts; check the repo for their current names before rebuilding them.
4. Only Sef was converted to wearable construction among older NPCs; Mara and the population were not.

## Connects To
- **ch08**: Brine and Marl take the player pipeline to hero quality.
- **ch10**: hands.
- **ch05**: Sef, Nine Reeds, Orr & Finch.
