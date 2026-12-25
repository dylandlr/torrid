# Real hands, and what they changed

A study of measured hands, the scorecard made from it, and the first-person hands rebuilt to it (`SK_ThenarFlex`). Lengths are for a hand 178 mm long, which is ours, unless a line says otherwise.

## What was wrong

| Reading | Thenar | Real | ThenarFlex |
| --- | --- | --- | --- |
| Hand breadth at the knuckles | 72.7 mm | about 84 | 82.4 |
| Girth at the knuckles | 176 mm | about 195 | 194 |
| Index, breadth and depth at the middle joint | 17.4 × 16.3 mm | 19.4 × 17.8 | 19.4 × 17.8 |
| Thumb breadth at its end joint | 17.8 mm | about 22 | 22.1 |
| Back of the bent middle joint, distance kept from the joint, in a fist | 55 to 61% | about 100% | 94 to 96% |

The bones were already in proportion. Fingers and palm were too thin, the joints sat 2 to 4 mm off the middle of three fingers, and every bent joint caved in like a rubber tube. Some skin beside the index's knuckle hung on the thumb's outer bones, which made a pit there in every fist.

## Sources

| What | Numbers used | Source |
| --- | --- | --- |
| Finger breadth and depth | index 19.4 × 17.8 mm at the middle joint, 17.0 × 14.0 at the end joint; hand breadth 84.5 | Rogers et al. 2008, 100 people, mean hand 178 mm, [CDC](https://stacks.cdc.gov/view/cdc/188402) |
| The other fingers against the index | breadth 1.01, .94, .82; depth 1.03, .97, .86 | [Greiner 1991](https://mreed.umtri.umich.edu/Anthro/Hand/Greiner_1991_Hand.pdf), US Army |
| Length of each finger past the web, thickness and girth of the palm | 75.3, 85.7, 80.0, 61.4 mm at hand length 197 | Garrett 1970, as quoted by Chen 2011 |
| Bone lengths | X-rays of 66 adults | [Buryanov and Kotiuk 2010](https://www.scielo.cl/scielo.php?script=sci_arttext&pid=S0717-95022010000300015) |
| Joint axes | a joint turns like a disc: its axis moves 1 mm at most in the knuckle, .13 in the middle joint, .19 in the end joint | [MDPI Bioengineering 10(3) 324](https://www.mdpi.com/2306-5354/10/3/324) |
| Joint depth | the middle joint's axis lies at half the finger's depth | Postech, HFES 2017 |
| Skin while bending | girth at a joint changes by -2.5 to +3.3% | [Kwan 2021](https://pmc.ncbi.nlm.nih.gov/articles/PMC8064611/) |
| Skin over the back in a fist | grows 12 to 29%, depending on the study | Burm 1999, Kwon 2005, Liu 2024 |
| Why bent joints cave in | plain skinning loses volume in a bend; the usual cures are extra half-way joints or corrective shapes | Mohr and Gleicher 2003, Rohmer 2008, Le and Hodgins 2016, [NIMBLE](https://arxiv.org/abs/2202.04533) |

The army's 43 MB scan of Greiner was only partly readable, and Garrett's report was reached through a later paper. The thumb's breadth is scaled from the US Army survey of 1988.

## The scorecard

`Tools/hand_score.py` takes 87 readings in four groups: size 35%, joints 15%, bending 40%, neighbouring fingers in the fist 10%. The bands were set before any joint was changed.

| Hand | Size | Joints | Bending | Touch | All |
| --- | --- | --- | --- | --- | --- |
| Thenar | 63 | 83 | 34 | 80 | **56** |
| New sizes only, old knuckles | 97 | 100 | 35 | 0 | 63 |
| New sizes, knuckles moved out | 100 | 100 | 35 | 62 | 70 |
| The same with new weights | 100 | 100 | 36 | 61 | 71 |
| The same with a helper bone in each joint | 100 | 100 | 81 | 71 | 90 |
| **ThenarFlex**, old fist and grip angles | 100 | 100 | 92 | 71 | **94** |
| **ThenarFlex**, angles refitted | 100 | 100 | 92 | 99 | **96.5** |

Size and joints are full marks because the shape is built to those very numbers. Bending is the group that was earned.

**Not met:** the skin over the back of a finger grows by about 60% in a fist, where real skin grows by 12 to 29%. Real skin slides over the joint and is fed from the back of the hand. This skin is tied to its bones, and holding a joint out makes it stretch. It shows as slightly wider pores on the knuckles.

## How it works

`Tools/hand_flex.py` has the three steps: shape, weights, helper bones. `Tools/flex_fit.py` builds the mesh in about 5 seconds. Nothing moves below the heel of the hand, so the sleeve still fits. Vertices, faces, UVs and material stay.

A helper bone sits in each finger joint. It takes half the joint's turn and moves out of the bend by up to a few millimetres. `Source/Torrid/FlexHand.inl` drives them.

The plain hand stays in the game as an unseen leader, and the new mesh follows it by bone name on a skeleton of its own, like the cloth sleeve. Clips, props and the shared skeleton in `/Game` do not change. `-PlainHands` shows the old hand.

## Checks

| Check | Result |
| --- | --- |
| Fingers and thumb through each other or the palm, `flex_sweep.py`, 16 clips, both hands, every sixth frame | none over 1 mm |
| The same check with a finger pushed over on purpose, two ways | caught, 6 and 7 mm |
| Skin below the heel of the hand | 0 mm at rest, .43 mm in a fist |
| The game code against the Python rule, `test_flex_hand.py`, 33 poses | equal |
| The importer against stand-ins, `test_import_flex.py` | pass |
| Compiled in Unreal, seen in the game, frame cost | **not done** |
| Gun grips | **not done**: fingers are 1 to 2 mm thicker all round (more in a grip since the photo round) and the index knuckle is 4 mm further out, so they need fitting again |

## Photographs

The hand above matched measured sizes, yet its fist did not look like a real one. So the shape was then learned from photographs of real hands.

- **Source.** Outlines from InterHand2.6M photographs, several men, many cameras. Its licence is CC BY-NC 4.0, so it was used for study only. No photograph, mask or learned data is in this repository. **Whether a shape averaged from them may ship in a commercial game is an open question.**
- **Method.** One shape and one set of poses fitted to the outlines of four recordings. Two other recordings were kept aside for scoring.
- **Corrective shapes.** `fist_R/L` follows how far the hand is closed. `roll_<digit>_<joint>_R/L` follows the bend of one joint: bend divided by 105 degrees, none when it bends backwards. 22 shapes for the pair. `amounts()` in `Tools/flex_fit.py` and `Share` in `FlexHand.inl` set them. Without them the mesh is wrong as soon as it bends.
- **Grip.** No photographs of a gripped handle were free to use. The angles start from 12 measured hammer grips.

| | Before | Learned |
| --- | --- | --- |
| Outline error on the two recordings kept aside, mm | 2.14 | **1.61** |
| Blind judge against the photographs, eight poses | wins 1 | **wins 7** |
| Score by the older table above | 96.5 | 66 |

All three fists and both grips win. The three open poses are a coin toss, and an earlier round gave two of them to the hand before. The older table wants a finger to keep its volume and its back to stay out when it bends; the photographs do not show that, so the two disagree and the photographs win.

**Not met:** the judge says no fist or grip would pass as a photograph. Pads do not flatten, folds are too shallow, and the main knuckles are too soft.

## The hand worn now

In the game's own eight player's-eye pictures, blind judges put the plain hand ahead of the learned one above. The player's view decides, so a third hand was made from the plain one, and dyl chose it on 24 December.

- **What it is.** Thenar's own joints, up to 1.9 mm of new skin at rest (a fuller thumb base), ten joint shapes and a fist. No helper bones, 51 bones in all.
- **Its fist sets in late.** Nothing below 45 degrees of mean knuckle bend, whole at 90. The least bent middle joint decides too, over the same 45 to 90 degrees. Knuckles alone put half a fist on a hand holding a gun, which made pointed bumps on its finger joints. A hand with helpers still starts at 0. `FlexHand.inl` and `hand_flex.py` tell them apart by the helpers: all 28 or none, anything else is refused.
- **Its own skin weights over the index bone.** The plain hand ties that skin 7 to 14% to the thumb and keeps only four bones a point. In a reach the thumb dragged it nearly 3 cm sideways and it crumpled into ridges, with up to 83 degrees between neighbouring triangles. Freed from the thumb and smoothed, 20 degrees are left. A point follows seven bones at most.
- **Skin folds in the fist.** Painted folds, a normal map that faded in with the fist, read as scratches, in Blender and in Unreal. The folds are now in the skin's own shape, and that shape comes from a simulation of the flesh: tetrahedra of soft tissue that keep their volume (stable neo-Hookean, 5 kPa), under a stiff skin layer (0.9 mm, 60 kPa), over the bones, with contact between the fingers, closed in small steps and solved by vertex block descent. Three things made the web fold as in the photos: points 0.6 mm apart there instead of 2 to 4 mm, thumb muscles that swell as they shorten, and skin tied to the tissue below along its natural creases. The simulated valleys are then carried 0.9 times further and closed along the crease, which is a choice for the look and not physics. The closed fist keeps the open hand's volume within 1%; the old shape gained 3%. Each hand has a fist of its own (`bigR`, `bigL`), because the running left thumb lies 18 degrees off the right one.
- **Colour in the folds.** Pressed skin is red and little light gets in. `Creases.png`, written by `flex_fit.py`, says how deep in a fold each point of the closed fist lies. `import_flex.py` darkens and reddens the skin by it in a copy of the material, `M_ThenarFolds`, and leaves `M_Thenar` alone. `FlexHand.inl` fades it by each hand's own fist: whole at .86, the game's own fist, faint in the blade's grip, and none in a gun's grip or an open hand. Both hands share their texture, so the material tells them apart by the side of the body the skin lies on at rest. `FoldDepth` scales it. `SkinTint` turns the colour of the whole skin and is white in the material. The game sets its blue to .72, because in the sky's light alone the skin looked purple: its tint was set for the amber sun. `-SkinBlue=1` shows it as it was.
- **Angles.** The plain hand's own. Do not use the learned hand's angles with it.
- **Its data stays out of the repository**, like the learned shape. Its thumb base comes from that shape, so the licence question above covers it too.

| Check, Blender only | Plain | New |
| --- | --- | --- |
| Two blind judges, eight poses, mean of 10 | 6.7 | **7.0** |
| Finger in finger, judged fist | 1.1 mm | none over 1 mm |
| Thumb in index, running fist | 2.2 mm | none over 1 mm |
| Index in palm, fists | 1.1 mm or less | 4.8 to 5.1 mm |
| 16 clips, `flex_sweep.py`, every fourth frame | none over 1 mm | none over 1 mm |
| Skin below the heel at rest | | 0 mm |

The judges saw the version before its fingers were flattened against each other; it looks the same. The fists win clearly, most open poses are level, and the relaxed hand lost because the little fingertip showed alone behind the thumb. That was the pose, since changed on the first-person branch. **Not compiled or seen in Unreal.**

## Build and import

```powershell
python Tools/flex_fit.py                       # needs Art/Rill/Thenar/Hands.blend, writes Art/Rill/ThenarFlex
$env:TORRID_HAND='<rig.npz>'; python Tools/flex_fit.py   # the hand worn now
python Tools/hand_score.py Art/Rill/ThenarFlex/Hands.blend -v
```

Then run `Tools/ImportFlex.ps1`, and again with `-Verify` to check the asset without saving. It writes to `/ThenarHands/Flex`, and gives the hands' skin material leave for morph targets if it lacks it. The lines for `HandStudy.inl` are in [Thenar/FlexHand.patch.md](Thenar/FlexHand.patch.md).
