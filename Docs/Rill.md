# Rill · The rigger’s hands

[Compare the six poses](../Previews/Studio/Rill.html) · [Windows capture](HandR/Rill/Hands.mp4) · [Verification record](HandR/Rill/Proof.json)

The Brine and Marl launchers use the new pair of first-person hands. Press F7 to inspect, H for the seed or Q to listen. Add `-OriginalHands` to a copy of a launch command to use the earlier mesh. Older packaged games, third-person bodies and other characters retain their previous assets.

## What changed

The right-hand study supplies 56,416 triangles per hand. The left hand reverses the winding and preserves the original UV coordinates. The Blender fit welds seams for deformation, retains per-corner UVs and uses the forearm twist bone at the cuff. Skin weights use at most four influences. The game checks all 51 bone names, parents and local bind transforms before switching the mesh. Albedo, tangent-space normals and roughness use separate 4096 × 4096 sources. Normal green is flipped for Unreal. Vertex colour carries dust and crease shading. Both hands share skin markings.

| Pass | Decision |
| --- | --- |
| Initial fit | Rejected. The flexing fingers intersected at the roots and the wrist folded. |
| Reed | The wrist and four fingers cleared. The thumb web still pinched. |
| Shade | Nine key poses passed. Five of 112 wider samples caught left thumb folds during the seed gesture. |
| Trace | The wider sweep passed. The right finger pads looked too thin beside the seed. |
| Spring | Fuller pads passed every source frame. The skin looked too smooth in street light. The concurrent Unreal session reported an editor port conflict, so this run was excluded from the final comparison. |
| Ember | Kept the pad shapes and added crease shading and dust. The isolated editor and packaged route both check movement and fit against the original. |

The geometry test checks nonadjacent hand triangles at 632 integer frames across rest, stride, dash, examine, reach and seed. The Unreal test checks 480 frames at 1280 × 720 with 80 movement and garment samples. These checks exclude subframe contacts and do not measure collisions against props or clothing. Inspect the seed, thumb profile and wrist at full resolution in the viewer. Cuff and seed contact were reviewed visually. The gameplay movie is silent for animation review.

The six 720p crops in the packaged Brine test differ from the same editor views by 0.10 to 0.25 mean absolute RGB levels on a 0–255 scale. These measurements include nearby scenery. They measure transfer fidelity. Anatomical quality still needs visual review. The comparison with the portable editor assets had zero difference in the six crops. Garment impulse differed between the editor and Windows on 24 of 80 samples, with a peak absolute difference of 0.0223. Original and revised hands matched all 80 readings within each environment.

## Restore and rebuild

Use [the project restore instructions](../README.md) for runtime files. The optional [Rill Studio archive](https://github.com/dylandlr/torrid/releases/download/rill-1/Torrid-Rill-Studio.zip) contains the original Brine hand rig and the finished Ember Blender scene. Its SHA-256 is `fb11c6bc904f8ab297e33bfc376aee0747a9818cf4b3805a37a41b95d2494def`. Extract in a fresh checkout. Open `Art/Rill/Ember/Hands.blend` in Blender 5.3 for inspection. Blender shows the cuff in a plain material. The game supplies its finished surface.

To rebuild from scratch, extract only `Art/Player/Brine/RiggerHands.blend` from the Studio archive after restoring the runtime and hand reference. Use a fresh output directory. The fit script refuses to overwrite an existing edition.

```powershell
$env:TORRID_PALM = "Ember"
blender -b --factory-startup --disable-autoexec --python-exit-code 5 --python Tools/rill_fit.py
$env:RILL_STEP = "6"
blender -b --factory-startup --disable-autoexec --python-exit-code 5 --python Tools/rill_sweep.py
$env:RILL_STEP = "1"
blender -b --factory-startup --disable-autoexec --python-exit-code 5 --python Tools/rill_sweep.py
blender -b --factory-startup --disable-autoexec --python-exit-code 5 --python Tools/rill_view.py
```

The import tool targets a clean copy of the UE project without the Ember folder. Use the PythonScript commandlet with the legacy FBX importer and synchronous skeletal mesh compilation. The release stores editor reimport paths relative to the package. For manual reimport, stage the three source PNGs and the exported SK_Ember.fbx under `Content/Workshop/Rill/Ember/Sources` in a scratch copy. The game does not need these extra files. Keep the preview editor closed while cooking so its Zen cache cannot displace the package store.

```powershell
./Tools/BuildWorkshop.ps1
./Tools/PackageRill.ps1
python -B Tools/rill_capture.py Control --main --original
python -B Tools/rill_capture.py Ember --main
python -B Tools/rill_capture.py WindowsControl --windows --original
python -B Tools/rill_capture.py Windows --windows
python -B Tools/rill_capture.py MarlControl --windows --marl --original
python -B Tools/rill_capture.py Marl --windows --marl
python -B Tools/rill_reel.py
python -B Tools/rill_metrics.py
```

The capture tool uses separate profiles under Saved/Studio/Rill and requires Pillow. The review film also uses FFmpeg. Choose a new output folder for fresh runs. The scripts preserve existing recordings and packaged builds.
