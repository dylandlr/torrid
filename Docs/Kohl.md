# Kohl    /    first eye fitting

Kohl is the intermediate Windows fitting between Loom and [Sable](Sable.md). Use [the comparison page](../Previews/Sable/index.html#compare) to switch the left image between the two earlier builds. All three use the same scene, facial curves and frame numbers. The first fitting isolates the new socket geometry, eyelid detail and eyelashes. The pupil aim, eye whites and chin density were revised again in Sable.

## Construction

Each lid assembly uses 15 rings of 96 vertices. The loops meet at a shared outer boundary with the original fitting. The new Fold material uses one strip per eye with padding at the top and bottom. Each 4096² map is shared across the four eyes. FoldBase carries the projected pigment, FoldNormal the DirectX tangent relief, and FoldMasks the occlusion, roughness and subsurface weights. See [the texture check](../Art/Player/Kohl/Fold.json). A small average pigment error at the outer join does not measure shaded seam visibility.

The lash and tear surfaces follow all 38 facial channels. Brine has 270 upper and 111 lower lashes, Marl has 271 and 103. The eye tests use the neutral rig plus sampled facial expressions. Inspect [Brine](../Previews/Kohl/Checks/KohlBrine.png) and [Marl](../Previews/Kohl/Checks/KohlMarl.png). Each scan row shows the front view and two angles for both eyes. Red marks where the diagnostic ray missed the front surface. The eyelid margins deliberately overlap by up to 0.86 mm in full closure. Small holes and uneven normals remain in the surrounding scan, especially near Brine’s left brow.

## Rebuild

Keep the original Loom source and material packages. Run Tools/kohl.py with background Blender to reproduce the Fold scenes, then Tools/kohl_maps.py with the project Python environment for the texture set. Tools/kohl_finish.py attaches the first lash set. Tools/kohl_bind.py compares the exported bones. Run Tools/kohl_validate.py with -- Kohl and Tools/kohl_stage.py with -- Brine --render or -- Marl --render. Use Tools/ImportKohl.ps1 and Tools/PackageKohl.ps1. The archived Windows binary predates the Sable switch. Tools/verify_kohl.py --archived checks it using the staged binary, original manifests and captures, without requiring a matching newer build in Binaries.

See [the full test report](../Previews/Kohl/Audit.json). The 1080p recordings reproduce voice timing with the original three Fish Audio recordings per speaker mixed at the logged cues.
