# Blacktide and the Escapement, fitted to their wearers

dyl's two masks, reworked on 25 December 2026 so that they can be worn. The models stay out of this public repository. Only the scripts are here.

| Mask | Wearer | How it opens |
| --- | --- | --- |
| `SK_Blacktide_Oakum` | Oakum | Five plates a side slide back over one another along the cheek and settle as a crescent round the amber hinge. |
| `SK_Blacktide_Nerys` | Nerys Brannoch, the mask maker | The same. |
| `SK_Escapement_Nerys` | Nerys | Eight leaves fold back to the gears at her temples. The eye frame stays on. |

Nerys herself comes as `SK_Nerys` (298,737 triangles, for Nanite) and `SK_NerysGameplay` (59,999). dyl's file calls her Mara, but she is not the game's Dr. Mara.

## Making them
The scripts expect dyl's files, `Oakum_head_fit.blend` and a `pack2` folder in `/root/w`. They need Blender's Python module (`bpy` 5.3) and SciPy.

1. `ofit.py bare|nerys` finds the size and place of Blacktide on a face.
2. `wear.py oakum|nerys|esc` pulls the mask in until it follows the cheeks, jaw and nose.
3. `tide.py oakum|nerys` cuts Blacktide into plates and works out the slide. The Escapement keeps the leaves it came with.
4. `gear.py oakum|nerys|esc` makes the strap, buckle and rivets, and the Escapement's leather cushion.
5. `export.py` writes the FBX files, and `check.py` loads them back and measures them against step 4.
6. `pack.py` collects everything for Unreal with checksums.

`view.py` renders any of them on its wearer.

## Bringing them into Unreal
Copy the packed folder to `Saved\Incoming\Escapement`, claim `unreal`, then run `Tools\ImportMasks.ps1`. It writes only to `Content\Workshop\Escapement`, and stops if that folder is a link to another checkout.

With `-To /OakumClockHelmet/Blacktide -Only SK_Blacktide_Oakum` it puts Oakum's Blacktide alone, with its clips, textures and materials, into that plugin instead.

Then `Tools\ImportMasks.ps1 -Pictures` takes six pictures of each mask on its wearer, into `Saved\Masks`.

**Not run yet.** Neither script has been tried in Unreal.

- Each mask has the wearer's head joint as its origin, in centimetres, with its axes along the standing body and not along the joint.
- Oakum's head joint is at (0, -1, 157) in Blender at rest, which is (0, 1, 157) in Unreal. Put the mask's origin exactly there. His standing clip carries the joint another centimetre forward, so a file saved in that pose shows 2 instead of 1.
- Worn by itself on his bare head, Blacktide clears the collar by at least 2.8 cm with his head turned 60 degrees, nodded 35 down or 30 up, or tilted 25.
- Plates and leaves move by morph targets, so Nanite must stay off for the masks.
- Every clip is at 60 frames a second: `Retract`, `Deploy` and `Cycle`.
- Blacktide needs Oakum's helmet without its brass mouthpiece. The two take up the same space.
