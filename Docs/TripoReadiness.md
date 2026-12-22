# Tripo Studio MCP trial: Old Chimes market bell

**Verdict: READY WITH CONDITIONS (confirmed after the UE 5.9 import test)** for hero and mid-ground props. Tripo beat our existing FAL Rodin route
on the same concept image at the same 50k budget, and the best text-to-3D bell matches every element of
the brief at 49k tris with full PBR. It isn't a drop-in yet. The conditions are listed at the end.

UE 5.9 import test: **done, 18 Dec**. Use **FBX**. Tripo's default GLB **does not import** into UE 5.9
(EXT_meshopt_compression is unsupported). Details below.

## Tool location
- MCP: `tripo`, HTTP `https://msapi.tripo3d.ai/mcp`, user scope in `~/.claude.json`, OAuth with dynamic
  client registration and no API key. Signed in on 18 Dec through `claude mcp login tripo`, which needs an
  interactive terminal and fails without a TTY. Status: Connected.
- Skill: `tripo-studio-mcp` v0.1.16 in `~/.claude/skills/tripo-studio-mcp`
  (`npx skills add Tripo-Developer/Tripo-Studio-MCP --skill tripo-studio-mcp -a claude-code -g`). It's 4
  markdown files with no scripts. The installer showed a Snyk "High Risk" flag; reading the files, the
  closest match is the signed-URL curl upload/download steps.
- 36 tools: text, image and multiview to model, remesh, smart low-poly (bake, Smart UV), segment/complete,
  texture/PBR/texture-upscale/UV unwrap, rig (incl. `unreal` spec) and retarget, export
  (glb/fbx/obj/usdz/stl/3mf, textures 512 to 8K), upload grants, task recovery by idempotency key.
- There's no balance tool, so the credits below are **reference rates** from the skill's
  `credit-rules.md`, not charges read from the account. Check the actual spend in Tripo Studio.

## Harness (re-runnable)
- `Tools/tripo/score_glb.py` (headless Blender 5.3, `-t 4`, Idle priority through `Tools/tripo/run_low.ps1`):
  - Geometry, measured on a **welded** copy (glTF splits vertices at UV seams): tris, quads %, non-manifold
    edges, open boundary edges, loose verts, mesh islands.
  - UVs: UV islands, and the share of 1024-grid texels claimed by more than one island.
  - Textures and their sizes, wired PBR inputs, dims.
  - Renders: front, 3/4, side, top, lip close-up and rope close-up at 1024 px; grey world plus 3 suns;
    Eevee.
- `Tools/tripo/composite.py`: geometry 30 / texture-PBR 25 / visual 35 / cost-time 10.
  - The geometry score gives 45% weight to the tri budget (full marks at ≤50k).
  - The boundary-edge penalty was added after round 4 and applied to every candidate the same way.
  - Visual is my rubric score (0–100) for adherence to the brief, fidelity and artifacts, judged from the
    renders. `visual.json` holds the numbers.
- `Tools/tripo/side_by_side.py`: models at equal height, same lighting, orthographic camera.
- Data in `Docs/TripoReadiness/`: `ledger.jsonl` (every task and its params), `scores.jsonl`, `composite_final.txt`,
  `decisions.md`.

## Rounds
Each candidate changes one variable from its parent.

