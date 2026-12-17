# Re-exporting a base mesh for review

These helpers target UE 5.9 with the Python plugin and Blender 5.3. Run from the project root. Supply the actual project, editor, mesh path, Blender executable and export. Save each test under a unique name if you need to retain earlier outputs. The UE helper replaces its own inspection FBX and JSON under Saved/ImportReview for a repeated asset path.

```powershell
$skill = (Resolve-Path .agents/skills/unreal-import-fidelity).Path
$project = (Resolve-Path Torrid.uproject).Path
$env:IMPORT_REVIEW_ASSETS = '/Game/Workshop/Rill/Nacre/SK_Nacre'
& $editor $project -run=pythonscript "-script=$skill/scripts/export_review.py" -nullrhi -unattended -NoP4 -NoSplash
if ($LASTEXITCODE) { throw 'Inspect the Unreal log' }
$d = 'Saved/ImportReview'
& $blender -b --factory-startup --disable-autoexec --python-exit-code 5 --python "$skill/scripts/corners.py" -- Art/Rill/Nacre/SK_Nacre.fbx "$d/Fit.npy" "$d/Workshop__Rill__Nacre__SK_Nacre.fbx" "$d/Game.npy"
if ($LASTEXITCODE) { throw 'Inspect the Blender log' }
python -B "$skill/scripts/compare.py" "$d/Fit.npy" "$d/Game.npy" --size 4096 4096 --report "$d/Comparison.json"
```

Use space-separated /Game paths for a batch. UE records the LOD settings and material slots. Null RHI and material instances can leave maps unresolved. Check them in a rendered process. The returned FBX is editor data and cannot establish cooked precision or texture quality.

The extractor handles FBX and local GLB/glTF with conventional metric units. It compares mesh coordinates in Blender world space, ignoring named collision objects. Match axes, root transform, bind pose and visible objects first. It reads UV0 and the first color attribute. The external Python needs NumPy and SciPy. Give the actual texture width and height. UV error uses the larger per-axis discrepancy at each corner. Missing data appears as null. A missing required attribute is a failure.

The comparator pairs triangles by centroid and chooses corner order by spatial error. An ambiguous match or changed count exits with code 2. Exit code 0 means the measurements ran. Review the values against the asset's scale and screen coverage. Check unexpected winding changes, lost attributes, split shading and UV offsets on visible details. An intentional topology change, overlapping faces, additional UV channels, morphs, bind transforms and tangent handedness require separate checks.

## Skin weights

For skeletal assets, run the comparator with `--skin`. Blender writes a sparse `.skin.npz` alongside the corner data. Check literal bone names first. If Unreal changed periods to underscores, inspect those renames and add `--ue-bone-names`. This mode rejects name collisions. Work with one rig at a time. It reads vertex groups matching the attached armature and checks the direct parents of weighted bones.

Changed active bones, missing influences, changed parents and unweighted corners trigger review. Inspect weight sums and peak influence counts. Redistributed mass is half of the sum of absolute differences of normalized bone weights at each matched corner. A value of 0.01 means one percent of the influence moved. Choose a tolerance for the particular rig and test actual motion. The measurement excludes unweighted controls, retargeting, inverse bind matrices and morph targets.

## Multi-material meshes

The extractor writes a matching `.slots.json` next to each array. Add `--materials` to the comparator for a strict face-by-face name check. It follows spatial matches across reordered slots. Renames, lost assignments and swaps trigger exit code 2 with a source-to-return table. Review deliberate renames manually. Inspect null entries for missing materials. Equal face totals alone can hide a swap. The check compares assignments only. Still verify the live component and its shaders.

When rebuilding a comparison scene, replace the returned slots in place using an explicit name mapping. Account for Blender's duplicate suffixes. Never clear all slots and append materials on a live mesh. Check the triangle counts again after rebinding. See `Tools/tessera_view.py` for an example.

## Source textures

Set `$env:IMPORT_REVIEW_TEXTURES` to space-separated /Game Texture2D paths without extensions. Run the editor command above with `export_maps.py` in place of `export_review.py`. It replaces its PNG exports inside `Saved/ImportReview/Textures`, following the original folder layout under /Game. For 8-bit RGB maps, compare the decoded pixels with the original and keep the correct color space, channel layout and normal orientation. Check alpha separately where used. This verifies editor source data. Use the runtime logs and screen captures for cooked texture sampling. Use a suitable format for HDR or nonstandard maps.

Use `python -B "$skill/scripts/compare_maps.py" --pair source.png returned.png --report maps.json` for exact 8-bit PNG comparisons. Repeat `--pair` for additional maps. This reads grayscale as repeated RGB and supplies opaque alpha if absent. It checks dimensions and all four channels, including transparent regions. A difference exits with code 2. Verify any deliberate channel packing separately.

## Pixel check

