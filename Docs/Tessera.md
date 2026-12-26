# Tessera · The canal rigger

[Compare hands and cuffs](../Previews/Studio/Tessera.html) · [Market clip](Tessera/Tessera.mp4) · [Hand R study](Nacre.md) · [Reusable workflow](../.agents/skills/unreal-import-fidelity/SKILL.md)

A canal rigger measures pace against the rhythm of a pump. The enamel scale borrows its three water lines from the cistern trade. The little red sector marks a sprint. Brine and Marl share this first-person rig and sleeve. The separate third-person coat retains its own surface treatment.

## What the comparisons show

* **Original hand.** The Nacre hand preserves the supplied textures and the fitted nail profiles. The Reference tab compares the artist image with a crop of frame 128. The game uses the player's bind, hand width, animation and lighting. Open the Hand study tab to compare the original right hand and the character fit. In the market, the closest inspection shows the left hand. Fingertip shadow and edge softening remain visible.
* **Cloth and hardware.** The peach stripe at the sleeve opening came from the old piping material. The new weave is dark green. Braid and dial use new 4096² tiles. Leather and metal use cylindrical UVs on the long surfaces. Two rows of modeled stitches around each cuff, eight screws, a stepped brass bezel and a raised counterweighted needle replace the plain wrist detail. The sleeve lining follows the wrist instead of closing across the forearm.
* **Mechanism.** The pointer is driven by a damped spring targeting player speed divided by 580 cm/s, clamped to the printed range. Interpolation between 12 morph targets and the central rest pose covers 216°. In the fixed route the player stands still while looking at the dial. The Dial test tab holds the arm pose and applies a full-scale signal to the second capture only, during review frames 140–210. The calibration never runs in ordinary play.
* **First use.** In two packaged launches, the 4K hand had only 12/13 mip levels available at frame 96. In one, the dial normal map had 8/13. All 18 original texture sources matched the Unreal editor exports. The Glint Windows build requests the exact textures on the two first-person components when setting up the player, waits once for streaming, then uses the usual periodic prefetch. This adds setup time. It leaves the city texture pool unchanged. Use `-LegacyWarmup` for the old loading behavior or `-LegacyCuffs` for the old garment.

## Measurements

| Check | Scope and result |
| --- | --- |
| [Texture sources](Tessera/Textures.json) | All 18 decoded 8-bit maps matched at 4096 × 4096. This test precedes cooked compression. The hand normal uses Unreal's green flip. The garment maps use DirectX normals and invert green in Blender. |
| [Unreal export](Tessera/Transfer.json) | All 20,604 triangles retained their material and winding. Maximum position deviation under 0.000031 mm. Maximum UV0 deviation 0.000245 texel or less. A two-face material swap deliberately injected in memory failed the strict check. |
| Blender Cycles | Same 1040 × 780 camera, materials and lighting before and after Unreal export. Mean absolute channel error 0.44/255 across 387,382 foreground pixels. The 95th percentile was 1 and the peak was 129. A mask includes pixels differing from the top-left background by over five levels in any RGB channel. The masks differed at 54 pixels. This measures transport under shared Blender shading. Unreal renders the cloth, metal, pointer and skin with its own shaders. |
| [Hand weights](Tessera/HandWeights.json) and [cuff weights](Tessera/CuffWeights.json) | The same 42 hand bones and eight garment bones had active weights after mapping periods to underscores. No changed direct parents or unweighted corners. At most 0.00221% of normalized hand influence and 0.00077% of cuff influence moved at any matched corner. |
| Clearance | Six Blender clips, 632 frames, zero sampled intersections of the garment with the hand or the needle with the enamel. The spindle passes through the needle by design. This excludes props and continuous contact between samples. |
| [Windows route](Tessera/Game.json) | 480 frames per take, 80 input samples and 80 garment pose samples. Compare Brine at 1080p and Marl at 720p with their matching Nacre controls. The calibration uses the same Marl camera. At frame 170 the two sides of the dial changed by more than 45 channel levels at 133 and 140 pixels respectively. |
| [Native view](Tessera/Native.json) | The additional 3840 × 2160 run uses the same binary and scripted inputs as Brine at 1080p. The five crops have no resampling or sharpening. |

Across the four Windows launches the preload took 606–1,727 ms on this machine. Retest first-use latency on slower storage. The wait happens when the player model is created. It could cause a hitch on a mid-session reinitialization.

The runtime checks read hand and garment mip levels at frames 96, 126 and 464. They check the visible skin color too, since a fallback shader can still report the right maps. The [previous 720p](Tessera/FirstUse.json) Marl palm sample at frame 96 was identical in a 104 × 69 patch despite the change in mip residency. Having more detail available does not guarantee more visible detail at every distance.

