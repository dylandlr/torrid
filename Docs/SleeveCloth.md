# The sleeve that follows the arm

The first-person sleeve used to be a stiff tube bound to the forearm. It had no arm inside it and no elbow. `SK_CuffsArm` replaces it: a rigged bare arm from wrist to upper arm, his strapped leather bracer over it, and corduroy. All of it is simulated every frame, so that it lies on the arm, folds at the elbow, gathers at the wrist, hangs, and trails a fast move.

**State:** the version of commit 47dd3c0 (mesh `d0c7eee2`, with the fuller wrist of Docs/Thenar.md) was built, imported and filmed in Unreal on 24 December. The wrist reads naturally and no fold closes to a hook. Three faults were left: the cuff stood off a raised wrist on the thumb side, its edge made a corner in the run, and the straps stood off the cloth on the underside. The mesh and header here (`79dca031`, commit 147b680) address them, and were built, imported and filmed the same day. At the same frames the cuff sits closer to a raised wrist, the bulge above the leather in the bell gesture is softer and the straps lie flat. The cuff's edge still makes a corner on the thumb side when the wrist bends.

## How it works

| Part | What it does |
| --- | --- |
| `Source/Torrid/SleeveCloth.h` | The shape of the arm and sleeve, and the solver. Plain C++, no engine types. |
| `Source/Torrid/SleeveArm.inl` | Matches bones by name, checks that the mesh was cut to the header's shape, turns the hands' pose into the sleeve's. |
| `Source/Torrid/SleeveWear.inl` | Swaps the mesh on the player and drives it once a frame. |
| `Tools/arm_fit.py` | Builds the mesh and its bones from the same header. |

The cloth is 24 rings of 12 places on each arm. Only the ring at the shoulder is held. The other 23 rings carry 276 bones an arm, `cloth_<ring>_<column>_L/R`, 552 in all. Rings 11 to 15 are the leather: the same cloth, but stiffer, and held to the arm by damped springs (`Strap`), so it bends, twists and slips. Rings 17 to 21 are the loose cloth in front of it. There is 0.75 cm more of it than arm (`Gather`), and every other ring may stand out a little (`Swell`, `Fold`), so it is thrown into slanting folds that grow when the wrist or a stride pushes them together. The hem has a softer spring (`Hem`). A fixed 300 steps a second keep stretch, shear, folds, gravity, drag and contact. The step never changes length, because the folds at rest depend on it: with a step cut to each frame, a still sleeve crept by up to 2 mm a frame when frame times varied. Time short of a whole step is carried over, and the sleeve rides on the arm for the rest of the frame. Contact is with the arm's own sections, a wall through the crease of the elbow, and the hand from its joint on. A cut, a pause over a quarter of a second, or an arm faster than 720 cm/s hangs the sleeve afresh in the folds it last had. Numbers that are not finite leave it as it was.

No fold closes completely: the straight way across it stays at least `Round` (0.8) of the cloth's own length, so the sharpest fold in any clip is 86 degrees instead of a hairpin. `arm_fit.py` lowers the straps and plate together onto the cloth, and rivets and thread go with them.

The cuff ends in a hem: a doubled band rolled over the cut edge and turned in towards the wrist, with two rows of thread stitches. It is geometry, so it shades the hand. Small folds are modelled into the loose cloth above the straps, raised only, and they fade out next to the leather. The large folds still come from the solver and change as the elbow opens.

The wrist is flatter than an ellipse between the palm side and the thumb, by up to 6 mm (`Flat` in `Cuts`). The cloth used to be cut to the plain ellipse, so it stood off the skin there. The hem now follows the skin under it when the wrist bends, and its spring is firm enough that gravity doesn't hang it on one edge. From the skin to the cloth, the typical distance at the hem in a run went from 8.4 to about 6 mm and the largest in the clips measured from 14.7 to about 10 mm. The large value is on the thumb side with the wrist bent, where the heel of the hand pushes the cuff over. That push also leaves a corner of up to 58 degrees at the thumb edge between two of the twelve places, where the old, wider cuff had up to 46. The straps' lowest points lie a median of 0.3 to 1.1 mm from the cloth, before 0.9 to 2.1.