| cand | rnd | change (parent) | tris | quads* | open edges | parts | tex | gen s | ref cr | visual | composite | decision |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| r0 | 0 | baseline: HD v3.5, PBR, defaults | 1,772,122 | – | 2 | 2 | 2K | 90 | 45 | 70 | 72.8 | baseline |
| r1a | 1 | detailed prompt (r0) | 1,965,338 | – | 0 | 1 | 2K | 101 | 45 | 74 | 73.9 | reject: 2M tris; oak reads as chrome |
| r1b | 1 | face_limit 50k (r0) | 49,296 | – | 0 | 1 | 2K | 67 | 45 | 72 | 86.5 | **accept** |
| r1c | 1 | negative prompt (r0) | 1,987,498 | – | 0 | 1 | 2K | 118 | 45 | 64 | 69.8 | reject |
| r2a | 2 | detailed prompt (r1b) | 49,352 | – | 0 | 1 | 2K | 66 | 45 | 88 | **92.1** | **accept: final best** |
| r2b | 2 | 4K texture (r1b) | 48,940 | – | 0 | 1 | 4K | 86 | 55 | 76 | 88.7 | reject: darker bell; 4K export drops AO |
| r2c | 2 | HD v3.1 quads (r1b) | 91,872 | GLB triangulated | 130 | 9 | 2K | 118 | 35 | 68 | 81.4 | reject: 1,242 UV islands |
| r3a | 3 | **image-to-3D from S07** (route test) | 47,010 | – | 0 | 2 | 2K | 125 | 45 | 90 | 90.8 | head-to-head win vs Rodin |
| r3b | 3 | Texture 4.0 traditional (r2a) | 49,288 | – | 0 | 1 | 2K | 199 | 45 | 70 | 81.4 | reject: speckle noise, chrome bell |
| r3c | 3 | smart low-poly P2.0 12k quads + bake + Smart UV (r2a) | 24,526 | 78.7% (FBX) | 131 | 5 | 2K | 48 | +60 | 86 | 84.7 | reject vs r2a; **best LOD route** |
| r4a | 4 | 4K texture (r2a) | 49,606 | – | 0 | 1 | 4K | 93 | 55 | 80 | 89.9 | reject: oak reads as chrome again |
| r4b | 4 | Smart Mesh Nexus v2, 25k quads (r2a prompt) | 54,688 | GLB triangulated | 1,184 | 93 | 2K | 116 | 115 | 74 | 71.7 | reject: 4,085 UV islands, texture streak |
| r4c | 4 | segment "balanced" (r2a) | 49,352 | – | 1,066 (cuts) | 12 | 2K + small | 56 | +40 | 88 | 85.9 | reject vs r2a; **use for swing rig** |
| Rodin | comp. | FAL Hyper3D Rodin v2.5 Gen-2.5-High, S07 | 50,000 | – | 0 | 1 | 2K | – | – | 55 | 80.8 | comparator |

\* glTF only stores triangles. Quad topology survives only in FBX/OBJ export (r3c FBX: 78.7% quads).
Open edges are measured after welding.

**Generations: 13 of 14 used. Reference credits: about 675** (r0–r1 180, r2 135, r3 150, r4 210).
Generation took 48–199 s per task, and three tasks ran at once without queueing.

### Best parameters (r2a)
`tripo_text_to_model`, family `hd`, `model_version v3.5-20261108`, `texture true`, `pbr true`,
`face_limit 50000`, standard (2K) texture, and the detailed prompt in `ledger.jsonl`: materials, wear,
scale, "single standalone game prop … no ground, no background props". Reference cost 45 credits, 66 s.
For production add: `tripo_segment_model` (balanced) when the prop has moving parts, and
`tripo_smart_low_poly_model` P-v4.0 quads + bake + Smart UV for LOD1.

## Head-to-head vs our current pipeline
Same input (`Art/Commissions/S07.png`), same 50k budget, same lighting:
`Docs/TripoReadiness/renders/S07_tripo_vs_rodin_rot-90.png`.
- **Tripo r3a:** keeps the dented and chipped lip, the lozenge maker's mark, metallic bronze with patina,
  the red cloth binding, springs, bolts and the stone plinth. Watertight, 47k tris.
- **Rodin G_CLK_CHIME:** clean and watertight too, but the materials come out flat and clay-like: the
  bronze has no metallic response, and the dents and lozenge are softened away. It's stored about 1.9 m
  tall, not the catalogued 36 cm.

## Defects that remain
1. **Scale is normalised**: the longest side is always 1.0 m and size in the prompt is ignored. Set scale
   on import.
2. **Forward axis**: Tripo exports face about 90° off our convention; the S07 render needed a -90° Z
   rotation to line up with Rodin.
