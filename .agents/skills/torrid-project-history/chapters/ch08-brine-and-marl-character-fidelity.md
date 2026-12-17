# Chapter 8: Brine and Marl — Character Fidelity

## Core Idea
Two playable leads were pushed pass after pass toward their concept art: anatomy, cloth simulation, foot IK, faces, eyes, hair, 4K materials. The work produced the project's most important rendering findings and two standing rules (Fish Audio only; try Blender blending). Literal 1:1 concept fidelity was never reached.

## Owner Direction
- "Start with complete anatomical base models, proper clothing simulation and more realistic full body animations. Use an agent swarm and fal."
- "Start with facial animation, more realistic joint deformation, dynamic clothing simulation and foot IK."
- **"Remember not to use fal for voice, use Fish Audio for voice. Dont forget this again."**
- "Start with anatomically modeled eyes, more realistic skin materials and expanded facial rigging."
- **"Try to use Blender to blend different textures and objects together too."** Then: "Try to use the blending techniques from now on if it works out; only if it looks good. It sounds like it is a pretty common practice."
- "Start with facial retopology, realistic hair, layered clothing and full body animations."

## The Characters
- **Brine** — lift mechanic. Scarred, bearded, silver hairs, ochre storm cape with leather throat buckle. His daughter is down the drowned mine.
- **Marl** — canal surveyor. Freckled, braided crown, brass earring with turquoise pendant, petrol-blue pleated wrap.

Scene, **The Bell Below / Two Short Knocks** (all Fish Audio): Brine "Hear that? The lift's empty. So who rang the bell?" Marl "Three bells. That's the signal from the drowned mine." Brine "Don't cut the cable. My daughter's down there." Marl "Then lock the gate. I'll take the stairs." Brine "Wait. Two short knocks. That's her." Marl "Give me the lamp. I can bring her back." It is edited from separate runs, not yet a live two-character quest scene.

## Progression by Pass
| Pass / build | Added |
|---|---|
| Anatomy (Weave) | Closed manifold fitting bodies (~106K vertices), 64 bones, fal portraits and TRELLIS.2 heads, nine garment components, apron cloth sim authored at 180 Hz, reduced meshes (−72.7%), handedness bug fixed |
| The Bell Below | 13 facial morphs, volume-preserving joints (elbow 101°, knee 92°), real-time apron grid, foot IK over ~14 cm curbs |
| Eyes | Spherical eyes, recessed irises, corneas, wrapping lids, lashes; facial rig 13 → 38 controls; tongue and lower teeth; Blender blending workflow |
| Two Short Knocks | Mesh repair along texture seams, hair cards (Brine 3,468, Marl 2,198), outer garments, two full-body voiced performances |
| Loom | 15 new 4096² maps, herringbone twill with modelled fibres, leather, brows and beard strands |
| Enamel | Fused lips cut apart (171 and 117 bridging triangles), teeth, 755 eyelashes, portrait fill light |
| Flax | Scalp strands (~6.5K each), beard rework, material validation |
| Umber → Wick → Glaze | Eye geometry, a small physical light (little effect), then analytic two-pane corneal reflection |
| Ochre | Heads 495K / 414K triangles, 9,300 modelled yarns per coat, 22 distinct 4K maps, performance measured |
| Editor previews | Hair ribbon redirection, braid rebuild, eyelid overlap 0.87 → 0.38 mm |

Controls in these builds: O portrait, hold right mouse to magnify, N / X / Z dialogue, F4 clothing layers, F6 camera, F7 hand, F3 reach, [ and ] rotate portrait.

## Rendering Findings (reuse these)
1. **Texture streaming.** Brine's 4096² leather was showing at 1024² while he was already visible. Fix: change loading for the equipped character's hero materials and verify 13/13 mips from the first frame. Formats checked: BC7 colour, BC5 normals, linear masks.
2. **Deferred shader compilation.** Eyes and skin rendered grey, or lost reflections on a cold start, while textures reported loaded. Launchers now request complete shader maps first; initial compile can take minutes. 5/5 forced cold starts passed.
3. **Fused geometry hides animation.** Joined lips stretched across the open mouth.
4. **Lighting changes the verdict.** Portrait mode has its own warm fill; it switches off in exploration.
5. **Eyelash grain.** Lashes are ~0.5 px at the root in 4K. Higher internal resolution gave inconsistent gains and was rejected. Still open.
6. **Three-way comparison.** Judge artwork, Blender and Unreal separately to find where quality is lost. A Blender replay of recorded facial animation checks lid seal and teeth at rest.

## Blender Blending Workflow
Sample the surrounding face texture into new eyelid geometry, transfer normals from neighbouring surfaces, thin the lower lid into the cheek. Material layers: original albedo, 2K pore normal, skin mask, variable roughness, subsurface, blended vertex colour, cornea. Recorded as a standing production instruction for geometry transitions, skin, hairlines, fabric and weathering. Judge from matched cameras in motion; keep seams, mechanical parts and moving pieces defined.

## Clothing and Motion Numbers
- Apron sim: zero sampled penetrations over 0.01 cm on flat ground; a curb sprint exposed 3 cm proxy overlap, fixed to ~0.002 cm by correcting the IK/cloth interaction; stable at 24–180 FPS. Results describe the collision proxy, not every triangle.
- Foot IK: 3,752 analytic cases; outdoors only. Indoor floors, stairs and rubble are not covered.

## Performance (Ochre, RTX 5070 / Ryzen 5 9600X)
Portrait ≈ 3.5 ms at 1080p, ≈ 8.3 ms at 4K (~120 FPS); street ≈ 7.8 ms at 4K. Short, offscreen, sound off. Hero textures cost ~213 MiB (Loom) to ~288 MiB (Enamel) per character.

## Process Events
- The agent wrote the Fish Audio rule into `AGENTS.md`, disabled legacy fal speech commands and removed two fal test performances.
- An automatic approval review rejected rewriting eight shared pipeline tools for another edition; later hair and eye refinements stayed isolated in editor previews, so the packaged Ochre release kept older meshes.
- A five-hour working limit was set and met (4 h 59 m 29 s recorded), then paused.
- Storage: old test frames cleared twice with approval (11.34 and 8.98 GB); Bell, Rigger, Weave, Kohl, Sable, Gait and Iris packages retired with approval; a later request to retire Silk and Loom was declined ("keep all packages").

## Still Open
Facial proportions vs art (Marl's eyes wide from some angles, jaw and cheek silhouettes), sculpted hair masses under the strands, rigid hair, skin scattering, upper-garment simulation, an unresolved FBX bind-pose warning on heads, fixed pupil size, and propagation to Sef, NPCs and first-person anatomy. Source paintings are 2048², so 4K maps add procedural detail rather than recover it.

## Key Takeaways
1. Check mip residency and shader completion before blaming an asset.
2. Brine and Marl are the reference for hero characters; nobody else has had this treatment.
3. Voices are Fish Audio. No exceptions.

## Connects To
- **ch07**: the pipelines these builds extend.
- **ch09**: dashboard and review loop that followed.
- **ch10**: the same findings applied to hands.
