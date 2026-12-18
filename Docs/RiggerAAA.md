# The canal rigger to AAA: edition Oakum

The default rigger (Art/Player/Rigger) had no body under the garments, flat shared twill on seven of its ten meshes, no
LODs, 293K-triangle hands and eight clips. Its exports are locked by their import receipt and the importer refuses to
change an imported cut, so the AAA rigger is a new edition, **Oakum**, built from the same sources through the tailored
pipeline Brine uses. Plain `-Rigger` launches pick it up through `Content/Models/RiggerDefault.txt`; `-RiggerEdition=Rigger`
still selects the old cut.

Open [the review page](../Previews/Studio/AAA.html). Blender fits are Previews/Oakum/Fit0..13.png; editor stills come from
`python -B Tools/test_player_run.py --edition Oakum --editor --record --weave` (Previews/Oakum/*.png, 480 frames at 24 fps).

## What changed

| Area | Oakum |
| --- | --- |
| Base body | `anatomy: male` with a new generic `masked` rule in `player_body.py`: every foundation skin face above the hood hem (146.07 cm) is removed (31,832 faces) and the separate head mesh becomes the neck stub under the collar, so nothing fights the hood. The hood stays on in every fitting view (`Masked` in the runtime). SK_Rigger_Base 34,801 vertices. |
| Materials | `player_retile.py` adds a `Tile` UV set per garment at true scale (twill 16 cm per repeat, p10–p90 14.2–19.9 cm; leather and brass 12 cm) and splits slots by the Gait atlas dye row the Atlas UV selects: row 5 brass (Legs 1,920, Trim 10,336, Belt 27,328 faces), row 4 leather (768 / 2,908 / 192). `player_tiles.py` builds M_Rigger_Twill (Loom weft, cloth shading, dye from the atlas on UV0), M_Rigger_Leather (Loom grain), M_Rigger_Brass (Patina alloy), M_Rigger_HideGrain (painted hide plus grain relief) and M_Rigger_Lens (tinted lit glass at the measured goggle centres, 1,898 faces). `player_relief.py` derives DirectX normals for the painted hood and boot. |
| Seams | `player_seams.py`: welts and 3,718 back-stitches along every sewn border of coat, trousers, belt tabs and knee guards on a skinned layer (SK_Rigger_Seams, 102,824 triangles, thread colour from the dye row), imported by `import_seams.py` and worn when present. |
| Budget | `player_budget.py`: hands and gloves 293,176 → 80,000 triangles each, max 0.010 cm and p99 0.003 cm from the sculpt (the reference was oversampled, no new bake needed). LOD1/LOD2 for all 14 skinned meshes at the `player_lod.py` ratios, imported as Unreal LODs (every mesh reports 3). |
| Animation | Stand, Walk, Sprint, BodyReach and BodyExamine from the tailored pipeline with cloth; camera hands re-recorded from Art/HandsRig.blend. |
| Atelier hands | `Tools/atelier_retarget.py` carries the Cast hand chain (hand and 15 digits per side) onto the 64-bone rig: the hand rest-relative and anchored to the forearm, the digits parent-relative so the Cast rest curl survives (digit*_0 hangs from its metacarpal). A_Rigger_Atelier_Sef/Mara (EX_*_indicate, 181 frames, 60 fps) import with `Tools/ImportAtelier.ps1`. `-AtelierHands=Sef\|Mara` layers them over the body clips and the first-person arms: weight 1 standing, 0 while walking or during a body gesture. Captures: Previews/Oakum/Atelier. |

Import: `TORRID_PLAYER=Oakum` with `Tools/import_player.py` (now also imports `*_LODn.fbx`, Tile.json materials and relief
normals), then the verify pass. Receipt: Art/Player/Oakum/Verified.json; seam receipt Seams.import.json.

## Fixed on the way

- `Tools/player_surface.py` on main is the Blender surface module, so `import_player.py`'s `palm_surface` had no definition;
  `Tools/player_palm.py` returns the shared `M_Rigger_WorldSkin` the body hands always used.
- `test_player_assets.py` accepts a neck-stub Face for masked cuts.

## Still short of AAA

- The hood and boot relief is derived from painted luminance, not a sculpted bake.
- The seam layer is LOD0 only and heavier than Patina's thread layer; it needs its own reduction or a stitch-count cap per garment.
- The Atelier hand layer barely varies between performers: Sef's and Mara's indicate hand chains differ by 0-8 deg, because the gesture is carried by the arm, which the hand-only layer leaves out by design. A gesture-specific hand take, or `--chain arm` on an upper-body layer, would make them read differently.
- The Signal gesture (Livery cape) is not built for Oakum.
- Content/Art are gitignored: Art/Player/Oakum, Bistre (Brine, Marl), the heron and their Content are in draft release aaa-character-1 (unpublished, SHA256SUMS; see Saved/AAA/Release.json).