3. **Metallic-map misreads**: salt-crusted oak sometimes comes out metallic and reads as chrome (r1a, r4a,
   partly r3b/r4b). It happened in 4 of 13. That needs an automated metallic-on-wood check or a quick
   ORM fix.
4. **Fused parts**: default output is one solid mesh, so bell, yoke and rope can't move separately.
   Segmentation splits it into 12 parts but leaves the cuts open (1,066 edges); they need capping or
   hiding before a swing rig.
5. **Quads are lost in GLB**: use FBX (`fbx_preset`, embedded textures) when topology matters.
6. **Texture tiers**: 4K (r2b, r4a) and Texture 4.0 traditional (r3b) didn't look better than 2K on this
   prop, and the 4K export ships roughness/metallic without AO.
7. **Smart Mesh Nexus v2**: the most expensive option (100 credits) and the messiest output (93 pieces,
   4,085 UV islands). Not recommended for props.
8. **Meshopt GLB**: Blender 5.3 imports it directly. Whether UE 5.9's Interchange glTF importer handles
   EXT_meshopt_compression is **unverified**: run the pending import, or use FBX for Unreal.

## Conditions for "ready"
1. Run the UE 5.9 import (FBX and meshopt GLB) through our existing import scripts once Unreal is free,
   and confirm materials hook up to ORM/RM.
2. Add an import step that sets real-world scale from the asset spec and fixes the forward axis.
3. Make `score_glb.py` plus a metallic-on-non-metal check a gate in the asset loop. Reject or patch before
   import.
4. Default params: HD v3.5, 50k faces, 2K PBR, detailed isolated-prop prompt. Use image-to-3D whenever a
   concept study exists. Smart low-poly P2.0 quads for LOD1. Segment only props that animate.
5. Confirm the real credit burn in Tripo Studio against the ~675 reference credits before budgeting.

## Best renders
- `Docs/TripoReadiness/renders/r2a_q34.png`, `r2a_front.png`, `r2a_side.png`, `r2a_top.png`, `r2a_lip.png`,
  `r2a_rope.png` (best text-to-3D)
- `Docs/TripoReadiness/renders/S07_tripo_vs_rodin_rot-90.png` (head-to-head)
- `Docs/TripoReadiness/renders/r3a_q34.png` (Tripo image-to-3D), `Docs/TripoReadiness/renders/rodin_chime_q34.png`
- `Docs/TripoReadiness/renders/r3c_q34.png` (24k low-poly LOD), `Docs/TripoReadiness/renders/r4c_q34.png` (segmented)

## How the scores were made (read before trusting the composite)
- **Visual fidelity (35%) was scored by me**, the same Claude session that ran the hill-climb, by looking
  at the renders and applying the rubric (bronze bell, oak yoke, iron straps, rope pull, salt and wear;
  fidelity; artifacts). It was **not** an independent judge: `Tools/visual_judge` from PR #12 was not run.
  The visual numbers are in `Docs/TripoReadiness/visual.json`. Treat them as one reviewer's opinion and
  re-score with an independent judge before relying on close margins (r2a 92.1 vs r3a 90.8 vs r4a 89.9).
- Geometry, texture/PBR and cost are computed by script from `scores.jsonl`. The boundary-edge penalty
  was added after round 4 and applied to every candidate the same way. It moved r3c, r4b, r4c and r2c,
  not the winner.
- **r3a vs Rodin lighting and camera:** in the side-by-side
  (`renders/S07_tripo_vs_rodin_rot-90.png`) both models are in **one frame**, under the **same**
  grey world and 3-sun rig, through the **same** orthographic camera, scaled to equal height. The Tripo
  model was rotated -90° Z to face the same way as Rodin's. The per-model turntables
  (`r3a_q34.png`, `rodin_chime_q34.png`) also share the lighting and camera angles, but each camera is
  framed to its own bounding box, and the two models' forward axes differ, so those individual views
  aren't from identical directions.
