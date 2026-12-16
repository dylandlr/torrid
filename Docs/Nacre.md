# Nacre • The hands of Vey

[Interactive comparison](../Previews/Studio/Nacre.html) · [Inspection clip](Nacre/Inspection.mp4) · [Reusable import skill](../.agents/skills/unreal-import-fidelity/SKILL.md)

The original Hand R study has a warm rose surface, fine nail margins and subtle tendons. The earlier Ember fit narrowed the fingers, changed the nails and multiplied the source tint by a heavy dust layer. The Blender material lost its subsurface component. In the market the fingertips looked bruised. Raising texture resolution alone would leave those changes intact.

## What changed

* Match the source nail surfaces by fitting each patch independently in 3D. A local similarity transform preserves the profile at the center. Blend out over the surrounding skin before the distal joint. Mirror the result across the paired rig. The fit changes 3,739 vertices per hand, by at most 2.07 mm. Keep the original per-corner UVs, 51-bone bind and player weights.
* Retain 22% of the existing vertex tint deviation on the skin, fading to 3% at the nail centers. Preserve the underlying artist maps. Match the source Blender shader’s scattering weight, normal strength and specular level. In Unreal use the painted roughness to distinguish smoother nail plates from scattering skin, with a separate local tint for each under the amber key. The two renderers model light differently.
* Preserve imported normals and tangents, and enable full-precision UVs and a high-precision tangent basis on LOD 0. Earlier and revised editor FBX exports both retained UV0. These settings guard the built mesh. The comparison does not establish reduced precision as the original cause.
* Brine and Marl share this first-person mesh and material. Use `-EmberHands` to compare the prior pair, or `-OriginalHands` for the previous procedural rig. F7 inspects the hand. The default selection falls back to Ember when the new mesh package is absent.

## Evidence

The original four views appear alongside the Windows captures in the comparison page. The animated player has a narrower palm and a different finger spread. In the close view the player shows the left hand while the study shows the right. The street adds warm bounce and shadow. The game still softens small details, particularly at finger edges in motion.

| Check | Result and scope |
| --- | --- |
| Source to fit | At each nail center the ratio of smallest to largest singular value of the local vertex cloud differs from the source by less than 0.000001. This measures local shape at five sampled patches. |
| Fitted FBX to Unreal editor FBX | 112,832 triangles in each, zero winding reversals, zero UV0 displacement, maximum position error below 0.000031 mm. The color attribute changes slightly during quantization. A separate static prop, SM_Vey_S01, preserved 50,000 triangles and UV0. |
| Fitted versus returned mesh, rendered in Blender | Same camera, shader and lighting. Mean absolute RGB error of 0.22 per channel on a 0–255 scale over 247,742 pixels. The fixed mask used red above 100 and red minus blue above 19 in the fitted render. This comparison isolates mesh transport. |
| Pose sweep | 632 sampled frames across six clips. Zero disjoint hand triangle intersections. This check excludes external props and the separate sleeve. |
| In-game review | Compare frames 96, 126, 170 and 464 at the same fixed inputs. The study checks individual 4K color, roughness and normal maps and their resident mips on frames 96, 126 and 464, alongside leather and brass. |

[Mesh and pose measurements](Nacre/Transfer.json) · [Light samples](Nacre/Light.json) · [Windows records](Nacre/Game.json)

The first editor capture displayed a gray checkerboard despite reporting 13/13 mip levels. The material appeared later as shaders finished. Subsequent tests wait for editor shader compilation and reject neutral gray in the visible palm and knuckle patches. The first fully shaded pass was too yellow. A local correction moved a sample on the back of the hand from roughly (206, 148, 96) to (184, 124, 94). The supplied detail image averages (186, 125, 102) across the visible hand. These areas have different lighting and coverage, so the values are color guides only. Reserve the palm, motion and reach for visual review.

## Reproducing the work

Restore the runtime using [the checkout instructions](../README.md). For authoring, download the optional `Torrid-Hand-Workshop.zip` and `Workshop.json` from the [Nacre release](https://github.com/dylandlr/torrid/releases/tag/nacre-1). Verify the archive SHA-256 against the JSON and unpack into a fresh checkout to obtain `Art/Rill/Ember/Hands.blend`. Leave any existing work in place. This is a portable copy of the input rig, including its packed images and actions. The artist reference lives in the regular hand archive.

Run from the project root. Set `$blender` to Blender 5.3 and `$editor` to UnrealEditor-Cmd.exe for the [mesh comparison instructions](../.agents/skills/unreal-import-fidelity/references/roundtrip.md).

```powershell
$flags = @('-b','--factory-startup','--disable-autoexec','--python-exit-code','5','--python')
& $blender @flags Tools/nacre_fit.py
$env:TORRID_PALM='Nacre'
$env:RILL_STEP='1'
& $blender @flags Tools/rill_sweep.py
& $blender @flags Tools/velum_view.py
./Tools/ImportNacre.ps1 -Verify
```

The fitter creates a fresh Nacre directory. The verify command reads restored game assets. For an initial import into a project with the base rig and no Nacre packages, run `./Tools/ImportNacre.ps1` before verification. It builds the material and imports a missing mesh. It reuses an existing mesh when iterating on shading. For a new geometry experiment give the asset a fresh destination or explicitly reimport it in Unreal.

After exporting the Unreal copy with the skill, run the matched renders.

```powershell
$env:NACRE_STUDIES='Source Ember Nacre Returned'
foreach ($view in @('','Palm','Back')) {
    $env:NACRE_VIEW=$view
    & $blender @flags Tools/nacre_study.py
}
```

Use `Tools/velum_capture.py` with a fresh tag, `--nacre`, and optionally `--control`, `--marl`, `--hd` or `--windows`. The original comparison uses earlier Relay controls in `Saved/Studio/Velum`. For a fresh Windows comparison without those records, run the following in a fresh checkout. The first two runs use the earlier mesh through the same Nacre executable. The controls and candidates have their own user directories.

```powershell
./Tools/PackageInlay.ps1 -Edition Nacre
python -B Tools/velum_capture.py BrineControlWindows --nacre --windows --hd --control
python -B Tools/velum_capture.py MarlControlWindows --nacre --windows --marl --control
python -B Tools/velum_capture.py BrineWindows --nacre --windows --hd
python -B Tools/velum_capture.py MarlWindows --nacre --windows --marl
python -B Tools/nacre_review.py --game-only
```

Raw local sessions are excluded from version control. The evidence page, representative frames, short clip, measurements and recipes are included.