For two registered renders under identical lights, run `python -B "$skill/scripts/pixels.py" reference.png returned.png mask.png --report difference.json` with Pillow and NumPy. Supply an object mask from the reference (white foreground, cutoff 128). Use a separate silhouette test if the candidate extends past the mask. Compare the same display transform and bit depth. The script measures absolute RGB errors from 0 to 255. It is unsuitable for different camera angles, changed lights or relit game captures. For those, review the corresponding features directly.

During a cold editor capture, wait for shader completion. Even a valid material and fully resident textures can be accompanied by a temporary checkerboard. Reject wrong colors or flat regions in a known visible patch before accepting the run. Calibrate that check per asset and scene.

## Screen coverage

Identify a small, locally flat feature such as a rivet, seam or nail. Select at least three well-spaced surface samples in a stable vertex group or UV patch. Avoid seams, mirrored islands and hidden duplicates. Use the same samples on the evaluated mesh at every pose. Use corresponding landmarks if topology has changed.

Import `feature_view` from the skill scripts directory. Supply perspective camera coordinates with +X right, +Y forward and +Z up. Supply normals in that same basis. For a standard Blender camera use the following conversion with a centered lens, square pixels, horizontal sensor fit and no crop. Supply the actual rendered width and height in pixels. Keep object scale in the transform. Apply camera scale first.

```python
import math, bpy
from feature_view import feature_view
mesh = obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
to_eye = camera.matrix_world.inverted() @ mesh.matrix_world
to_normal = to_eye.to_3x3().inverted().transposed()
def axes(v):
    return (v.x, -v.z, v.y)
vertices = [mesh.data.vertices[i] for i in patch_indices]
view = feature_view([axes(to_eye @ v.co) for v in vertices],
                    [axes(to_normal @ v.normal) for v in vertices],
                    width, height, math.degrees(camera.data.angle_x))
```

Facing is the dot product with the direction toward the eye. A value near zero means a grazing angle. The two spans measure the sample cloud along its principal screen axes in pixels. They depend on the samples and lens. The inside flag checks frame bounds only. Check actual occlusion, near clipping, distortions, temporal filtering and shading in the rendered frame. Retain the other camera and the original pose as controls. Check the pose again in a packaged game.

Run `python -B -m unittest discover -s .agents/skills/unreal-import-fidelity/scripts` for local regression checks.

## Weighted root joints in FBX

If all direct children of the root lose a parent on re-import, inspect the FBX model types and clusters. Blender 5.3's Python FBX importer treats an FBX model of type `Root` as the armature object. A model with an attached weighted skin cluster can consequently lose its influence during review.

Run the normal comparison first and keep the output. For a single known weighted root, rerun only the affected file through the following command, using the variables from the first example.

```powershell
& $blender -b --factory-startup --disable-autoexec --python-exit-code 5 --python "$skill/scripts/corners.py" -- --weighted-root "$d/Workshop__Carillon__SK_Carillon.fbx" "$d/RingFixed.npy"
python -B "$skill/scripts/compare.py" "$d/Ring.npy" "$d/RingFixed.npy" --size 4096 4096 --skin --materials
```

The opt-in reader requires a single Root model with a linked skin cluster containing matching index and weight arrays. It exposes that node as a limb in Blender's in-memory parse tree and restores the parser after the call. It never writes the FBX or supplies substitute weights. Compare every weight, parent and corner again. Check motion and world-space landmarks in the game independently. See [the crossing bird](../../../../Docs/Carillon.md) for the worked example.

## Packaged texture residency

Make a short list of views from the first cold close-up, a warm repeat, extreme poses and a second location. On the real component enumerate each material and its used textures. Capture view ID, optional material name, texture name, source dimensions, resident count and total mip levels. Record sRGB and pixel format when available. For example, a single entry in the JSON `maps` list might read `96 M_Hand Albedo 4096x4096 mips 13/13 srgb 1 format 56` or `0 BrassBase 2048x2048 12/12`.

Use [residency.py](../scripts/residency.py) to compare the captured list against an independently checked full-detail inventory. Verify that the approved total matches the intended chain for each texture. Preserve repeated uses of the same texture. Qualify names with package paths when they could collide. Changing host platforms may legitimately change pixel format. Review those differences on the target hardware before accepting a new baseline.

```powershell
$check = ".agents/skills/unreal-import-fidelity/scripts/residency.py"
python -B $check Docs/Tessera/Game.json Docs/Tessera/Native.json --approved-key Brine.maps
python -B $check Docs/Spindle/Street.json Saved/Studio/Westgate/Live/Result.json
```

A nonzero exit means the inventory differs, a mip chain is incomplete or the input is invalid. The estimated highest resident resolution assumes the conventional chain loaded from smallest to largest. The estimate does not describe virtual textures, screen coverage or the mip selected by the GPU for any particular pixel. Check actual rendered details and fallback shading separately.

If a first view fails, distinguish an outstanding low-detail request from an absent map or a deliberate streaming cap. Request the nearby textures in a batch, refresh incomplete requests and measure on a fresh launch. Keep ordinary movement asynchronous. If a known loading transition can finish the nearest pending requests, isolate that wait to the transition and measure its latency. Track its memory cost and restore normal eviction as the player moves away.