- Credits are reference rates from the skill's `credit-rules.md`. There's no balance tool, so actual
  account charges are unverified.


## UE 5.9 import test (r2a bell)
Run with `Tools/tripo/ImportTripoTest.ps1`, which drives `Tools/tripo/import_tripo_ue.py` through
UnrealEditor-Cmd `-run=pythonscript`. FBX goes through the legacy importer, as in our other
`Tools/import_*.py` scripts; GLB goes through Interchange. Follow-up checks are in
`Tools/tripo/check_tripo_ue.py`. Everything was written under `/Game/Workshop/TripoTest` only.
`Content/` is gitignored, so those assets stay local.

| route | imports? | warnings / errors | PBR wired into material | tris after import | size as imported |
|---|---|---|---|---|---|
| FBX (`tripo_export_model` fbx, embedded textures) | yes | "Scanning intermediate mips for alpha" on base colour and roughness (harmless) | base colour, normal, roughness. **Metallic not wired**: the JPG is embedded but the legacy importer neither creates nor connects it | 49,352 (Nanite off) | 59.7 × 99.4 × 100 cm |
| GLB as exported (meshopt) | **no** | `LogInterchangeEngine: Error: Not all required extensions are supported. (Unsupported extensions: EXT_meshopt_compression)` and "There was nothing to import" | – | – | – |
| GLB decoded (`gltf-transform copy`, still KHR_mesh_quantization) | yes | none | base colour, normal and ORM as MetallicRoughness on Interchange `MI_Default_Opaque` | Nanite on: 6,306-tri fallback, full mesh rendered by Nanite | 59.7 × 99.4 × 100 cm |
| GLB plain (`gltf-transform dequantize`) | yes | none | same as decoded | same as decoded | same as decoded |

- **Compression:** UE 5.9's Interchange glTF importer does **not** support EXT_meshopt_compression. It
  does accept KHR_mesh_quantization. Draco wasn't tested, because Tripo doesn't emit it.
- **Scale:** imports as the 1 m normalised size. The fix in the import script (FBX
  `import_uniform_scale = 90 / height`) gives **53.7 × 89.4 × 90 cm**, with the bell at about 0.6 m of
  that, matching the prompt. The same fix on the GLB route, LOD0 `build_scale3d` through the deprecated
  `EditorStaticMeshLibrary`, did **not** take effect in the commandlet (bounds stayed 100 cm). Scale GLB
  imports on placement or in an editor-session script.
- **Forward axis:** in UE the yoke runs along **Y**, so the broadside faces **+X**, our forward. No yaw
  was needed for r2a. The script still measures the bounds and yaws 90° when X > Y; Tripo's direction
  varies by model (the S07 import needed -90°).
- **Screenshots** (headless SceneCapture2D, scaled FBX and plain GLB):
  `renders/ue59_fbx_fixed.png`, `renders/ue59_glb_decoded_plain.png`. Both are textured and lit. The sky
  is black because the commandlet has no sky capture; the bells are lit by the sun only.
- **Not fixed in the commandlet:** wiring the metallic map into the legacy-FBX material
  (`MaterialEditingLibrary.create_material_expression` returned None under `-run=pythonscript`). For
  production this doesn't matter, because our import scripts use `import_materials=False` and assign
  master materials through `Tools/materials.py`. The Tripo route should do the same, feeding base colour,
  normal, roughness and **metallic** (from the FBX .fbm) or the glTF ORM.
- Run note: the worktree has no compiled `Torrid` binaries, so I temporarily copied main's
  `UnrealEditor-Torrid.dll` and `UnrealEditor.modules` (gitignored) into it and removed them afterwards.

**Updated conditions for "ready":** 1) use FBX (or decode the GLB with `gltf-transform copy` first);
2) import with `import_materials=False` and a master material that takes the metallic/ORM map;
3) set the uniform scale from the asset spec and yaw so the broadside faces +X; 4) keep the
Blender scoring and metallic-on-non-metal gate; 5) confirm actual credit spend in Tripo Studio.
