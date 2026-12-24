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
| Skin below the heel of the hand | 0 mm at rest, .03 mm in a fist |
| The game code against the Python rule, `test_flex_hand.py`, 33 poses | equal |
| The importer against stand-ins, `test_import_flex.py` | pass |
| Compiled in Unreal, seen in the game, frame cost | **not done** |
| Gun grips | **not done**: fingers are 1 to 2 mm thicker all round and the index knuckle is 4 mm further out, so they need fitting again |

## Build and import

```powershell
python Tools/flex_fit.py                       # needs Art/Rill/Thenar/Hands.blend, writes Art/Rill/ThenarFlex
python Tools/hand_score.py Art/Rill/ThenarFlex/Hands.blend -v
```

Then run `Tools/import_flex.py` in Unreal, the way `import_arm.py` is run. It writes only to `/ThenarHands/Flex`. The lines for `HandStudy.inl` and the new angles for `ViewHands.h` are in [Thenar/FlexHand.patch.md](Thenar/FlexHand.patch.md).
