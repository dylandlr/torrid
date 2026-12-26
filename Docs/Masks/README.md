# Blacktide and the Escapement, fitted to their wearers

dyl's two masks, reworked on 25 December 2026 so that they can be worn. The models stay out of this public repository. Only the scripts are here.

| Mask | Wearer | How it opens |
| --- | --- | --- |
| `SK_Blacktide_Oakum` | Oakum | A leather band and four steel plates a side turn about the axis of the amber pearl, slide in under the cheek plate, and lie with it as one slim blade in front of the ear and under the lobe. |
| `SK_Blacktide_Nerys` | Nerys Brannoch, the mask maker | The same. |
| `SK_Escapement_Nerys` | Nerys | Eight leaves fold back to the gears at her temples. The eye frame stays on. |

Nerys herself comes as `SK_Nerys` (298,737 triangles, for Nanite) and `SK_NerysGameplay` (59,999). dyl's file calls her Mara, but she is not the game's Dr. Mara.

## Making them
The scripts expect dyl's files, `Oakum_head_fit_bare.blend` (his head as the game shows it without the helmet; `Oakum_head_fit.blend` has the hair and ears pressed in and must not be used) and a `pack4` folder in `/root/w`. They need Blender's Python module (`bpy` 5.3) and SciPy.

Blacktide (rebuilt as clean plates; dyl's mask gives the shape):

1. `ofit.py bare|nerys` finds the size and place of the mask on a face, and `wear.py oakum|nerys` pulls it in until it follows the cheeks, jaw and nose.
2. `blade.py oakum|nerys` builds the plates on that shape and works out the slide.
3. `dress.py oakum|nerys` makes the hinge, amber, strap and buckle, and lays out both picture sheets. Oakum goes first, because Nerys uses the same sheets.
4. `unroll2.py` reads the original mask's own colour, roughness, metal and relief once, and `paint.py` lays them on the two sheets (`T_Blacktide`, `T_BlacktideStrap`). The shell only gets a metallic finish; its look is dyl's and stays as it is. `ref.py` renders the original for comparison.
5. `measure.py oakum|nerys` checks the plates against the ear, collar and coat through the slide.
6. `export.py` writes the FBX files, `check.py` loads them back and measures them, and `pack_blacktide.py` adds checksums.

The Escapement: `wear.py esc`, `gear.py esc`, `export.py esc`, then `pack.py`. `tide.py` is Blacktide's earlier opening, cut from the scanned mask.

`dark.py` renders either mask in the light of dyl's reference picture. `view.py` renders any of them on its wearer.

## Bringing them into Unreal
Copy the packed folder to `Saved\Incoming\Escapement`, claim `unreal`, then run `Tools\ImportMasks.ps1`. It writes only to `Content\Workshop\Escapement`, and stops if that folder is a link to another checkout.

With `-To /OakumClockHelmet/Blacktide -Only SK_Blacktide_Oakum` it puts Oakum's Blacktide alone, with its clips, textures and materials, into that plugin instead. `-From <folder>` reads the unpacked files from another folder.

Then `Tools\ImportMasks.ps1 -Pictures` takes six pictures of each mask on its wearer, into `Saved\Masks`.

**What has run.** On 25 December 2026 the earlier version of all three masks came into Unreal with 0 errors, and the 18 pictures were taken. They showed that steel looks almost black when it has nothing to reflect, so the picture script now lights the scene with the engine's daylight picture. That change has not run in Unreal yet. The rebuilt Blacktide (pack 4) ran in the game the same day: the steel was lit well, but the strap was buried in his hair, because it was fitted to the head as it is under the helmet. Pack 5 is fitted to the bare head and has not run in Unreal yet.

The import never replaces what is already there. Give a newer pack a folder without the earlier version.

- Each mask has the wearer's head joint as its origin, in centimetres, with its axes along the standing body and not along the joint.
- Oakum's head joint is at (0, -1, 157) in Blender at rest, which is (0, 1, 157) in Unreal. Put the mask's origin exactly there. His standing clip carries the joint another centimetre forward, so a file saved in that pose shows 2 instead of 1.
- Oakum's turned-up collar is part of his head's mesh and reaches his ear lobes. It follows the head joint (weight 0.94), so turning the head doesn't change the fit. The open blades run between jaw and collar with at least 0.5 cm to spare.
- Plates and leaves move by morph targets, so Nanite must stay off for the masks.
- Unreal drops morph targets that move nothing visible. Oakum's Blacktide arrives with 114 of its 120. `still` in facts.json says how many may go missing.
- Every clip is at 60 frames a second: `Retract`, `Deploy` and `Cycle`.
- Blacktide needs Oakum's helmet without its brass mouthpiece. The two take up the same space.