The 552 bones are on a skeleton of the sleeve's own. The visible sleeve follows an unseen poseable copy of itself, and that copy takes the arm's finished pose by bone name.

### Fit

Width across and depth of the left sleeve in the bind pose, in cm. The hand joint is at 32.

| Place along the arm | Arm | Leather before | Leather now | Cloth before | Cloth now |
| --- | --- | --- | --- | --- | --- |
| 20 | 7.4 x 6.6 | 9.4 x 10.7 | 8.5 x 6.3 | 8.6 x 10.3 | 7.9 x 7.4 |
| 24 | 6.8 x 5.7 | 8.7 x 10.0 | 8.1 x 6.9 | 7.6 x 9.5 | 7.4 x 6.4 |
| 26 | 6.1 x 4.7 | 7.8 x 9.0 | not here | 6.8 x 8.3 | 7.4 x 6.1 |

`arm_fit.py` lays every point of the bracer on the arm again, as far above the cloth as it was, and shortens the bracer as much as it narrows it, so the grain and rivets keep their shape. The old cuff is thrown away. A new one, 5 cm of even cloth with its ribs along the arm, starts under the leather. In a run it slides 1.2 to 1.7 cm along the wrist and its folds rise and fall by about 0.6 cm.

Weights between two rings follow a smooth curve instead of a straight line. Each bone also turns with the cloth, so the folds come out round rather than faceted, still with four weights a point.

## Checks

| Check | Result |
| --- | --- |
| `test_sleeve_cloth.py`: shape, rest, following, 30 to 240 frames a second, uneven frames, waking, an idle that rolls the arm 35 degrees, 600 frames of abuse, bad numbers (also with fast maths), mirrored space, wrong skeletons refused | pass |
| `sleeve_sweep.py`: all 16 clips, every third frame (506), both arms, wrist solver on | no hand or arm triangle through the cloth; 1 or 2 points in the crease of an elbow in `examine` and `seed` count as bare |
| The same with `look`: 70 degrees up and down, swinging sideways, bobbing, uneven frames | no triangle through on all 506; up to 3 points in an elbow crease in 5 clips |
| Holes in the cloth: `arm_fit.py` draws the pinholes left by joining the upper sleeve on together, and stops if one remains or a patch faces the arm. `sleeve_sweep.py` does not look for holes | 5 closed, 0 left; finds 9 of 9 holes cut on purpose |
| The same sweep with the cloth shrunk by a fifth, to prove that it can fail (measured on the mesh before this one) | up to 543 bare points |
| `test_import_arm.py` | pass |
| Solver time, both arms, one frame at 60 a second, cloud CPU | about 0.9 ms |
| The frame on which the hands appear again | about 2 ms, and about 16 ms the first time |
| The open upper end, from the player's eye: 11 clips while standing, walking, running, strafing, backing and looking around, every third frame, both arms (2,034 views, Blender, bare hands), then all of it again with a wall 2 cm from each hand (measured on the mesh before this one, whose upper end is the same) | never in the picture; the nearest is 2.2 half-screens outside it, or 2.0 at the walls, both in `examine` at a run |
| Longest gap between cloth rings with the left arm carried out and swung in front of the camera | 3.34 cm, no tear |
| Unreal, 24 December: walk, run and seed, and the left arm carried out and swung (mesh `2858f727`) | follows the arm, elbow and upper sleeve whole in about 40 frames, no skin through it, no errors in the log |

The mesh has 127,305 triangles, against 63,765 for `SK_CuffsBracer`. The new cuff, the hem and its stitches are 52,480 of them. The upper end is open: there is no shoulder, and the materials are one-sided. Turned towards the camera it looks like torn cloth, with a ragged edge and loose shards, because only the folds that face the eye are drawn. No clip shows it (see the checks). A film or a new pose that lifts the elbow into view must keep the upper arm pointing away from the camera. 16-bit bone indices are off by default in Unreal, which caps a mesh section at 256 bones, so the cloth section probably splits in three and costs two more draw calls.

