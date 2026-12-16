# The wrist turn

[Compare the original, the fit and Windows](../Previews/Studio/Folio.html) · [Watch the 24 fps comparison](Folio/Turn.mp4) · [Import workflow](../.agents/skills/unreal-import-fidelity/SKILL.md)

Press **F7** in first person as Brine or Marl. Gesso uses the Nacre hand and Tessera cuffs. The close inspection shows the left hand. The artist supplied a right hand. In the comparison, use **Mirror the reference** to compare the finger spread. Open an image for the full-size original.

## Reading the result

* **Source and transfer.** [Nacre](Nacre.md) documents fitting the original hand, the retained nail shapes and the Unreal mesh export. [Tessera](Tessera.md) documents source pixels, weights, the cuff and the texture loading correction. This revision changes the pose and local light. It leaves the mesh, weights, maps and finger keys intact.
* **Pose.** During the reveal, offset the left wrist in the animated parent frame. Ease up from authored key 95 to 121, hold through 134, return by 157. Move the clavicle down 1.8 cm at peak. The grip, right arm and camera keep their existing keys. The Windows frame numbers in the viewer are at 24 fps. The authored Blender keys are at 60 fps.
* **Tradeoff.** A 36° turn gave the fingers more room but pushed the thumb farther edge-on. The 30° turn keeps more of the thumb and leaves space above the fingertips. The thumbnail still faces away. The player has a narrower palm. Soft fingertip edges, amber highlights and the background still differ from the artist's studio image.
* **Light.** The revised pose alone caught a strong amber reflection. A high blue fill cooled the fingertips too much. Gesso uses a lower, short-range point light that fades with the inspection. Its radius is 37 cm. It can affect other surfaces inside that range. Global exposure and the market lighting are unchanged. Compare **Light** in the viewer. The extra light is an artistic approximation of a sky reflection.

## Measurements

The table shows the short dimension of the same small UV-selected patch at each nail in the approximate 1280 × 720 Blender camera at key 127. The sample extent is in projected pixels. This estimates foreshortening before occlusion or filtering. It measures part of the nail. The [projection records](Folio/Projection.json) identify each patch by the strongest weighted bone.

| Patch | Original | 23° | Selected 30° | 36° |
| --- | ---: | ---: | ---: | ---: |
| Little | 8.37 | 18.00 | 20.98 | 23.12 |
| Ring | 9.44 | 16.67 | 18.49 | 20.03 |
| Middle | 8.27 | 15.59 | 18.08 | 20.71 |
| Index | 7.94 | 14.65 | 17.03 | 19.24 |
| Thumb | 4.19 | 4.00 | 3.42 | 2.78 |

[Blender sweep](Folio/Arc.json) covers all 175 authored frames of this gesture. No intersections were found between disjoint hand triangles or between hand and sleeve. The check excludes other props and motion between samples. Blender uses a neutral gray fitting material for the cuff. The game uses the actual garment.

[Windows checks](Folio/Game.json) cover a fixed 480-frame route in three fresh game processes. Brine at 1080p and Marl at 720p each saved all 480 frames. Brine at native 3840 × 2160 saved 33 targeted frames. All three matched the earlier inputs and garment samples. On frames 96, 126 and 464 the hand and six garment materials reported 4096 × 4096 textures with all 13 levels loaded. The check includes repeated maps shared across slots. The visible skin patch on frames 96 and 126 passed the fallback color check.

At frame 128 the mean RGB in the same 136 × 105 rectangle on the back of the hand at 1080p went from (185, 120, 75) with the wrist change alone to (186, 124, 94) with the final light. The [artist detail guide](Nacre/Light.json) averages (186, 125, 102). This is a rough color comparison across different views and lighting. Glint had similar average color but less visible nail surface. The clip uses synchronized 960 × 1080 crops from the earlier and current Windows builds, with no speed change.

## Rebuild the review

Restore the [runtime files](../README.md) and follow [Tessera](Tessera.md) through the Blender fitting step to create `Art/Tessera/Tailor.blend`. Use its dependencies and set `$blender` to the executable path. From the project root, use fresh output directories. The historical comparison uses Glint and the intermediate Folio build. A clean checkout can use the same Gesso binary for all three conditions using the switches below. Skip the first three control runs if the prior Tessera captures are already present.

```powershell
New-Item -ItemType Directory -Force Saved/ImportReview
& $blender -b --factory-startup --disable-autoexec --python-exit-code 5 --python Tools/wrist_arc.py
./Tools/BuildWorkshop.ps1
./Tools/PackageInlay.ps1 -Edition Gesso
python -B Tools/velum_capture.py BrineFullHDControl --gesso --windows --hd --legacy-wrist
python -B Tools/velum_capture.py MarlMarketControl --gesso --windows --marl --legacy-wrist
python -B Tools/velum_capture.py Native4KControl --gesso --windows --uhd --detail --legacy-wrist
python -B Tools/velum_capture.py BrineArc --gesso --windows --hd --sky=0
python -B Tools/velum_capture.py BrineFinal --gesso --windows --hd
python -B Tools/velum_capture.py MarlFinal --gesso --windows --marl
python -B Tools/velum_capture.py NativeArc --gesso --windows --uhd --detail
python -B Tools/folio_review.py
```

Use `-- --projection-only` after the Blender script to update the patch measurements without rendering. In the game use `-LegacyWrist` for the old gesture or `-FolioSky=0` for the new motion with no added light. Run the [production room](../Previews/Studio/index.html) with `python -B Tools/studio.py watch` to see new frames during capture.