## Reproduce in a fresh checkout

Restore [runtime content](../README.md) and follow the [hand workshop instructions](Nacre.md) through `Tools/nacre_fit.py`. Use Blender 5.3, UE 5.9, Python with NumPy, Pillow and SciPy, and the project's FFmpeg setup. Run from the root. Set `$blender` and `$editor` to the Blender and UnrealEditor-Cmd executables.

```powershell
$env:TORRID_PALM='Nacre'
$flags = @('-b','--factory-startup','--disable-autoexec','--python-exit-code','5','--python')
$project = (Resolve-Path Torrid.uproject).Path
$skill = (Resolve-Path .agents/skills/unreal-import-fidelity).Path
$d = 'Saved/ImportReview'
./Tools/BuildWorkshop.ps1
python -B Tools/tessera_tiles.py
& $blender @flags Tools/tessera_fit.py
./Tools/ImportTessera.ps1 -Verify
$maps = foreach ($stem in 'Grain','Alloy','Weft') {
    foreach ($s in 'Base','Normal','Masks') { "/Game/Workshop/Player/Patina/Shared/$stem$s" }
}
$maps += foreach ($stem in 'Braid','Cistern') {
    foreach ($s in 'Base','Normal','Masks') { "/Game/Workshop/Tessera/$stem$s" }
}
$maps += foreach ($s in 'Albedo','Normal','Roughness') { "/Game/Workshop/Rill/Ember/$s" }
$env:IMPORT_REVIEW_TEXTURES = $maps -join ' '
& $editor $project -run=pythonscript "-script=$skill/scripts/export_maps.py" -nullrhi -unattended -NoP4 -NoSplash
$env:IMPORT_REVIEW_ASSETS = '/Game/Workshop/Tessera/SK_Tessera'
& $editor $project -run=pythonscript "-script=$skill/scripts/export_review.py" -nullrhi -unattended -NoP4 -NoSplash
& $blender @flags "$skill/scripts/corners.py" -- Art/Tessera/SK_Tessera.fbx "$d/Dial.npy" "$d/Workshop__Tessera__SK_Tessera.fbx" "$d/DialReturn.npy"
python -B "$skill/scripts/compare.py" "$d/Dial.npy" "$d/DialReturn.npy" --size 4096 4096 --materials --skin --ue-bone-names
& $blender @flags Tools/tessera_sweep.py
$env:TESSERA_RETURN='0'
& $blender @flags Tools/tessera_view.py
$env:TESSERA_RETURN='1'
& $blender @flags Tools/tessera_view.py
python -B Tools/tessera_review.py
python -B Tools/tessera_review.py --maps
```

For the [Thenar hands](Thenar.md), set `$env:TORRID_PALM='Thenar'` before `Tools/tessera_fit.py` and import with `./Tools/ImportTessera.ps1 -Hand Thenar`. Its source files go to `Art/Tessera/Thenar`, and the asset goes to `/ThenarHands/Sleeve`. Only the Thenar sleeve has six weight groups instead of the eight in the weight report above, because it follows the forearm and never the hand. Every rebuild gives the FBX a new hash, so delete `SK_TesseraThenar` in the project before importing a rebuilt one.

The nine shared Patina maps can be recovered from the editor, so the Blender scene works without a copy of the earlier art directory. A checkout with only the nine independent hand and Tessera sources checks those nine and retains the existing 18-map report. Use the importer without `-Verify` only in a project missing the Tessera assets. The importer reuses meshes and textures at occupied paths. Use a fresh destination for a revised mesh.

The following commands create a separate development package and isolated captures in a fresh checkout. They refuse to overwrite existing package and take directories. The two control commands can be skipped if the Nacre captures already exist. Use explicit switches. The comparison rejects mismatched player, route or resolution.

```powershell
./Tools/PackageInlay.ps1 -Edition Glint
python -B Tools/velum_capture.py BrineControlWindows --glint --windows --hd --control
python -B Tools/velum_capture.py MarlControlWindows --glint --windows --marl --control
python -B Tools/velum_capture.py MarlMarket --glint --windows --marl
python -B Tools/velum_capture.py DialProof --glint --windows --marl --witness
python -B Tools/velum_capture.py BrineFullHD --glint --windows --hd
python -B Tools/tessera_review.py --game-only
python -B Tools/velum_capture.py Native4K --glint --windows --uhd
python -B Tools/tessera_review.py --native
```
