# Intake: Tripo uploads into Torrid rigs (2026-12-18)

Blender scripts (bpy 5.3, Cycles CPU, units cm) that turn uploaded Tripo GLBs into game assets. Each reads its
inputs and writes only to `--out`; nothing in `Art/` is modified.

| Script | What it does |
|---|---|
| `glbinspect.py GLB...` | Summary: meshes, tris, skins, materials, maps. `GLB_DUMP=dir` also writes the embedded images. |
| `build_mask67.py -- --rigger Art/Player/Oakum/Rigger.blend --hp 67.glb --out DIR [--res 2048 --samples 64 --tris 40000 --voxel 0.25 --cover 2.5]` | Mask variant from #67 (5M-tri geometry-only sculpt): fit to Oakum's hood, voxel remesh + decimate to 40k, Smart UV + concave repack on UV0, bake normal (GL + DX) and AO from #67, take colour + MR from the hood by nearest visible point (`nearest_transfer.py`), goggle glass from `Cut.json`, weights from the hood, and `SK_Rigger_HoodNeck` = hood minus what the mask covers. Writes `Mask67.blend/.fbx/.json` + `T_Rigger_Mask67_*`. The existing `SK_Rigger_Hood` stays the default; this is a selectable variant. |
| `build_vendor50.py -- --sef SK_EX_Sef.fbx --glb 50.glb --out DIR [--height cm]` | Test vendor from #50 (Tripo-rigged): scale to Sef's height, conform its joints to Sef's directions (joint-to-joint vectors), rebuild on Sef's 66-bone skeleton with #50's joint positions, LOD1 35% / LOD2 12%, maps as PNG. Writes `SK_EX_Vendor50*.fbx`, `Vendor50.blend/.json` (per-joint offset from Sef). |
| `lod_mask67.py -- --blend Mask67.blend --out DIR [--lod1 0.4 --lod2 0.15]` | One FBX per piece (Unreal merges meshes in one FBX): SK_Rigger_Mask67 40k/16k/6k and SK_Rigger_HoodNeck 53k/21k/8k, each with the Armature. |
| `preview_mask67.py -- Mask67.blend Rigger.blend out.png` | Mask67 + HoodNeck beside the current hood, three views. |
| `preview_vendor.py -- Vendor50.blend A_EX_Sef_idle.fbx out.png` | Vendor at rest and in Sef's idle. |
| `fit_common.py`, `hood_uv.py`, `nearest_transfer.py` | Shared: fit, UV/visibility helpers, texel-space nearest-point colour transfer. |

Known limits: #67 has no colour of its own, so its colour is the hood's, and where #67's shapes are wider than
the hood's (respirator cheeks) the brass runs onto leather. Vendor50 shares Sef's skeleton with different
proportions; in Unreal set bone translation retargeting to Skeleton (or use a compatible skeleton), unverified.

## In game: withdrawn (22 Dec)
A `-Mask67` switch in `Source/Torrid/PlayerRigger.inl` (Oakum edition only) wore the mask over `SK_Rigger_HoodNeck`
in the hood's slot. It was built and film-captured on 18 Dec (17/17 shots), then withdrawn: Codex's OakumLeather
edition supersedes Oakum and has its own mask (Vesper). The Mask67 assets stay in `/Game/Workshop/Intake/Mask67`.
To restore the switch: `git checkout 5956402 -- Source/Torrid/PlayerRigger.inl` (it would need a refit to OakumLeather's
hood and neck, and HoodNeck must stay in Layers[8] with the morph curves Leather.Init checks).