### With the fixed shoulders

PR 26 hangs the arms from fixed shoulders and solves the elbow, so the sleeve bends more than in the clips. Checked in Blender at a25c00c:

- 21 of its solved poses show no bare skin, and no hand skin comes through the cloth.
- Arm skin cuts the cloth at the right elbow in two examine poses, where it folds to 113 degrees. At 105 degrees it is clean. Keep the bend under 105 if a camera ever shows that elbow from outside.
- In all 12 clips at 16:9, measured on every fourth frame, an elbow 7 cm thick stays at least 1 cm outside the picture and the open upper end at least 9 cm outside. Reach brings the right elbow closest.

## Build and import

Needs `Bracer.blend` and the three `T_Bracer_*.png` in `Art/Cuffs/Bracer`, and the two source sleeves. The art stays out of git.

```powershell
$env:TORRID_CUFFS='<SK_Rigger_Cuffs.fbx>'; $env:TORRID_SLEEVES='<SK_Rigger_Sleeves.fbx>'
python Tools/arm_fit.py
python Tools/sleeve_sweep.py
./Tools/ImportArm.ps1
./Tools/ImportArm.ps1 -Verify
```

`SK_Thenar` and `SK_CuffsBracer` must be imported first (`Tools/ImportBracer.ps1` is in PR 32). The result is `/ThenarHands/Arm/SK_CuffsArm` and its skeleton. Nothing in `/Game` is saved. The folds and the hem change only the mesh, so a new one needs no rebuild of the game. Delete the old `SK_CuffsArm` and its skeleton before importing it. The fitted sleeve changes both the mesh and `SleeveCloth.h`, so it needs a build and an import together. Changing the shape or the rings in `SleeveCloth.h` needs a new mesh: the game logs `SLEEVE SK_CuffsArm does not fit this build` and keeps the old sleeve.

The mesh now in Unreal (`2858f727`) has a black triangle about 4 mm wide outside the left elbow: a patch that lay with its back outwards on cloth already folded over itself. Four smaller patches had the same fault. The builder now draws such corners together, and the mesh after it had none. No clip shows the elbow.

It also has a flap on the left sleeve: a fold of the bracer's own cloth stood up in a point between two straps and showed as a jagged edge in every stride of a run. The builder now measures how high the cloth between the straps lies without its peaks and keeps it below that.

## Hooking it into HandStudy.inl

The sleeve goes on only where the game already wears `SK_CuffsBracer` on `SK_Thenar`. That choice is `FittedCloth` in PR 32 (`claude/project-thread-rah3mb`): the `OakumLeather` edition, without `-PlainCuffs`. A build without PR 32 keeps its old sleeve, and the log says which two meshes it found.

Four additions. `Garment` and `FittedCloth` stay as they are, because the swap happens after them.

1. At the top of the file that includes `HandStudy.inl`, outside every struct and namespace: `#include "SleeveCloth.h"`.
2. After `#include "WristTwist.inl"`: `#include "SleeveArm.inl"` and `#include "SleeveWear.inl"`. Inside `FViewer`, beside `FWristTwist Forearm;`: `FSleeveWear Sleeve;`.
3. In `Begin`, after `if(Rigger.Active&&Focus){DressCuffs();PrimeFirstPerson();}`:

```cpp
        if(Rigger.Active)Sleeve.Begin(P,Rig,Rigger.Cuffs.Get());
```

4. In `Draw`, after `Body->RefreshBoneTransforms();` and `Body->MarkRenderDynamicDataDirty();`:

```cpp
        Sleeve.Tick(Body.Get(),Dt);
```

`-LegacySleeve` keeps the stiff bracer sleeve. When it works the log says `SLEEVE cloth on 603 bones`.
